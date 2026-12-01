"""Team goals bot for the campus delivery robot Discord.

Slash commands (all under /goal):
  add, edit, delete, restore, import, export, board      leads only (role named by LEAD_ROLE_NAME, or admins)
  status, note                                            the goal's owners and leads
  assign                                                  leads, or a member assigning themself
  list, show, mine                                        everyone

Every goal gets its own thread in the goals channel for findings. A pinned board message in that channel
shows every open goal by team and refreshes after each change. A daily digest lists overdue, due-soon and
blocked goals.

Run:  cp ../.env.example .env  (fill in from the Discord resources channel)  &&  python bot.py
"""
from __future__ import annotations

import datetime as dt
import io
import logging
import os
import re
from pathlib import Path
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from discord.ext import commands, tasks
from dotenv import load_dotenv

import render
from goals_store import STATUS_LABEL, STATUSES, Goal, GoalError, GoalStore

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")
load_dotenv(HERE.parent / ".env")

TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "")
GUILD_ID = int(os.environ.get("DISCORD_GUILD_ID", "0") or 0)
GOALS_CHANNEL_ID = int(os.environ.get("GOALS_CHANNEL_ID", "0") or 0)
LEAD_ROLE = os.environ.get("LEAD_ROLE_NAME", "Lead")
DB_PATH = os.environ.get("GOALS_DB", str(HERE / "goals.db"))
SEED_YAML = os.environ.get("GOALS_YAML", str(HERE.parent / "goals" / "research_goals.yaml"))
TZ = ZoneInfo(os.environ.get("TIMEZONE", "America/Chicago"))
DIGEST_HOUR = int(os.environ.get("DIGEST_HOUR", "9"))
ANYONE_CAN_ADD = os.environ.get("ANYONE_CAN_ADD", "false").lower() == "true"

log = logging.getLogger("goals-bot")
store = GoalStore(DB_PATH)
STATUS_CHOICES = [app_commands.Choice(name=STATUS_LABEL[s], value=s) for s in STATUSES]
COLOR = {"todo": 0x9AA0A6, "in_progress": 0x3B82F6, "blocked": 0xE5484D, "done": 0x30A46C}


def today() -> dt.date:
    return dt.datetime.now(TZ).date()


def who(user: discord.abc.User) -> str:
    return f"{user.display_name} ({user.id})"


def is_lead(user: discord.abc.User) -> bool:
    if not isinstance(user, discord.Member):
        return False
    return user.guild_permissions.administrator or any(r.name == LEAD_ROLE for r in user.roles)


def can_touch(user: discord.abc.User, g: Goal) -> bool:
    return is_lead(user) or user.id in g.owner_ids


def goal_embed(g: Goal) -> discord.Embed:
    e = discord.Embed(title=f"{g.id} · {g.title}", color=COLOR.get(g.status, 0x888888))
    for name, value in render.detail(g, today()):
        e.add_field(name=name, value=value, inline=name in ("Status", "Owner", "Due", "Team"))
    if g.thread_id:
        e.add_field(name="Thread", value=f"<#{g.thread_id}>", inline=False)
    e.set_footer(text=f"Updated {g.updated_at[:16].replace('T', ' ')} UTC")
    return e


# ------------------------------------------------------------------------- status buttons
class StatusButton(discord.ui.DynamicItem[discord.ui.Button], template=r"goal:(?P<gid>[A-Za-z0-9\-]+):(?P<st>[a-z_]+)"):
    """Persistent buttons on each goal card: Start / Blocked / Done. They survive bot restarts."""

    def __init__(self, gid: str, st: str):
        style = {"in_progress": discord.ButtonStyle.primary, "blocked": discord.ButtonStyle.danger,
                 "done": discord.ButtonStyle.success}.get(st, discord.ButtonStyle.secondary)
        label = {"in_progress": "Start", "blocked": "Blocked", "done": "Done", "todo": "Reopen"}[st]
        super().__init__(discord.ui.Button(label=label, style=style, custom_id=f"goal:{gid}:{st}"))
        self.gid, self.st = gid, st

    @classmethod
    async def from_custom_id(cls, interaction, item, match: re.Match):
        return cls(match["gid"], match["st"])

    async def callback(self, interaction: discord.Interaction):
        try:
            g = store.get(self.gid)
            if not can_touch(interaction.user, g):
                return await interaction.response.send_message("Only this goal's owners or a lead can change it.", ephemeral=True)
            g = store.set_status(g.id, self.st, who(interaction.user))
        except GoalError as err:
            return await interaction.response.send_message(str(err), ephemeral=True)
        await interaction.response.edit_message(embed=goal_embed(g), view=card_view(g))
        await bot.after_change(g, f"{interaction.user.mention} set **{g.id}** to {STATUS_LABEL[g.status]}.", skip_thread_post=True)


