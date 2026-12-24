"""No network and no AI: a pretend Discord and a pretend Claude. The real judgement is tested by `evaluate`."""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import anthropic
import httpx2
import pytest
import yaml

from decision_logger import __main__ as cli
from decision_logger.chat import Discord, DiscordError, Message, time_to_id
from decision_logger.claude import BadKey, Claude, NoAnswer, key_from_environment
from decision_logger.evaluate import grade, load_examples, to_messages
from decision_logger.guard import hide_secrets, private_details
from decision_logger.judge import (
    SecondOpinion, TopicUpdate, Transcript, Verdict, apply, batches, ready_to_write, second_opinion,
)
from decision_logger.publish import NotSafe, publish
from decision_logger.state import DECIDED, STILL_TALKING, State, board
from decision_logger.write import Entry

NOW = datetime(2026, 3, 10, 12, tzinfo=timezone.utc)
CONFIG = {
    "discord_server_id": "1", "timezone": "America/Chicago", "decision_log": "log/DECISIONS.md",
    "documents": ["docs/*.md"], "skip_channels_containing": ["resource"], "people": {"ana_1": "Ana", "ben_1": "Ben"},
}


def said(text, hours_ago=48.0, who="Ana", channel="wheels", n=0):
    return Message(time_to_id(NOW - timedelta(hours=hours_ago)) + n, 7, channel, who, text)


def update(**changes):
    base = dict(
        topic="new", title="Wheel size", state="decided", summary="They picked 5 inch wheels.", choice="5 inch",
        reason="The small ones got stuck.", reason_messages=["m1"], decided_by=["Ana"], decision_message="m2",
        decision_quote="lets go with the 5 inch", evidence=["m1", "m2"], open_points=[], written_as=None, changes_entry=None,
    )
    return TopicUpdate(**{**base, **changes})


CHAT = [said("3 inch got stuck on the lip", 50, "Ben"), said("ok, let's go... lets go with the 5 inch!", 49)]


# --- the checks on Claude's homework ---

def test_a_backed_up_decision_is_kept():
    topic = apply(State(), update(), Transcript(CHAT, "UTC"))
    assert topic.state == DECIDED and topic.decision.message == CHAT[1].id and topic.reason


@pytest.mark.parametrize("changes", [
    {"decision_message": None}, {"decision_message": "m99"}, {"decision_quote": "we will buy the 5 inch"},
    {"decision_quote": None}, {"choice": None}, {"open_points": ["Ben wants to check the clearance"]},
])
def test_a_shaky_decision_goes_back_to_still_talking(changes):
    topic = apply(State(), update(**changes), Transcript(CHAT, "UTC"))
    assert topic.state == STILL_TALKING and topic.decision is None and topic.open_points


def test_a_reason_nobody_gave_is_dropped():
    assert apply(State(), update(reason_messages=[]), Transcript(CHAT, "UTC")).reason is None


def test_a_topic_with_no_messages_behind_it_is_ignored():
    state = State()
    assert apply(state, update(evidence=["m9"], decision_message=None), Transcript(CHAT, "UTC")) is None
    assert not state.topics


def test_mentioning_a_settled_topic_again_keeps_it_settled_but_a_real_doubt_reopens_it():
    state = State()
    apply(state, update(), Transcript(CHAT, "UTC"))
    later = Transcript([said("the 5 inch wheels came today", 20)], "UTC")
    again = update(topic="t001", decision_message=None, decision_quote=None, choice="the 5 inch wheels", reason=None, evidence=["m1"])
    topic = apply(state, again, later)
    assert topic.state == DECIDED and topic.decision.message == CHAT[1].id and topic.choice == "5 inch" and topic.reason
    topic = apply(state, update(topic="t001", state="still_talking", open_points=["they rub"], evidence=["m1"]), later)
    assert topic.state == STILL_TALKING and topic.decision is None


def test_a_decision_waits_until_the_topic_goes_quiet():
    state = State()
    topic = apply(state, update(), Transcript(CHAT, "UTC"))
    assert ready_to_write(state, NOW, 12) == [topic]
    assert ready_to_write(state, NOW, 72) == []
    topic.drafted_for = topic.decision.message
    assert ready_to_write(state, NOW, 12) == []


def test_a_deleted_message_undoes_the_decision_without_asking_claude():
    topic = apply(State(), update(), Transcript(CHAT, "UTC"))
    assert not second_opinion(None, topic, CHAT[:1], CONFIG)
    assert topic.state == STILL_TALKING


def test_long_chats_split_by_time_not_by_channel():
    messages = [said("x" * 100_000, 10 - i, channel=f"c{i % 2}") for i in range(7)]
    groups = batches(messages)
    assert len(groups) > 1 and [m for g in groups for m in g] == messages


