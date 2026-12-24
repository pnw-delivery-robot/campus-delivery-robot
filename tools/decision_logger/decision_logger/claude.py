"""The one place that talks to Claude. Everything else asks through `Claude.ask`."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import TypeVar

import anthropic
from pydantic import BaseModel

PROMPTS = Path(__file__).parent / "prompts"
Answer = TypeVar("Answer", bound=BaseModel)


class NoAnswer(RuntimeError):
    pass


class BadKey(RuntimeError):
    pass


def key_from_environment() -> str | None:
    """The API key, without the invisible marks some terminals wrap around pasted text.

    With those marks in it, the request is turned away with an empty "400" that explains nothing.
    """
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None  # the SDK then looks for an `ant auth login` sign-in
    key = re.sub(r"\x1b?\[20[01]~", "", key).strip()
    if key.startswith("apikey_"):
        raise BadKey(
            "ANTHROPIC_API_KEY holds the key's ID (apikey_...), not the key. The key starts with sk-ant- and the "
            "Console shows it only once, when you create it. If you didn't save it, make a new one."
        )
    if not re.fullmatch(r"[!-~]+", key):
        raise BadKey("ANTHROPIC_API_KEY has a space or a hidden character in it. Copy the key again and set it once more.")
    return key


class Claude:
    def __init__(self, model: str = "claude-opus-5-6", client: anthropic.Anthropic | None = None):
        self.model = model
        self.client = client or anthropic.Anthropic(api_key=key_from_environment())
        self.tokens_in = self.tokens_out = 0

    def ask(self, prompt: str, material: str, shape: type[Answer]) -> Answer:
        """Send one prompt file plus the material it needs, and get back a filled-in `shape`."""
        problem = ""
        for _ in range(2):  # an answer that breaks the shape is worth one more try
            try:
                with self.client.beta.messages.stream(
                    model=self.model,
                    max_tokens=64000,
                    system=(PROMPTS / f"{prompt}.md").read_text(encoding="utf-8"),
                    messages=[{"role": "user", "content": material}],
                    output_config={"effort": "high"},
                    output_format=shape,
                    betas=["server-side-fallback-2026-07-01"],
                    fallbacks="default",
                ) as stream:
                    reply = stream.get_final_message()
            except ValueError as error:  # cut-short JSON; API errors are not ValueErrors and pass through
                problem = type(error).__name__
                continue
            self.tokens_in += reply.usage.input_tokens
            self.tokens_out += reply.usage.output_tokens
            if reply.stop_reason == "end_turn" and reply.parsed_output is not None:
                return reply.parsed_output
            problem = str(reply.stop_reason)
            if problem == "refusal":
                break
        raise NoAnswer(f"Claude gave no usable answer to the '{prompt}' step ({problem}).")
