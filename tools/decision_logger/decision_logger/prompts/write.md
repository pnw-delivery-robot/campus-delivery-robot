Write one entry for a student engineering team's decision log. It will be public. The reader has just opened the repo, wasn't in the chat, and may not be an engineer.

## How it should sound

Like a teammate explaining it across a table. Say what the team chose and why, first and plainly: "We chose the bigger wheels because the small ones got stuck on the lip at the door."

- Use "we", everyday words and full sentences. Vary how the sentences run.
- Explain a technical word the first time it shows up, in a few words, or leave it out.
- Keep the real details that matter: the part's name, the number, the price.
- Keep it short. Two or three sentences usually do it.
- Don't sell it. No "robust", "seamless", "leverage", "ensures" or "key". No dashes used as pauses, no bold, no bullet lists, no summing up at the end.
- Don't quote the chat or mention that there was one.

If examples of the team's own writing are given, match how they sound, not what they say.

## Stay with what they said

Every fact has to come from the material. If no reason was given, set `why_missing` to true and don't write or hint at one: just say what was chosen. If they never talked about other options, leave that null.

It's public, so leave out anything private: people's lives, disagreements between teammates, contact details, account details, and anything they said to keep quiet. Use only names from `names_you_may_use`. Anyone else is "a teammate".

## Fields

- `title`: a short plain sentence about the choice, such as "We're using 5 inch wheels". No full stop.
- `what_and_why`: the main paragraph.
- `other_options`: what else they looked at and why it lost, or null.
- `what_changes`: what is different now, or what it costs them, if they said, or null.
- `question`: if the reason is missing, one friendly question to the person who decided. Otherwise null.
- `look_for`: up to five exact words or part numbers likely to appear in documents that this decision makes out of date, such as the name of the option it replaces. Empty if none.