# --- keeping private things private ---

@pytest.mark.parametrize("secret", [
    "sk-" + "ant-abc123abc123abc123", "wifi password is hunter2hunter2", "API_KEY=" + "abcdef" * 2,
    "https://discord.com/api/webhooks/123/abc-def",
])
def test_secrets_never_reach_claude(secret):
    assert "[secret removed]" in hide_secrets(f"here: {secret}")
    assert private_details(f"here: {secret}")


def test_ordinary_parts_and_prices_are_fine_in_public():
    assert private_details("The 5203-2402-0071 motor costs $54.99, 12 V, 84 rpm. See issue #14.") == []
    assert private_details("mail ana@example.com") and private_details("call 219-555-0100") and private_details("0031234567")


# --- Discord ---

class PretendDiscord(Discord):
    def __init__(self, channels, messages, config=CONFIG, forbidden=()):
        super().__init__("token", config)
        self._channels, self._messages, self._forbidden = channels, messages, forbidden

    def get(self, path, **params):
        if path.endswith("/channels"):
            return self._channels
        if path.endswith("/threads/active"):
            return {"threads": []}
        if path.endswith("/archived/public"):
            return {"threads": [], "has_more": False}
        channel = path.split("/")[2]
        if channel in self._forbidden:
            raise DiscordError(403, "no")
        found = self._messages.get(channel, [])
        if "after" in params:  # Discord answers newest first, 100 at a time
            newer = sorted((m for m in found if int(m["id"]) > params["after"]), key=lambda m: int(m["id"]))
            return newer[:100][::-1]
        return sorted(found, key=lambda m: abs(int(m["id"]) - params["around"]))[: params["limit"]]


def raw(message_id, text, user="ana_1", **more):
    return {"id": str(message_id), "type": 0, "content": text, "author": {"username": user, "global_name": user.title()}, **more}


def room(channel_id, name, **more):
    return {"id": channel_id, "name": name, "type": 0, "parent_id": None, "last_message_id": str(10**19), **more}


def test_reads_every_page_and_skips_bots_and_off_limits_channels():
    first = time_to_id(NOW - timedelta(hours=60))
    discord = PretendDiscord(
        [room("7", "wheels"), room("8", "private-resources"), room("9", "locked"),
         room("20", "Resources", type=4), room("21", "keys", parent_id="20")],
        {"7": [raw(first + i, f"hi {i}") for i in range(250)] + [raw(first + 900, "beep", author={"username": "b", "bot": True})],
         "8": [raw(first, "the key")], "21": [raw(first, "the other key")]},
        forbidden={"9"},
    )
    reading = discord.read_new({}, first - 1)
    assert len(reading.messages) == 250 and reading.newest == {"7": first + 900}
    assert len(reading.skipped) == 4  # the channel, the category, what's inside it, and the locked one
    assert discord.read_new({k: v for k, v in reading.newest.items()}, 0).messages == []


def test_the_check_finds_the_server_and_the_people_by_itself(capsys):
    class OneServer(PretendDiscord):
        def get(self, path, **params):
            if path == "/users/@me/guilds":
                return [{"id": "55", "name": "Robot team"}]
            if path.endswith("/messages"):
                return self._messages.get(path.split("/")[2], [])
            return super().get(path, **params)

    config = {**CONFIG, "discord_server_id": ""}
    messages = {"7": [raw(1, "secret plans"), raw(2, "ok", "zed_9")]}
    cli.check_setup(OneServer([room("7", "wheels"), room("8", "resources")], messages, config))
    shown = capsys.readouterr().out
    assert config["discord_server_id"] == "55" and "Robot team" in shown and "#wheels" in shown and "#resources (config" in shown
    assert "ana_1, Ana_1, Ana" in shown and "zed_9, Zed_9, not listed yet" in shown and "secret plans" not in shown


def test_two_servers_need_a_choice():
    class TwoServers(PretendDiscord):
        def get(self, path, **params):
            return [{"id": "5", "name": "A"}, {"id": "6", "name": "B"}]

    with pytest.raises(DiscordError, match="discord_server_id"):
        TwoServers([], {}, {**CONFIG, "discord_server_id": ""}).find_server()
    assert TwoServers([], {}, {**CONFIG, "discord_server_id": "6"}).find_server() == "B"


def test_blank_messages_explain_the_missing_switch():
    first = time_to_id(NOW)
    with pytest.raises(DiscordError, match="Message Content"):
        PretendDiscord([room("7", "wheels")], {"7": [raw(first + i, "") for i in range(6)]}).read_new({}, 0)


