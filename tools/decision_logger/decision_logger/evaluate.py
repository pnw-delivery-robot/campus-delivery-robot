"""Does the judge get it right? Runs the made-up conversations in examples/ through the real steps."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml

from .chat import Message, time_to_id
from .judge import judge, second_opinion
from .state import DECIDED, STILL_TALKING, State

EXAMPLES = Path(__file__).parent.parent / "examples" / "conversations.yaml"


def load_examples() -> list[dict]:
    return yaml.safe_load(EXAMPLES.read_text(encoding="utf-8"))


def to_messages(example: dict) -> list[Message]:
    rooms: dict[str, int] = {}
    messages = []
    for number, said in enumerate(example["chat"]):
        channel, author, text = said["in"], said["who"], said["says"]
        moment = datetime.fromisoformat(said["at"]).replace(tzinfo=timezone.utc)
        reply = said.get("reply_to")
        messages.append(Message(
            id=time_to_id(moment) + number,
            channel_id=rooms.setdefault(channel, len(rooms) + 1),
            channel=channel, author=author, text=text,
            reply_to=messages[reply].id if reply is not None else None,
            reactions=said.get("reactions", ""),
        ))
    return messages


def run_example(claude, example: dict) -> tuple[bool, str]:
    config = {"timezone": "UTC", "who_decides": example.get("who_decides")}
    state, messages = State(), to_messages(example)
    judge(claude, state, messages, [], example.get("log", ""), config)
    for topic in list(state.topics.values()):
        if topic.state == DECIDED:
            second_opinion(claude, topic, messages, config)
    return grade(example["expect"], state)


def grade(expect: dict, state: State) -> tuple[bool, str]:
    decided = [t for t in state.topics.values() if t.state == DECIDED]
    got = "; ".join(f"{t.title}: {t.state}, {t.choice or 'no choice'}, reason: {t.reason or 'none'}" for t in state.topics.values())
    if expect["state"] != DECIDED:
        right_state = expect["state"] != STILL_TALKING or any(t.state == STILL_TALKING for t in state.topics.values())
        return not decided and right_state, got or "no topics"
    if len(decided) != 1:
        return False, got or "no topics"
    topic = decided[0]
    right = (
        expect["choice"].lower() in (topic.choice or "").lower()
        and bool(topic.reason) == expect["reason_given"]
        and topic.changes_entry == expect.get("changes_entry")
    )
    return right, got


def evaluate(claude, only: str | None = None) -> int:
    examples = [e for e in load_examples() if only in (None, e["name"])]
    if not examples:
        print(f"No example is called {only}.")
        return 1
    wrong = 0
    for example in examples:
        right, got = run_example(claude, example)
        wrong += not right
        print(f"{'right' if right else 'WRONG'}  {example['name']}")
        if not right:
            print(f"       expected {example['expect']}\n       got {got}")
    print(f"\n{len(examples) - wrong} of {len(examples)} right.")
    return 1 if wrong else 0
