# Team goals bot

A Discord bot where leads create, update and delete team goals, and everyone sees one live board.

- **Board:** a pinned message in the goals channel lists every open goal by team: 🟦 in progress, ⬜ to do,
  🟥 blocked. It refreshes after every change.
- **One thread per goal:** findings, links and photos go there, so research doesn't get lost in chat.
- **Buttons on each goal card:** Start, Blocked, Done. They keep working after the bot restarts.
- **Daily check** at 9:00 Chicago time: overdue, due within 3 days, and blocked goals, with mentions.
- **Nothing is lost:** deletes are reversible (`/goal restore`), every change is in `/goal history`, and
  `/goal export` downloads everything as YAML.

## Commands

| Command | Who | What |
| --- | --- | --- |
| `/goal add title team owner assignee due why find done_when` | Leads | New goal, with its own thread |
| `/goal edit goal …` | Leads | Change title, team, owner text, due date, why, find, done-when, sources |
| `/goal delete goal` | Leads | Delete after a confirm button; restorable |
| `/goal restore goal` | Leads | Undo a delete |
| `/goal import` | Leads | Load `goals/research_goals.yaml`; skips ids that already exist |
| `/goal export` | Leads | Download all goals as YAML |
| `/goal board` | Leads | Post or refresh the pinned board |
| `/goal assign goal member [remove]` | Leads, or yourself | Link a Discord member as an owner and add them to the thread |
| `/goal status goal status [note]` | Owners and leads | To do, In progress, Blocked, Done |
| `/goal note goal text` | Owners and leads | Add a finding; it is posted in the goal's thread |
| `/goal list [team] [status]`, `/goal mine`, `/goal show goal`, `/goal history goal` | Everyone | Look things up |

Goal ids autocomplete as you type. "Leads" means members with the role named in `LEAD_ROLE_NAME` (default
`Lead`) or server admins. Set `ANYONE_CAN_ADD=true` to let everyone add goals.

## Set up (about 15 minutes, once)

1. **Create the bot.** At <https://discord.com/developers/applications> click New Application, name it, then
   open **Bot** and press **Reset Token**. Copy the token straight into the team's private resources channel,
   never into git. No privileged intents are needed.
2. **Invite it.** Under **OAuth2 → URL Generator** tick the `bot` and `applications.commands` scopes. Paste
   this permissions number in the Permissions field or tick the same boxes by hand: `326417640448`. That is
   View Channel, Send Messages, Embed Links, Attach Files, Read Message History, Manage Messages (to pin the
   board), Create Public Threads, Send Messages in Threads, Manage Threads. Open the generated URL and add
   the bot to the team server.
3. **Make a `#goals` channel** (a normal text channel) and a **Lead** role for Jih and Justin.
4. **Get ids.** In Discord settings turn on Developer Mode, then right-click the server → Copy Server ID, and
   right-click `#goals` → Copy Channel ID.
5. **Configure.** `cp ../.env.example .env` and fill in `DISCORD_BOT_TOKEN`, `DISCORD_GUILD_ID`,
   `GOALS_CHANNEL_ID`. Optional: `LEAD_ROLE_NAME`, `TIMEZONE` (default `America/Chicago`), `DIGEST_HOUR`
   (default 9), `GOALS_DB` (default `goals.db` here).
6. **Run it.**
   ```bash
   python -m venv .venv && .venv/bin/pip install -r requirements.txt
   .venv/bin/python bot.py
   ```
   Or with Docker, from the repo root:
   ```bash
   docker build -f discord-bot/Dockerfile -t goals-bot .
   docker run -d --restart unless-stopped --env-file .env -v goals-data:/data goals-bot
   ```
7. **Load the goals.** In Discord: `/goal import`, then `/goal assign` each owner to their goals.

The bot has to run on a machine that stays on. Good options: the Raspberry Pi 5 in the cybersecurity
budget, a lab machine, or any small always-on Linux box (`goals-bot.service` is a systemd unit for that).
On a laptop it stops when the laptop sleeps.

## Data

Goals live in a SQLite file (`goals.db`). Back it up or use `/goal export`. It is git-ignored: goal threads
may mention people and should not be in a public repo.

## Tests

```bash
.venv/bin/pip install pytest && .venv/bin/python -m pytest -q tests
```

These run offline: storage, the board text, Discord's length limits, and that every slash command
serializes. The first live run on a real server is still untested (Discord was not reachable from where
this was built).
