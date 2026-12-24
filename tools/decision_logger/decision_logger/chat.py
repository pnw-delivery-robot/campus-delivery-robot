"""Reading Discord. Read-only: nothing in this file can post, edit or delete a message.

Nothing here saves a message either. The bot reads what it needs, uses it, and forgets it.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .guard import hide_secrets

API = "https://discord.com/api/v10"
USER_AGENT = "DiscordBot (https://github.com/pnw-delivery-robot/campus-delivery-robot, 0.1)"
DISCORD_EPOCH_MS = 1420070400000
HOLDS_MESSAGES = {0, 2, 5, 13}  # text, voice, announcement, stage
HOLDS_THREADS = {0, 5, 15, 16}  # text, announcement, forum, media
PEOPLE_TALKING = {0, 19, 21}  # a message, a reply, the message a thread grew from


class DiscordError(RuntimeError):
    def __init__(self, status: int, text: str):
        super().__init__(text)
        self.status = status


@dataclass
class Message:
    id: int
    channel_id: int
    channel: str
    author: str
    text: str
    known_author: bool = True  # False: this person has no public name in config.yaml
    reply_to: int | None = None
    reactions: str = ""

    @property
    def when(self) -> datetime:
        return id_to_time(self.id)


@dataclass
class Reading:
    messages: list[Message] = field(default_factory=list)
    newest: dict[str, int] = field(default_factory=dict)  # channel id -> last message read
    skipped: list[str] = field(default_factory=list)


def id_to_time(message_id: int) -> datetime:
    return datetime.fromtimestamp(((message_id >> 22) + DISCORD_EPOCH_MS) / 1000, tz=timezone.utc)


def time_to_id(moment: datetime) -> int:
    return max(0, int(moment.timestamp() * 1000) - DISCORD_EPOCH_MS) << 22


class Discord:
    def __init__(self, token: str, config: dict):
        self._token = token
        self.config = config
        self.people = {str(k).lower(): v for k, v in (config.get("people") or {}).items()}
        self.left_out = {str(n).lower() for n in config.get("leave_out_people") or []}

    def get(self, path: str, **params):
        url = f"{API}{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(
            url, headers={"Authorization": f"Bot {self._token}", "User-Agent": USER_AGENT}
        )
        for attempt in range(6):
            try:
                with urllib.request.urlopen(request, timeout=30) as reply:
                    return json.load(reply)
            except urllib.error.HTTPError as error:
                if error.code == 429 and attempt < 5:
                    time.sleep(float(json.load(error).get("retry_after", 1)) + 0.25)
                elif error.code >= 500 and attempt < 5:
                    time.sleep(2**attempt)
                elif error.code == 401:
                    raise DiscordError(401, "Discord refused the bot token. Is DISCORD_BOT_TOKEN current?") from None
                else:
                    raise DiscordError(error.code, f"Discord answered {error.code} for {path}") from None

    # --- which server ---

    def find_server(self) -> str:
        """Fill in the server's id if config.yaml leaves it out. The bot is usually in only one."""
        servers = self.get("/users/@me/guilds")
        wanted = str(self.config.get("discord_server_id") or "")
        matches = [s for s in servers if s["id"] == wanted] if wanted else servers
        if len(matches) != 1:
            names = ", ".join(f"{s['name']} ({s['id']})" for s in servers) or "none"
            raise DiscordError(200, f"Put the right discord_server_id in config.yaml. The bot is in: {names}.")
        self.config["discord_server_id"] = matches[0]["id"]
        return matches[0]["name"]

    # --- which channels ---

    def channels(self) -> tuple[list[dict], list[str]]:
        """Every channel and thread the bot can see, minus the ones config.yaml says to skip."""
        guild = self.config["discord_server_id"]
        listed = self.get(f"/guilds/{guild}/channels")
        kept, skipped, blocked = [], [], set()
        for channel in listed:
            if self._is_off_limits(channel["name"]):
                blocked.add(channel["id"])
                skipped.append(f"#{channel['name']} (config.yaml)")
            else:
                kept.append(channel)
        # A category called "private resources" hides everything inside it too.
        inside = [c for c in kept if c.get("parent_id") in blocked]
        blocked |= {c["id"] for c in inside}
        skipped += [f"#{c['name']} (config.yaml)" for c in inside]
        kept = [c for c in kept if c["id"] not in blocked]
        by_id = {c["id"]: c for c in kept}

        threads = {t["id"]: t for t in self.get(f"/guilds/{guild}/threads/active")["threads"]}
        for channel in kept:
            if channel["type"] in HOLDS_THREADS:
                try:
                    for thread in self._archived_threads(channel["id"]):
                        threads[thread["id"]] = thread
                except DiscordError as error:
                    if error.status != 403:
                        raise
        rooms = [c for c in kept if c["type"] in HOLDS_MESSAGES]
        for thread in threads.values():
            parent = by_id.get(thread.get("parent_id"))
            if parent and not self._is_off_limits(thread["name"]):
                rooms.append({**thread, "name": f"{parent['name']} / {thread['name']}"})
        return rooms, skipped

    def _is_off_limits(self, name: str) -> bool:
        words = self.config.get("skip_channels_containing") or []
        return any(str(word).lower() in name.lower() for word in words)

    def _archived_threads(self, channel_id: str):
        before = {}
        while True:
            page = self.get(f"/channels/{channel_id}/threads/archived/public", limit=100, **before)
            yield from page["threads"]
            if not page.get("has_more") or not page["threads"]:
                return
            before = {"before": page["threads"][-1]["thread_metadata"]["archive_timestamp"]}

    # --- which messages ---

    def read_new(self, cursors: dict[str, int], start: int) -> Reading:
        """Everything said since the last run (or since `start` in a channel never read before)."""
        rooms, skipped = self.channels()
        reading = Reading(skipped=skipped)
        raw_count = empty_count = 0
        for room in rooms:
            after = int(cursors.get(room["id"], start))
            if int(room.get("last_message_id") or 0) <= after:
                continue
            try:
                raw = self._after(room["id"], after)
            except DiscordError as error:
                if error.status != 403:
                    raise
                reading.skipped.append(f"#{room['name']} (the bot has no access)")
                continue
            if raw:
                reading.newest[room["id"]] = max(int(m["id"]) for m in raw)
            typed = [m for m in raw if _typed_by_a_person(m)]
            raw_count += len(typed)
            empty_count += sum(_looks_blank(m) for m in typed)
            reading.messages += [self._clean(m, room) for m in typed if not _looks_blank(m)]
        _complain_if_blank(raw_count, empty_count)
        reading.messages.sort(key=lambda m: m.id)
        return reading

    def _after(self, channel_id: str, after: int) -> list[dict]:
        found = []
        while True:
            page = self.get(f"/channels/{channel_id}/messages", limit=100, after=after)
            found += page
            if len(page) < 100:
                return found
            after = max(int(m["id"]) for m in page)

    def who_talks_where(self) -> tuple[list[str], list[str], dict[str, str]]:
        """For checking the setup: rooms the bot can read, rooms it can't, and who spoke lately.

        It looks at up to 100 recent messages a room to see the names and that text comes through.
        """
        rooms, skipped = self.channels()
        readable, people = [], {}
        raw_count = empty_count = 0
        for room in rooms:
            try:
                raw = self.get(f"/channels/{room['id']}/messages", limit=100)
            except DiscordError as error:
                if error.status != 403:
                    raise
                skipped.append(f"#{room['name']} (the bot has no access)")
                continue
            readable.append(room["name"])
            typed = [m for m in raw if _typed_by_a_person(m)]
            raw_count += len(typed)
            empty_count += sum(_looks_blank(m) for m in typed)
            for user in (m["author"] for m in typed):
                people[user["username"]] = user.get("global_name") or user["username"]
        _complain_if_blank(raw_count, empty_count)
        return readable, skipped, people

    def around(self, channel_id: int, channel: str, message_id: int, limit: int = 30) -> list[Message]:
        """The conversation around one message, read again from Discord. Empty if it's gone."""
        try:
            raw = self.get(f"/channels/{channel_id}/messages", around=message_id, limit=limit)
        except DiscordError as error:
            if error.status in (403, 404):
                return []
            raise
        room = {"id": channel_id, "name": channel}
        return [self._clean(m, room) for m in raw if _typed_by_a_person(m) and not _looks_blank(m)]

    # --- tidying one message ---

    def name_of(self, user: dict) -> tuple[str, bool]:
        known = self.people.get(user["username"].lower())
        return (known, True) if known else (user.get("global_name") or user["username"], False)

    def _clean(self, raw: dict, room: dict) -> Message:
        author, known = self.name_of(raw["author"])
        text = raw.get("content") or ""
        for forwarded in raw.get("message_snapshots") or []:
            text += f"\n(forwarded) {forwarded['message'].get('content', '')}"
        for person in raw.get("mentions") or []:
            shown = "@" + self.name_of(person)[0]
            text = text.replace(f"<@{person['id']}>", shown).replace(f"<@!{person['id']}>", shown)
        text += "".join(f" [file: {a['filename']}]" for a in raw.get("attachments") or [])
        if raw["author"]["username"].lower() in self.left_out:
            author, text = "someone who opted out", "[left out]"
        reply = raw.get("message_reference") or {}
        reactions = " ".join(f"{r['emoji'].get('name')} {r['count']}" for r in raw.get("reactions") or [])
        return Message(
            id=int(raw["id"]),
            channel_id=int(room["id"]),
            channel=room["name"],
            author=author,
            known_author=known,
            text=hide_secrets(text.strip()),
            reply_to=int(reply["message_id"]) if raw["type"] == 19 and reply.get("message_id") else None,
            reactions=reactions,
        )


def _complain_if_blank(raw_count: int, empty_count: int) -> None:
    if raw_count >= 5 and empty_count == raw_count:
        raise DiscordError(
            200,
            "Every message came back blank. Turn on Message Content for the bot: "
            "Discord Developer Portal, your app, Bot, Privileged Gateway Intents.",
        )


def _typed_by_a_person(raw: dict) -> bool:
    return raw["type"] in PEOPLE_TALKING and not raw["author"].get("bot") and not raw.get("webhook_id")


def _looks_blank(raw: dict) -> bool:
    return not any(raw.get(k) for k in ("content", "attachments", "message_snapshots", "sticker_items", "poll", "embeds"))
