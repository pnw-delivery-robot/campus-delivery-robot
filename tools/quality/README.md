# Code checks

One command says whether a change made the code worse:

```
pip install -r tools/quality/requirements.txt      # ruff, pyright, vulture, lizard: MIT, pinned
python tools/quality/check.py                      # my working copy against main
python tools/quality/check.py --report tools/      # everything there is today, under one folder
python tools/quality/functions.py "point inside a polygon"      # does it already exist?
```

`check.py` measures the code on `main` and in your working copy, and fails only when a file has **more** findings of a kind
than it had. CI runs it on every pull request. In Claude Code, `after_edit.py` runs the quick part after each edit
(`.claude/settings.json`) and shows the agent what that edit added.

## What it finds

| Finding | Meaning | What to do |
| --- | --- | --- |
| `F401`, `B023`, `BLE001`, ... | [ruff](https://docs.astral.sh/ruff/rules/)'s own codes; the chosen rules are in `ruff.toml` | the page of the rule says |
| `report...` | pyright: a call, a name or a `None` that does not fit | fix it, or check for `None` |
| `COPY` | a function that is the same code as another one, even with other names | keep one, import it. A copy that has to stay, such as a check with code of its own: `# copy on purpose: the reason` beside its name |
| `DEAD` | nothing calls it, in Python or C# | delete it; git remembers |
| `COMPLEX`, `LONG`, `PARAMETERS`, `LONG-FILE` | over 20 paths, 100 lines, 9 parameters, or 800 lines in a file | give the steps names of their own |
| `SWALLOWED`, `S110` | a caught error that nobody hears of | handle it or let it through |
| `SUPPRESSED` | a check switched off without saying why | `# noqa: RULE - the reason` |
| `NO-ASSERT` | a test that passes whatever the code does | assert the result |
| `UNFINISHED`, `COPY-NAME` | "in a real implementation ..."; `gen_campus_v2.py` | finish it; change the first version |

What is over a size limit already may grow by a tenth in one change, so that a small fix in a big function is not blocked.

Not judged: `.claude/` (vendored skills) and `docs/` (scripts of dated reports, kept as they ran). Limits: the C# is not
compiled here, so there are no C# types or Unity analyzers; dead C# is found by name, and code that only the private interiors
repository calls looks dead, so look there before deleting.

## The reviewer

What no rule can decide goes to an agent: logic that exists under another name and another algorithm, a sensor value with no age,
a default that hides a failure, a comment that is not true, a test that proves nothing. In Claude Code: "use the code-reviewer agent on
this change". It runs in the session of whoever asks, so it needs no API key in CI, and it never blocks a merge. `review_case/` is a
change with planted faults: run the reviewer on it after every edit of its instructions.

## Why it is built this way

- **Compare, do not list.** The usual way is a file with today's findings that are allowed. Two pull requests then
  conflict in it, and an agent in a hurry can add its own finding to it. Measuring both sides needs no such file. The price is
  that the first run measures twice; `main`'s result is then kept in `build/quality/`.
- **Tools that exist, and little of our own.** ruff, pyright, vulture and lizard do most of it. Ours is only the comparison, the
  search, and the copies: a copy detector for text misses a copy with new names, which is the kind agents write.
- **Not used:** `python-doctor` (MIT) wraps ruff, vulture, bandit and radon into one score from 0 to 100, for Python alone; a score
  hides which finding is new. `desloppify` (its own licence, OSNL-0.2) needs a model for half of its result and keeps its own state,
  so two runs can disagree; a check that blocks a merge should not.
- **No reformatting.** A formatter would rewrite nearly every line (the geometry code is laid out by hand), break every open branch and
  hide the history, for no fault it would fix.