def test_people_who_opt_out_are_not_read_or_named():
    discord = PretendDiscord([room("7", "wheels")], {"7": [raw(time_to_id(NOW), "my take", "zed_9")]}, {**CONFIG, "leave_out_people": ["zed_9"]})
    message = discord.read_new({}, 0).messages[0]
    assert message.text == "[left out]" and "zed" not in message.author.lower()


# --- the request that goes to Claude ---

def stream_reply(text, stop="end_turn"):
    events = [
        {"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "content": [],
                                              "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 10, "output_tokens": 1}}},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}},
        {"type": "content_block_stop", "index": 0},
        {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 20}},
        {"type": "message_stop"},
    ]
    if not text:  # a refusal can arrive with nothing in it
        events = [e for e in events if not e["type"].startswith("content_block")]
    body = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
    return httpx2.Response(200, headers={"content-type": "text/event-stream"}, text=body)


def claude_that_answers(*replies):
    sent, waiting = [], list(replies)

    def handle(request):
        sent.append(json.loads(request.content))
        return waiting.pop(0)

    http = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handle))
    return Claude(client=anthropic.Anthropic(api_key="test", http_client=http)), sent


GOOD = json.dumps({"case_against": "none", "settled": True, "reason_is_theirs": True})


def test_the_real_client_sends_the_request_and_reads_the_answer():
    claude, sent = claude_that_answers(stream_reply(GOOD))
    assert claude.ask("second_opinion", "hello", SecondOpinion).settled
    assert sent[0]["output_config"]["format"]["type"] == "json_schema" and sent[0]["output_config"]["effort"] == "high"
    assert sent[0]["fallbacks"] == "default" and "strongest honest case" in sent[0]["system"]


def test_a_cut_off_answer_is_tried_again_and_a_refusal_is_not():
    claude, sent = claude_that_answers(stream_reply(GOOD[:20], "max_tokens"), stream_reply(GOOD))
    assert claude.ask("second_opinion", "hello", SecondOpinion).settled and len(sent) == 2
    claude, sent = claude_that_answers(stream_reply("", "refusal"))
    with pytest.raises(NoAnswer):
        claude.ask("second_opinion", "hello", SecondOpinion)
    assert len(sent) == 1


@pytest.mark.parametrize("pasted", ["my-key", " my-key\n", "\x1b[200~my-key\x1b[201~", "[200~my-key[201~"])
def test_marks_left_by_pasting_are_removed_from_the_key(monkeypatch, pasted):
    monkeypatch.setenv("ANTHROPIC_API_KEY", pasted)
    assert key_from_environment() == "my-key"


@pytest.mark.parametrize("broken", ["my key", "\u2018my-key\u2019", "my\x07key"])
def test_a_damaged_key_is_explained_without_showing_it(monkeypatch, broken):
    monkeypatch.setenv("ANTHROPIC_API_KEY", broken)
    with pytest.raises(BadKey) as problem:
        key_from_environment()
    assert "my" not in str(problem.value)


def test_a_key_id_is_not_mistaken_for_a_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "apikey_" + "x" * 5)
    with pytest.raises(BadKey, match="not the key"):
        key_from_environment()


# --- the whole trip: chat, draft, a person's yes, public log ---

class PretendClaude:
    def __init__(self, settled=True, reason=True):
        self.settled, self.reason, self.asked = settled, reason, []

    def ask(self, prompt, material, shape):
        self.asked.append(prompt)
        if shape is Verdict:
            ref = {quote: re.search(rf"\[(m\d+)\][^\n]*{quote}", material).group(1) for quote in ("stuck", "lets go")}
            reason = {} if self.reason else {"reason": None, "reason_messages": []}
            return Verdict(topics=[update(**{"reason_messages": [ref["stuck"]], "decision_message": ref["lets go"],
                                             "evidence": list(ref.values()), **reason})])
        if shape is SecondOpinion:
            return SecondOpinion(case_against="Ben never answered.", settled=self.settled, reason_is_theirs=True)
        return Entry(title="We're using 5 inch wheels", what_and_why="We chose the 5 inch wheels because the small ones got stuck."
                     if self.reason else "We chose the 5 inch wheels.", why_missing=False, other_options=None,
                     what_changes=None, question=None if self.reason else "Ana, why the 5 inch?", look_for=["3 inch"])


@pytest.fixture
def folders(tmp_path):
    private, repo = tmp_path / "private", tmp_path / "repo"
    (repo / "log").mkdir(parents=True), (repo / "docs").mkdir(), private.mkdir()
    (repo / "log/DECISIONS.md").write_text("# Decisions\n\n## D-027 · 2026-03-01 · Old one\nText.\n", encoding="utf-8")
    (repo / "docs/design.md").write_text("Intro\nThe wheels are 3 inch.\n33 inches tall\n", encoding="utf-8")
    return private, repo


