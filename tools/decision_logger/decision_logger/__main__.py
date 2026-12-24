"""python -m decision_logger {check,daily,publish,evaluate}. See README.md."""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

from .chat import Discord, DiscordError, time_to_id
from .judge import batches, judge, ready_to_write, reread, second_opinion
from .publish import NotSafe, headings, publish
from .state import State, board
from .write import draft_file, one_line, review_note, write_entry


def load_config(private: Path) -> dict:
    config = yaml.safe_load((private / "config.yaml").read_text(encoding="utf-8"))
    missing = [k for k in ("timezone", "decision_log") if not config.get(k)]
    if missing:
        raise SystemExit(f"config.yaml is missing {', '.join(missing)}.")
    return config


def daily(private: Path, repo: Path, config: dict, discord, claude, now: datetime, since: datetime | None = None) -> int:
    """Read what's new, update every topic, and leave a draft in outbox/ for each decision that holds up."""
    state = State.load(private / "state.json")
    start = since or now - timedelta(days=config.get("first_run_days", 14))
    reading = discord.read_new({} if since else state.cursors, time_to_id(start))
    # Counts only. Whoever can see the run shouldn't be able to read the chat from its log.
    print(f"Read {len(reading.messages)} new messages in {len({m.channel_id for m in reading.messages})} channels.")
    for name in reading.skipped:
        print(f"Skipped {name}")

    log_entries = headings((repo / config["decision_log"]).read_text(encoding="utf-8"))
    for group in batches(reading.messages):
        judge(claude, state, group, earlier_messages(discord, state, group), log_entries, config)
    state.cursors.update(reading.newest)

    outbox = private / "outbox"
    outbox.mkdir(exist_ok=True)
    drafts = 0
    for topic in ready_to_write(state, now, config.get("quiet_hours", 12)):
        conversation = reread(discord, topic)
        if not second_opinion(claude, topic, conversation, config):
            continue
        entry = write_entry(claude, topic, conversation, config)
        name = str(topic.decision.message)
        (outbox / f"{name}.md").write_text(draft_file(entry, topic, config), encoding="utf-8")
        (outbox / f"{name}.note").write_text(review_note(entry, topic, conversation, config), encoding="utf-8")
        (outbox / f"{name}.title").write_text(one_line(entry.title) + "\n", encoding="utf-8")
        topic.drafted_for = topic.decision.message
        drafts += 1

    # Saved last: if anything above fails, the next run reads the same messages again and nothing is lost.
    state.save(private / "state.json")
    (private / "TOPICS.md").write_text(board(state), encoding="utf-8")
    print(f"Tracking {len(state.topics)} topics. New drafts to review: {drafts}.")
    return drafts


def check_setup(discord) -> None:
    """Show what the bot can see before any of it goes to Claude."""
    print(f"Server: {discord.find_server()}")
    readable, skipped, people = discord.who_talks_where()
    print(f"\nIt will read {len(readable)} channels and threads:")
    print("".join(f"  #{name}\n" for name in readable), end="")
    print("\nIt will skip:")
    print("".join(f"  {name}\n" for name in skipped) or "  nothing\n", end="")
    print("\nPeople who spoke lately (username, name on Discord, name in config.yaml):")
    for username, shown in sorted(people.items()):
        print(f"  {username}, {shown}, {discord.people.get(username.lower(), 'not listed yet')}")


def earlier_messages(discord, state: State, group) -> list:
    """What was said just before the new messages, so a bare "yeah do that" makes sense."""
    first = {}
    for message in group:
        first.setdefault(message.channel_id, message)
    context = {}
    for message in first.values():
        for earlier in discord.around(message.channel_id, message.channel, message.id, 50):
            if earlier.id < message.id:
                context[earlier.id] = earlier
    return list(context.values())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="decision_logger", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in [("daily", "read the chat and draft new decisions"), ("publish", "add approved drafts to the public log")]:
        command = commands.add_parser(name, help=text)
        command.add_argument("--private", type=Path, required=True, help="the private repo's folder")
        command.add_argument("--repo", type=Path, required=True, help="the public repo's folder")
        if name == "daily":
            command.add_argument("--since", help="read from this day instead, like 2026-12-01")
        else:
            command.add_argument("--body", type=Path, required=True, help="where to put the pull request's text")
    look = commands.add_parser("check", help="show which channels and people the bot sees (doesn't use Claude)")
    look.add_argument("--private", type=Path, required=True, help="the private repo's folder")
    check = commands.add_parser("evaluate", help="test the judgement on made-up conversations (uses the API)")
    check.add_argument("--only", help="run one example by name")
    args = parser.parse_args(argv)

    import anthropic

    from .claude import BadKey, Claude, NoAnswer

    try:
        if args.command == "evaluate":
            from .evaluate import evaluate

            return evaluate(Claude(), args.only)
        config = load_config(args.private)
        if args.command == "publish":
            body = publish(args.private, args.repo, config)
            if body:
                args.body.write_text(body, encoding="utf-8")
            print("Added to the decision log." if body else "Nothing to publish.")
            return 0
        token = os.environ.get("DISCORD_BOT_TOKEN")
        if not token:
            raise SystemExit("DISCORD_BOT_TOKEN isn't set.")
        discord = Discord(token, config)
        if args.command == "check":
            check_setup(discord)
            return 0
        discord.find_server()
        since = None
        if args.since:
            since = datetime.fromisoformat(args.since).replace(tzinfo=timezone.utc)
        claude = Claude(config.get("model") or "claude-opus-5-6")
        daily(args.private, args.repo, config, discord, claude, datetime.now(timezone.utc), since)
        print(f"Claude read {claude.tokens_in:,} tokens and wrote {claude.tokens_out:,}.")
        return 0
    except (BadKey, DiscordError, NoAnswer, NotSafe) as problem:
        print(f"Stopped: {problem}", file=sys.stderr)
        return 1
    except anthropic.APIStatusError as problem:  # a bad key, no credit left, a busy server
        print(f"Stopped: Claude's API said {problem.message}", file=sys.stderr)
        if not problem.request_id:  # Claude's API puts an id on every answer it gives
            print("It was turned away before reaching Claude, so look at the key or the network, not the account.", file=sys.stderr)
        return 1
    except TypeError as problem:
        if "authentication method" not in str(problem):
            raise
        print("Stopped: no Claude API key found. Set ANTHROPIC_API_KEY in this terminal first.", file=sys.stderr)
        return 1
    except anthropic.APIConnectionError:
        print("Stopped: couldn't reach Claude's API.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