def card_view(g: Goal) -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    for st in (("todo",) if g.status == "done" else ("in_progress", "blocked", "done")):
        if st != g.status:
            v.add_item(StatusButton(g.id, st))
    return v


class ConfirmDelete(discord.ui.View):
    def __init__(self, gid: str, author_id: int):
        super().__init__(timeout=60)
        self.gid, self.author_id = gid, author_id

    @discord.ui.button(label="Delete it", style=discord.ButtonStyle.danger)
    async def yes(self, interaction: discord.Interaction, _):
        if interaction.user.id != self.author_id:
            return await interaction.response.send_message("Not your confirmation.", ephemeral=True)
        g = store.delete(self.gid, who(interaction.user))
        await interaction.response.edit_message(content=f"Deleted **{g.id}** · {g.title}. `/goal restore {g.id}` brings it back.", view=None)
        await bot.after_change(g, f"{interaction.user.mention} deleted **{g.id}** · {g.title}.", skip_thread_post=False)

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def no(self, interaction: discord.Interaction, _):
        await interaction.response.edit_message(content="Kept it.", view=None)


# ------------------------------------------------------------------------- bot
class GoalsBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix=commands.when_mentioned, intents=discord.Intents.default())

    async def setup_hook(self):
        self.add_dynamic_items(StatusButton)
        self.tree.add_command(goal_group)
        if GUILD_ID:
            guild = discord.Object(id=GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)   # instant in one server
        else:
            await self.tree.sync()               # global: can take up to an hour
        self.daily.start()

    async def goals_channel(self) -> discord.TextChannel | None:
        if not GOALS_CHANNEL_ID:
            return None
        ch = self.get_channel(GOALS_CHANNEL_ID) or await self.fetch_channel(GOALS_CHANNEL_ID)
        return ch if isinstance(ch, discord.TextChannel) else None

    async def ensure_thread(self, g: Goal) -> discord.Thread | None:
        ch = await self.goals_channel()
        if ch is None:
            return None
        if g.thread_id:
            th = self.get_channel(g.thread_id)
            if th is None:
                try:
                    th = await self.fetch_channel(g.thread_id)
                except discord.HTTPException:
                    th = None
            if isinstance(th, discord.Thread):
                if th.archived:
                    await th.edit(archived=False)
                return th
        th = await ch.create_thread(name=render.clip(f"{g.id} · {g.title}", 100), type=discord.ChannelType.public_thread,
                                    auto_archive_duration=10080)
        store.set_thread(g.id, th.id)
        g = store.get(g.id)
        mentions = " ".join(f"<@{i}>" for i in g.owner_ids)
        await th.send(content=(f"{mentions} " if mentions else "") + "Post findings, links and photos here.",
                      embed=goal_embed(g), view=card_view(g))
        return th

    async def refresh_board(self):
        ch = await self.goals_channel()
        if ch is None:
            return
        goals = store.list()
        e = discord.Embed(title="Team goals", description=render.summary_counts(goals, today()), color=0x2F3136)
        for name, body in render.board(goals, today())[:25]:
            e.add_field(name=name, value=body, inline=False)
        e.set_footer(text=f"Refreshed {dt.datetime.now(TZ):%b %d %H:%M} · /goal list, /goal show <id>, /goal mine")
        row = store.db.execute("SELECT v FROM meta WHERE k = 'board_msg'").fetchone()
        if row:
            try:
                msg = await ch.fetch_message(int(row[0]))
                return await msg.edit(embed=e)
            except discord.HTTPException:
                pass
        msg = await ch.send(embed=e)
        try:
            await msg.pin()
        except discord.HTTPException:
            log.warning("Could not pin the board (needs Manage Messages).")
        store.db.execute("INSERT OR REPLACE INTO meta (k, v) VALUES ('board_msg', ?)", (str(msg.id),))
        store.db.commit()

    async def after_change(self, g: Goal, text: str, skip_thread_post: bool = False):
        try:
            if not skip_thread_post and g.thread_id:
                th = self.get_channel(g.thread_id)
                if isinstance(th, discord.Thread):
                    await th.send(text)
            await self.refresh_board()
        except discord.HTTPException as err:
            log.warning("after_change failed: %s", err)

    @tasks.loop(time=dt.time(hour=DIGEST_HOUR, tzinfo=TZ))
    async def daily(self):
        ch = await self.goals_channel()
        text = render.digest(store.list(include_done=False), today())
        if ch and text:
            await ch.send(text, allowed_mentions=discord.AllowedMentions(users=True))
        await self.refresh_board()

    @daily.before_loop
    async def before_daily(self):
        await self.wait_until_ready()


