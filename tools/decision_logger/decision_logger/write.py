"""Turning a settled topic into something a person would enjoy reading."""
from __future__ import annotations

import textwrap
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from .chat import Message, id_to_time
from .guard import private_details
from .judge import Transcript
from .state import Topic

START, END = "<!-- public text starts -->", "<!-- public text ends -->"
NO_REASON = "Nobody has written down why yet."


class Entry(BaseModel):
    title: str
    what_and_why: str
    why_missing: bool
    other_options: str | None
    what_changes: str | None
    question: str | None
    look_for: list[str]


def write_entry(claude, topic: Topic, conversation: list[Message], config: dict) -> Entry:
    public_names = sorted(set((config.get("people") or {}).values()))
    material = "\n\n".join([
        f"<names_you_may_use>\n{', '.join(public_names) or 'none'}\n</names_you_may_use>",
        f"<examples_of_the_teams_writing>\n{config.get('writing_examples') or 'None given.'}\n</examples_of_the_teams_writing>",
        f"<decision>\nTopic: {topic.title}\nChose: {topic.choice}\nReason: {topic.reason or 'NOT GIVEN'}\n"
        f"Replaces: {topic.changes_entry or 'nothing'}\n</decision>",
        f"<chat>\n{Transcript(conversation, config['timezone']).text}\n</chat>",
    ])
    entry = claude.ask("write", material, Entry)
    if not topic.reason:
        entry.why_missing = True
    return entry


def entry_text(entry: Entry, topic: Topic, config: dict) -> str:
    """The exact text for the decision log. D-NEXT becomes a real number when it's published."""
    day = id_to_time(topic.decision.message).astimezone(ZoneInfo(config["timezone"])).date()
    public_names = set((config.get("people") or {}).values())
    who = ", ".join(n for n in dict.fromkeys(topic.decided_by) if n in public_names)
    parts = [entry.what_and_why]
    if entry.why_missing:
        parts[0] += f" {NO_REASON}"
    if entry.other_options:
        parts.append(f"What else we looked at: {entry.other_options}")
    if entry.what_changes:
        parts.append(f"What this changes: {entry.what_changes}")
    if topic.changes_entry:
        parts.append(f"This replaces {topic.changes_entry}.")
    heading = f"## D-NEXT · {day} · {one_line(entry.title)}" + (f" ({who})" if who else "")
    return "\n".join([heading] + [textwrap.fill(one_line(p), 115, break_on_hyphens=False) for p in parts])


def one_line(text: str) -> str:
    return " ".join(text.split())


def draft_file(entry: Entry, topic: Topic, config: dict) -> str:
    look_for = "\n".join(f"- {one_line(word)}" for word in entry.look_for[:5] if len(one_line(word)) >= 3)
    return (
        f"{START}\n{entry_text(entry, topic, config)}\n{END}\n\n"
        f"Words to look for in older documents:\n{look_for or '- none'}\n"
    )


def review_note(entry: Entry, topic: Topic, conversation: list[Message], config: dict) -> str:
    """The private pull request's text: what a person needs to say yes or no."""
    text = entry_text(entry, topic, config)
    link = f"https://discord.com/channels/{config['discord_server_id']}/{topic.decision.channel}/{topic.decision.message}"
    lines = [
        "Merge this if it's right. Close it if it isn't, and it won't come back unless the team decides again.",
        "You can edit the text first. After you merge, it goes to the public repo as a pull request.",
        "",
        f"[The message that settled it]({link}) in #{topic.decision.channel_name}.",
    ]
    if entry.why_missing:
        lines += ["", f"**No reason was given.** {entry.question or 'Can someone say why?'}"]
    problems = private_details(text)
    if problems:
        lines += ["", f"**Fix before merging:** the text seems to hold {', '.join(problems)}. It won't publish until that's gone."]
    unnamed = {m.author for m in conversation if not m.known_author and len(m.author) > 2}
    leaked = sorted(n for n in unnamed if n.lower() in text.lower())
    if leaked:
        lines += ["", f"**Check the names:** {', '.join(leaked)} may not want to be named in public. Edit the text or add them to config.yaml."]
    return "\n".join(lines + ["", "---", "", text]) + "\n"
