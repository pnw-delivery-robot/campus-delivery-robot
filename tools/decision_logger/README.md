# Decision logger

Teams decide things in chat, then forget to write them down. A month later nobody remembers why the motor is the one it is.

This reads the team's Discord once a day, works out what was really decided, and writes it up for
[`log/DECISIONS.md`](../../log/DECISIONS.md) in plain words: we chose this because of that. If people are still going
back and forth, it leaves the topic alone and keeps watching.

**It runs every morning**, from a private repo, since 24 December 2026. It has read the real server, and Jih agreed with
what it called decided and what it left open. That is one read of two weeks of chat, so keep checking what it proposes.

## What happens each day

1. **Read.** It collects the messages that are new since last time, from every channel it can see. It never posts anything.
2. **Judge.** Claude goes through them next to every topic still open and says where each one stands. "I'd go with X" is
   an opinion. "ok lets go with X", from someone who gets to call it, is a decision.
3. **Check.** Ordinary code makes sure the message that settled it exists and says what Claude quoted. The topic then
   has to stay quiet for 12 hours. After that Claude looks again, this time trying to argue that it *isn't* settled.
   Any real doubt and it goes back to "still deciding".
4. **Write.** What's left becomes a short entry. If nobody said why, it says so and asks. It never makes up a reason.
5. **A person says yes.** Each decision arrives as a pull request in a private repo. Merge it if it's right, close it
   if it isn't. Only merged ones go on to this public repo, as a normal pull request with a list of lines elsewhere in
   the docs that may now be out of date.

There is also a page, `TOPICS.md`, in the private repo that shows what's decided, what's still open and what it's
waiting on.

Nothing has to stay running. A GitHub job starts, does this, and stops.

## Why there are two repos

This repo is public, and so is every pull request on it. The chat isn't. So the job runs in a small private repo, and the
wording gets a person's yes there before anything shows up here.

## What happens to people's messages

- They're read from Discord, sent to Claude through Anthropic's API to be judged, and not saved by this tool. What it
  keeps is a short summary of each topic, the names of who decided, and links back to the messages. Delete a deciding
  message before its entry is drafted and the decision goes back to open.
- The default model, Claude Opus 5.6, needs Anthropic's 30-day data retention, so Anthropic may hold what it was sent for that long.
- Channels with "resource", "secret", "password" or "credential" in the name are skipped, because that's where the team
  keeps its keys. Anything elsewhere that looks like a key is blanked out before it is sent.
- Anyone can ask to be left out (`leave_out_people` in the settings), or to have what's kept about them deleted.
- Tell the team before switching it on. Discord also expects a bot's owner to have a privacy policy that says all this.

## Switching it on

About 20 minutes, once. You paste the keys into GitHub yourself; nobody else needs to see them.

1. **Make the private repo** and copy everything in [`private_repo/`](private_repo) into it, including the hidden `.github`
   folder and `.gitignore`. Fill in `config.yaml`. `who_decides` matters most.
2. **Let its jobs open pull requests:** in that repo, Settings, Actions, General, tick "Allow GitHub Actions to create
   and approve pull requests".
3. **Set up the bot.** An existing one is fine. In the [Discord Developer Portal](https://discord.com/developers/applications),
   open it, go to Bot, and turn on Message Content. On the server it needs only View Channels and Read Message History,
   plus Connect if you want voice channels' text chat.
4. **Get a Claude API key** from the [Claude Console](https://platform.claude.com/). A Max plan comes with
   [$100 of API credit a month](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers), but you
   have to claim it once: claude.ai, Settings, Billing, API credits.
5. **Make a GitHub token** for the last step: a fine-grained token for this repo only, with read and write on Contents and
   Pull requests.
6. **Add the three keys** to the private repo under Settings, Secrets and variables, Actions: `DISCORD_BOT_TOKEN`,
   `ANTHROPIC_API_KEY` and `PUBLIC_REPO_TOKEN`.
7. **See what the bot sees.** In the private repo, go to Actions and run "Check the setup". It lists the channels and the
   people without sending anything to Claude. Use it to fill in `people` in `config.yaml`.
8. **Try the judgement** (below), then press "Run workflow" on "Read the chat". To catch up on older decisions, give
   it a start date.
9. When you trust it, uncomment the two `schedule` lines in `daily.yml` to run it every morning, and check the next day that it did.
   GitHub never started ours: a scheduled Claude task presses "Run workflow" instead.

## Is it any good at judging?

[`examples/conversations.yaml`](examples/conversations.yaml) has made-up chats with a known right answer: a favourite nobody
called, a joke, a yes to a different question, a change of mind in another channel. Run them all through the real steps:

```bash
cd tools/decision_logger
pip install -r requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python -m decision_logger evaluate
```

When it gets a real one wrong, add a made-up version of that chat to the file, then adjust
[`prompts/judge.md`](decision_logger/prompts/judge.md) until it passes. That's how it gets smarter without breaking what
already worked.

The rest of the code has ordinary tests that need no keys: `pip install pytest`, then `python -m pytest`.

## Using it for another team

Nothing about this robot is in the code. The server, the people, who decides what and where the log lives are all in
`config.yaml`. The two workflow files name this repo; change that and it works somewhere else. It expects a decision log
whose entries start with `## D-001`.

## What it can't do yet

- It reads text. It knows a picture or a voice call happened, but not what was in it.
- Private threads are skipped once they're archived.
- If someone explains a decision after its draft was made, add the reason to the draft by hand.
- It points at documents that may be out of date. It doesn't edit them.
