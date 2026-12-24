"""Two safety nets: secrets never reach the AI, and private details never reach the public repo."""
from __future__ import annotations

import re

SECRETS = [
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)",
    r"https://(?:\w+\.)?discord(?:app)?\.com/api/(?:v\d+/)?webhooks/\S+",
    r"\b[\w-]{23,28}\.[\w-]{6}\.[\w-]{27,}\b",  # Discord bot token
    r"\bsk-[\w-]{16,}",
    r"\b(?:ghp|gho|ghs|ghu|ghr)_\w{20,}|\bgithub_pat_\w{20,}",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"\bAIza[\w-]{30,}",
    r"\bxox[abprs]-[\w-]{10,}",
]
# TOKEN=abc, "password: abc", "wifi password is abc"
NAMED_SECRET = re.compile(
    r"(?i)\b([\w-]*(?:token|secret|passwd|password|passcode|api[ _-]?key))(\s*(?:=|:|\bis\b)\s*)(\S{6,})"
)
PRIVATE = {
    "an email address": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "a phone number": re.compile(r"(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)"),
    "a PUID or another long number": re.compile(r"(?<![\w.])\d{9,}(?![\w.])"),
    "a Discord link": re.compile(r"(?i)\bdiscord(?:app)?\.(?:com/channels|gg)/"),
}


def hide_secrets(text: str) -> str:
    for pattern in SECRETS:
        text = re.sub(pattern, "[secret removed]", text, flags=re.DOTALL)
    return NAMED_SECRET.sub(r"\1\2[secret removed]", text)


def private_details(text: str) -> list[str]:
    """What stops this text from going public. An empty list means nothing was found."""
    found = [name for name, pattern in PRIVATE.items() if pattern.search(text)]
    if hide_secrets(text) != text:
        found.append("something that looks like a password or key")
    return found