def chat_server():
    first = time_to_id(NOW - timedelta(hours=50))
    return PretendDiscord([room("7", "wheels")], {"7": [raw(first, "3 inch got stuck", "ben_1"), raw(first + 9, "lets go with the 5 inch")]})


def approve(private):
    """What merging the private pull request does."""
    (private / "drafts").mkdir(exist_ok=True)
    for draft in (private / "outbox").glob("*.md"):
        draft.rename(private / "drafts" / draft.name)


def test_from_chat_to_public_log(folders):
    private, repo = folders
    assert cli.daily(private, repo, CONFIG, chat_server(), PretendClaude(), NOW) == 1
    assert "D-028" not in (repo / "log/DECISIONS.md").read_text(encoding="utf-8")  # nothing public without a person
    assert publish(private, repo, CONFIG) is None
    approve(private)
    body = publish(private, repo, CONFIG)
    log = (repo / "log/DECISIONS.md").read_text(encoding="utf-8")
    assert "## D-028 · 2026-03-08 · We're using 5 inch wheels (Ana)\nWe chose the 5 inch wheels because" in log
    assert "`docs/design.md` line 2" in body and "line 3" not in body
    assert not list((private / "drafts").glob("*.md"))
    # The next day nothing is new: no second draft, and Claude isn't asked anything.
    quiet = PretendClaude()
    assert cli.daily(private, repo, CONFIG, chat_server(), quiet, NOW + timedelta(days=1)) == 0 and quiet.asked == []


def test_the_chat_itself_is_never_saved(folders):
    private, repo = folders
    cli.daily(private, repo, CONFIG, chat_server(), PretendClaude(), NOW)
    saved = "".join(p.read_text(encoding="utf-8") for p in private.rglob("*") if p.is_file())
    assert "3 inch got stuck" not in saved and "lets go with the 5 inch" not in saved


def test_a_missing_reason_is_asked_about(folders):
    private, repo = folders
    cli.daily(private, repo, CONFIG, chat_server(), PretendClaude(reason=False), NOW)
    assert "Ana, why the 5 inch?" in next((private / "outbox").glob("*.note")).read_text(encoding="utf-8")
    approve(private)
    assert "No reason is written down yet for D-028" in publish(private, repo, CONFIG)


def test_a_doubtful_second_opinion_stops_the_draft(folders):
    private, repo = folders
    assert cli.daily(private, repo, CONFIG, chat_server(), PretendClaude(settled=False), NOW) == 0
    assert "Still open: Ben never answered." in (private / "TOPICS.md").read_text(encoding="utf-8")


def test_if_a_run_fails_nothing_is_forgotten(folders):
    private, repo = folders

    class Broken(PretendClaude):
        def ask(self, *_):
            raise NoAnswer("down")

    with pytest.raises(NoAnswer):
        cli.daily(private, repo, CONFIG, chat_server(), Broken(), NOW)
    assert not (private / "state.json").exists()


def test_publishing_refuses_private_details_and_changes_nothing(folders):
    private, repo = folders
    before = (repo / "log/DECISIONS.md").read_text(encoding="utf-8")
    cli.daily(private, repo, CONFIG, chat_server(), PretendClaude(), NOW)
    approve(private)
    draft = next((private / "drafts").glob("*.md"))
    draft.write_text(draft.read_text(encoding="utf-8").replace("got stuck", "got stuck, ask ana@example.com"), encoding="utf-8")
    with pytest.raises(NotSafe, match="email"):
        publish(private, repo, CONFIG)
    assert (repo / "log/DECISIONS.md").read_text(encoding="utf-8") == before and draft.exists()


def test_state_survives_a_save(tmp_path):
    state = State(cursors={"7": 5})
    apply(state, update(), Transcript(CHAT, "UTC"))
    state.save(tmp_path / "s.json")
    assert State.load(tmp_path / "s.json") == state and "Wheel size" in board(state)


# --- the files people copy ---

def test_the_examples_are_well_formed():
    examples = load_examples()
    assert len({e["name"] for e in examples}) == len(examples) >= 10
    for example in examples:
        assert to_messages(example) == sorted(to_messages(example), key=lambda m: m.id)
        assert grade(example["expect"], State())[0] == (example["expect"]["state"] == "none")


def test_nothing_in_the_template_is_switched_on(tmp_path):
    template = Path(__file__).parent.parent / "private_repo"
    daily = yaml.safe_load((template / ".github/workflows/daily.yml").read_text(encoding="utf-8"))
    assert list(daily[True]) == ["workflow_dispatch"]  # YAML reads the word "on" as True
    yaml.safe_load((template / ".github/workflows/publish.yml").read_text(encoding="utf-8"))
    assert cli.load_config(template)["people"] is None