bot = GoalsBot()
goal_group = app_commands.Group(name="goal", description="Team research and build goals", guild_only=True)


async def goal_id_autocomplete(interaction: discord.Interaction, current: str):
    cur = current.lower()
    return [app_commands.Choice(name=render.clip(f"{g.id} · {g.title}", 100), value=g.id)
            for g in store.list() if cur in g.id.lower() or cur in g.title.lower()][:25]


async def team_autocomplete(interaction: discord.Interaction, current: str):
    return [app_commands.Choice(name=t, value=t) for t in store.teams() if current.lower() in t.lower()][:25]


async def deny(interaction: discord.Interaction, text: str):
    await interaction.response.send_message(text, ephemeral=True)


@goal_group.command(name="add", description="Create a goal")
@app_commands.describe(title="What needs to be found or built", team="Team, e.g. Mechanical", owner="Owner name(s) as text",
                       assignee="Discord member who owns it", due="YYYY-MM-DD", why="Why it matters",
                       find="What to find out", done_when="What counts as done")
@app_commands.autocomplete(team=team_autocomplete)
async def goal_add(interaction: discord.Interaction, title: str, team: str = "", owner: str = "",
                   assignee: discord.Member | None = None, due: str = "", why: str = "", find: str = "", done_when: str = ""):
    if not (ANYONE_CAN_ADD or is_lead(interaction.user)):
        return await deny(interaction, f"Only members with the {LEAD_ROLE} role can add goals.")
    try:
        g = store.add(title, who(interaction.user), team=team, owner=owner or (assignee.display_name if assignee else ""),
                      owner_ids=[assignee.id] if assignee else [], due=due, why=why, find=find, done_when=done_when)
    except GoalError as err:
        return await deny(interaction, str(err))
    await interaction.response.send_message(embed=goal_embed(g), view=card_view(g))
    await bot.ensure_thread(g)
    await bot.refresh_board()


@goal_group.command(name="edit", description="Change a goal's details (leads)")
@app_commands.autocomplete(goal=goal_id_autocomplete, team=team_autocomplete)
async def goal_edit(interaction: discord.Interaction, goal: str, title: str | None = None, team: str | None = None,
                    owner: str | None = None, due: str | None = None, why: str | None = None, find: str | None = None,
                    done_when: str | None = None, sources: str | None = None):
    if not is_lead(interaction.user):
        return await deny(interaction, "Only leads can edit goal details. Owners can use /goal status and /goal note.")
    try:
        g, changed = store.edit(goal, who(interaction.user), title=title, team=team, owner=owner, due=due, why=why,
                                find=find, done_when=done_when, sources=sources)
    except GoalError as err:
        return await deny(interaction, str(err))
    if not changed:
        return await deny(interaction, "Nothing changed.")
    await interaction.response.send_message(f"Updated {', '.join(changed)} on **{g.id}**.", embed=goal_embed(g))
    await bot.after_change(g, f"{interaction.user.mention} edited {', '.join(changed)}.")


