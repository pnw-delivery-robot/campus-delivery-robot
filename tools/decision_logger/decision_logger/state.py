"""What the logger remembers between runs: how far it read, and where each topic stands.

It keeps short summaries and message ids, never the messages themselves.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

STILL_TALKING, DECIDED, DROPPED, ALREADY_WRITTEN = "still_talking", "decided", "dropped", "already_written"


@dataclass
class Pointer:
    """Where a message lives in Discord, so it can be read again."""

    message: int
    channel: int
    channel_name: str


@dataclass
class Topic:
    id: str
    title: str
    state: str = STILL_TALKING
    summary: str = ""
    choice: str | None = None
    reason: str | None = None
    decided_by: list[str] = field(default_factory=list)
    open_points: list[str] = field(default_factory=list)
    changes_entry: str | None = None
    written_as: str | None = None
    decision: Pointer | None = None
    evidence: list[Pointer] = field(default_factory=list)
    drafted_for: int | None = None  # the decision message a draft was already made for

    @property
    def last_message(self) -> int:
        return max((p.message for p in self.evidence), default=0)


@dataclass
class State:
    cursors: dict[str, int] = field(default_factory=dict)
    topics: dict[str, Topic] = field(default_factory=dict)
    next_topic: int = 1

    def new_topic(self, title: str) -> Topic:
        topic = Topic(id=f"t{self.next_topic:03d}", title=title)
        self.next_topic += 1
        self.topics[topic.id] = topic
        return topic

    @classmethod
    def load(cls, path: Path) -> "State":
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        topics = {}
        for key, saved in data["topics"].items():
            saved["decision"] = Pointer(**saved["decision"]) if saved["decision"] else None
            saved["evidence"] = [Pointer(**p) for p in saved["evidence"]]
            topics[key] = Topic(**saved)
        return cls(cursors=data["cursors"], topics=topics, next_topic=data["next_topic"])

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def board(state: State) -> str:
    """TOPICS.md: one look at what's decided and what's still open."""
    lines = ["# Where every topic stands", "", "The logger rewrites this page on each run.", ""]
    for heading, wanted in [("Still deciding", STILL_TALKING), ("Decided", DECIDED), ("Dropped", DROPPED)]:
        topics = [t for t in state.topics.values() if t.state == wanted]
        if not topics:
            continue
        lines += [f"## {heading}", ""]
        for topic in sorted(topics, key=lambda t: -t.last_message):
            lines.append(f"- **{topic.title}**: {topic.summary}")
            lines += [f"  - Still open: {point}" for point in topic.open_points]
            if wanted == DECIDED and not topic.reason:
                lines.append("  - Nobody has said why yet.")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
