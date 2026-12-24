"""Decided, or still talking? This is the part that needs to be smart.

It happens in three passes, and a decision has to survive all of them:
  1. Claude reads the new messages next to every open topic and says where each topic stands.
  2. Plain code checks its homework: the message that settled it must exist and say what Claude quoted.
  3. After the topic has been quiet for a while, a second Claude tries to argue it isn't settled.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

from .chat import Discord, Message, id_to_time
from .state import DECIDED, DROPPED, STILL_TALKING, Pointer, State, Topic

BATCH_CHARACTERS = 300_000
CONTEXT_MESSAGES = 30


class TopicUpdate(BaseModel):
    topic: str = Field(description="The id of an open topic, like t004, or 'new'")
    title: str
    state: Literal["still_talking", "decided", "dropped", "already_written"]
    summary: str = Field(description="Where it stands, in one or two plain sentences")
    choice: str | None = Field(description="What was picked, or null")
    reason: str | None = Field(description="Why, only if someone said why. Otherwise null")
    reason_messages: list[str] = Field(description="Messages that give the reason, like m12")
    decided_by: list[str] = Field(description="Names of the people who settled it")
    decision_message: str | None = Field(description="The one message that settled it, like m12")
    decision_quote: str | None = Field(description="The exact words in that message that settle it")
    evidence: list[str] = Field(description="Every message that matters to this topic, like m12")
    open_points: list[str] = Field(description="Anything unresolved that could still change the choice")
    written_as: str | None = Field(description="The entry that already records this, like D-013, or null")
    changes_entry: str | None = Field(description="The entry this new choice replaces, like D-013, or null")


class Verdict(BaseModel):
    topics: list[TopicUpdate]


class SecondOpinion(BaseModel):
    case_against: str = Field(description="The strongest honest case that this isn't settled")
    settled: bool
    reason_is_theirs: bool = Field(description="True if the team really gave this reason")


class Transcript:
    """Messages written out for Claude, with short names (m1, m2) in place of long ids."""

    def __init__(self, messages: list[Message], timezone: str, seen: set[int] = frozenset()):
        self.by_ref: dict[str, Message] = {}
        ordered = sorted({m.id: m for m in messages}.values(), key=lambda m: m.id)
        refs = {}
        for number, message in enumerate(ordered, 1):
            refs[message.id] = f"m{number}"
            self.by_ref[f"m{number}"] = message
        rooms: dict[str, list[str]] = {}
        zone = ZoneInfo(timezone)
        for message in ordered:
            when = message.when.astimezone(zone).strftime("%a %b %d %H:%M")
            line = f"[{refs[message.id]}] {when} {message.author}"
            if message.reply_to in refs:
                line += f" (replying to {refs[message.reply_to]})"
            if message.id in seen:
                line += " (read before)"
            line += f": {message.text}"
            if message.reactions:
                line += f"  {{reactions: {message.reactions}}}"
            rooms.setdefault(message.channel, []).append(line)
        self.text = "\n\n".join(f"#{name}\n" + "\n".join(lines) for name, lines in rooms.items())

    def pointer(self, ref: str | None) -> Pointer | None:
        message = self.by_ref.get(ref or "")
        return Pointer(message.id, message.channel_id, message.channel) if message else None


def batches(messages: list[Message]) -> list[list[Message]]:
    """Split by time, never by channel, so a change of mind is always read after the first answer."""
    groups, size = [[]], 0
    for message in messages:
        cost = len(message.text) + 60
        if groups[-1] and size + cost > BATCH_CHARACTERS:
            groups.append([])
            size = 0
        groups[-1].append(message)
        size += cost
    return [g for g in groups if g]


def judge(claude, state: State, new: list[Message], context: list[Message], log_entries: str, config: dict) -> None:
    """Pass 1 and 2: update every topic the new messages touch."""
    seen = {m.id for m in context} - {m.id for m in new}
    transcript = Transcript(context + new, config["timezone"], seen)
    open_topics = [t for t in state.topics.values() if t.state != DROPPED]
    material = "\n\n".join([
        f"<who_decides>\n{config.get('who_decides') or 'Not written down.'}\n</who_decides>",
        f"<decision_log>\n{log_entries or 'Empty so far.'}\n</decision_log>",
        f"<open_topics>\n{describe(open_topics) or 'None yet.'}\n</open_topics>",
        f"<chat>\n{transcript.text}\n</chat>",
    ])
    for update in claude.ask("judge", material, Verdict).topics:
        apply(state, update, transcript)


def describe(topics: list[Topic]) -> str:
    lines = []
    for t in topics:
        lines.append(f"{t.id} | {t.title} | {t.state} | {t.summary}")
        if t.choice:
            lines.append(f"    choice so far: {t.choice}; reason: {t.reason or 'not given'}")
        if t.written_as:
            lines.append(f"    recorded as {t.written_as}")
        lines += [f"    open: {point}" for point in t.open_points]
    return "\n".join(lines)


def apply(state: State, update: TopicUpdate, transcript: Transcript) -> Topic | None:
    """Pass 2: keep only what the messages back up, then store it."""
    evidence = [p for p in map(transcript.pointer, update.evidence) if p]
    decision = transcript.pointer(update.decision_message)
    topic = state.topics.get(update.topic)
    if topic is None:
        if not evidence and not decision:
            return None  # a topic with no message behind it was made up
        topic = state.new_topic(update.title)

    standing, open_points = update.state, list(update.open_points)
    if standing == DECIDED:
        doubt = doubt_about(update, transcript)
        # Settled on an earlier day and only mentioned again now: keep what settled it then.
        if doubt and topic.state == DECIDED and topic.decision and decision is None and not open_points:
            decision, doubt = topic.decision, None
            update = update.model_copy(update={"choice": topic.choice})
        if doubt:
            standing = STILL_TALKING
            open_points = open_points or [doubt]

    has_reason = bool(update.reason) and any(transcript.pointer(r) for r in update.reason_messages)
    if has_reason:
        topic.reason = update.reason
    elif not same(update.choice, topic.choice):
        topic.reason = None  # an old reason doesn't carry over to a new choice

    topic.title, topic.summary, topic.state = update.title, update.summary, standing
    topic.choice, topic.open_points = update.choice, open_points
    topic.changes_entry = update.changes_entry
    topic.written_as = update.written_as or topic.written_as
    topic.decision = decision if standing == DECIDED else None
    if standing == DECIDED:
        topic.decided_by = update.decided_by or topic.decided_by
    merged = {p.message: p for p in topic.evidence + evidence + ([decision] if decision else [])}
    topic.evidence = [merged[key] for key in sorted(merged)]
    return topic


def doubt_about(update: TopicUpdate, transcript: Transcript) -> str | None:
    message = transcript.by_ref.get(update.decision_message or "")
    if message is None:
        return "No single message settles this yet."
    if not update.decision_quote or squash(update.decision_quote) not in squash(message.text):
        return "The message that was meant to settle this doesn't say so."
    if not update.choice:
        return "It isn't clear what was picked."
    if update.open_points:
        return update.open_points[0]
    return None


def squash(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def same(a: str | None, b: str | None) -> bool:
    return squash(a or "") == squash(b or "")


def ready_to_write(state: State, now: datetime, quiet_hours: float) -> list[Topic]:
    """Decided, not written yet, and nobody has added anything for a while."""
    return [
        t for t in state.topics.values()
        if t.state == DECIDED and t.decision and t.drafted_for != t.decision.message
        and now - id_to_time(t.last_message) >= timedelta(hours=quiet_hours)
    ]


def reread(discord: Discord, topic: Topic) -> list[Message]:
    """Fetch the conversation behind a topic again. If the deciding message was deleted, it won't be there."""
    found: dict[int, Message] = {}
    for pointer in topic.evidence[-12:] + ([topic.decision] if topic.decision else []):
        if pointer.message not in found:
            for message in discord.around(pointer.channel, pointer.channel_name, pointer.message, CONTEXT_MESSAGES):
                found[message.id] = message
    return sorted(found.values(), key=lambda m: m.id)


def second_opinion(claude, topic: Topic, conversation: list[Message], config: dict) -> bool:
    """Pass 3: a fresh reader looks for the reason this isn't settled. Doubt sends it back to the open pile."""
    if topic.decision.message not in {m.id for m in conversation}:
        topic.state, topic.open_points = STILL_TALKING, ["The message that settled this was deleted."]
        topic.decision = None
        return False
    transcript = Transcript(conversation, config["timezone"])
    material = "\n\n".join([
        f"<who_decides>\n{config.get('who_decides') or 'Not written down.'}\n</who_decides>",
        f"<claim>\nTopic: {topic.title}\nThey chose: {topic.choice}\nReason: {topic.reason or 'none given'}\n</claim>",
        f"<chat>\n{transcript.text}\n</chat>",
    ])
    opinion = claude.ask("second_opinion", material, SecondOpinion)
    if not opinion.settled:
        topic.state, topic.open_points = STILL_TALKING, [opinion.case_against]
        topic.decision = None
        return False
    if not opinion.reason_is_theirs:
        topic.reason = None
    return True