@goal_group.command(name="status", description="Set a goal's status")
@app_commands.autocomplete(goal=goal_id_autocomplete)
@app_commands.choices(status=STATUS_CHOICES)
async def goal_status(interaction: discord.Interaction, goal: str, status: app_commands.Choice[str], note: str = ""):
    try:
        g = store.get(goal)
        if not can_touch(interaction.user, g):
            return await deny(interaction, "Only this goal's owners or a lead can change its status.")
        g = store.set_status(g.id, status.value, who(interaction.user), note)
    except GoalError as err:
        return await deny(interaction, str(err))
    await interaction.response.send_message(f"**{g.id}** is now {STATUS_LABEL[g.status]}." + (f" Note: {note}" if note else ""))
    await bot.after_change(g, f"{interaction.user.mention} set status to {STATUS_LABEL[g.status]}." + (f"\n> {note}" if note else ""))


@goal_group.command(name="note", description="Add a finding or update to a goal")
@app_commands.autocomplete(goal=goal_id_autocomplete)
async def goal_note(interaction: discord.Interaction, goal: str, text: str):
    try:
        g = store.get(goal)
        if not (can_touch(interaction.user, g) or ANYONE_CAN_ADD):
            return await deny(interaction, "Only this goal's owners or a lead can add notes. Post in the goal's thread instead.")
        g = store.note(g.id, who(interaction.user), text)
    except GoalError as err:
        return await deny(interaction, str(err))
    th = await bot.ensure_thread(g)
    if th:
        await th.send(f"**Note from {interaction.user.mention}:**\n{render.clip(text, 1900)}")
    await interaction.response.send_message(f"Added to **{g.id}**." + (f" See {th.mention}." if th else ""), ephemeral=True)
    await bot.refresh_board()


@goal_group.command(name="assign", description="Add or remove a Discord member as a goal owner")
@app_commands.autocomplete(goal=goal_id_autocomplete)
async def goal_assign(interaction: discord.Interaction, goal: str, member: discord.Member, remove: bool = False):
    if not (is_lead(interaction.user) or member.id == interaction.user.id):
        return await deny(interaction, "Leads can assign anyone; members can only assign themselves.")
    try:
        g = store.assign(goal, who(interaction.user), member.id, member.display_name, remove=remove)
    except GoalError as err:
        return await deny(interaction, str(err))
    verb = "removed from" if remove else "assigned to"
    await interaction.response.send_message(f"{member.mention} {verb} **{g.id}**.")
    th = await bot.ensure_thread(g)
    if th and not remove:
        await th.add_user(member)
    await bot.after_change(g, f"{member.mention} {verb} this goal by {interaction.user.mention}.")


@goal_group.command(name="list", description="List goals")
@app_commands.choices(status=STATUS_CHOICES)
@app_commands.autocomplete(team=team_autocomplete)
async def goal_list(interaction: discord.Interaction, team: str = "", status: app_commands.Choice[str] | None = None,
                    include_done: bool = False):
    goals = store.list(status=status.value if status else None, team=team or None, include_done=include_done)
    if not goals:
        return await deny(interaction, "No goals match.")
    lines = [render.one_line(g, today()) for g in goals]
    await interaction.response.send_message(render.clip("\n".join(lines), 1990), ephemeral=True,
                                            allowed_mentions=discord.AllowedMentions.none())


@goal_group.command(name="mine", description="Goals assigned to you")
async def goal_mine(interaction: discord.Interaction):
    goals = store.list(owner_id=interaction.user.id, include_done=False)
    text = "\n".join(render.one_line(g, today()) for g in goals) or "Nothing assigned to you. Leads use /goal assign."
    await interaction.response.send_message(render.clip(text, 1990), ephemeral=True, allowed_mentions=discord.AllowedMentions.none())


@goal_group.command(name="show", description="Show one goal with its buttons")
@app_commands.autocomplete(goal=goal_id_autocomplete)
async def goal_show(interaction: discord.Interaction, goal: str):
    try:
        g = store.get(goal)
    except GoalError as err:
        return await deny(interaction, str(err))
    await interaction.response.send_message(embed=goal_embed(g), view=card_view(g), allowed_mentions=discord.AllowedMentions.none())


@goal_group.command(name="delete", description="Delete a goal (leads; can be restored)")
@app_commands.autocomplete(goal=goal_id_autocomplete)
async def goal_delete(interaction: discord.Interaction, goal: str):
    if not is_lead(interaction.user):
        return await deny(interaction, "Only leads can delete goals.")
    try:
        g = store.get(goal)
    except GoalError as err:
        return await deny(interaction, str(err))
    await interaction.response.send_message(f"Delete **{g.id}** · {g.title}?", view=ConfirmDelete(g.id, interaction.user.id), ephemeral=True)


@goal_group.command(name="restore", description="Bring back a deleted goal (leads)")
async def goal_restore(interaction: discord.Interaction, goal: str):
    if not is_lead(interaction.user):
        return await deny(interaction, "Only leads can restore goals.")
    try:
        g = store.restore(goal, who(interaction.user))
    except GoalError as err:
        return await deny(interaction, str(err))
    await interaction.response.send_message(f"Restored **{g.id}**.", embed=goal_embed(g))
    await bot.refresh_board()


@goal_group.command(name="import", description="Load goals from goals/research_goals.yaml (leads; skips existing ids)")
async def goal_import(interaction: discord.Interaction, create_threads: bool = True):
    if not is_lead(interaction.user):
        return await deny(interaction, "Only leads can import goals.")
    await interaction.response.defer(thinking=True)
    try:
        added, skipped = store.import_yaml(SEED_YAML, who(interaction.user))
    except (OSError, KeyError, GoalError) as err:
        return await interaction.followup.send(f"Import failed: {err}")
    if create_threads:
        for gid in added:
            await bot.ensure_thread(store.get(gid))
    await bot.refresh_board()
    await interaction.followup.send(f"Imported {len(added)} goals" + (f": {', '.join(added)}" if added else "") +
                                    (f". Skipped {len(skipped)} that already exist." if skipped else "."))


@goal_group.command(name="export", description="Download all goals as YAML (leads)")
async def goal_export(interaction: discord.Interaction):
    if not is_lead(interaction.user):
        return await deny(interaction, "Only leads can export.")
    data = store.export_yaml().encode()
    await interaction.response.send_message(file=discord.File(io.BytesIO(data), filename=f"goals-{today()}.yaml"), ephemeral=True)


@goal_group.command(name="board", description="Post or refresh the pinned goals board (leads)")
async def goal_board(interaction: discord.Interaction):
    if not is_lead(interaction.user):
        return await deny(interaction, "Only leads can refresh the board.")
    if not GOALS_CHANNEL_ID:
        return await deny(interaction, "Set GOALS_CHANNEL_ID in the bot's .env first.")
    await interaction.response.defer(ephemeral=True)
    await bot.refresh_board()
    await interaction.followup.send("Board refreshed.", ephemeral=True)


@goal_group.command(name="history", description="Recent changes to a goal")
@app_commands.autocomplete(goal=goal_id_autocomplete)
async def goal_history(interaction: discord.Interaction, goal: str):
    rows = store.history(goal)
    if not rows:
        return await deny(interaction, f"No history for {goal}.")
    lines = [f"`{r['at'][:16].replace('T', ' ')}` {r['who'].split(' (')[0]}: {r['action']}" +
             (f" · {render.clip(r['detail'], 120)}" if r["detail"] else "") for r in rows]
    await interaction.response.send_message(render.clip("\n".join(lines), 1990), ephemeral=True)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not TOKEN:
        raise SystemExit("DISCORD_BOT_TOKEN is not set. Copy .env.example to .env and fill it in from the Discord resources channel.")
    bot.run(TOKEN, log_handler=None)


if __name__ == "__main__":
    main()
