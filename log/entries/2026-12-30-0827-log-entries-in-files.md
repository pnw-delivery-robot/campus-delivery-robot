## 2026-12-30 (a log entry is a file of its own) · Claude, for Jih · docs/log-without-clashes
Goal: every open pull request clashed with main in `log/LOG.md` after every merge, because each writes its entry at the top of that page.
Did: an entry is now a new file, `log/entries/YYYY-MM-DD-HHMM-what.md`. `log/LOG.md` keeps what came before and says so at its top. CI asks for a new file with such a name. The rules, the
template and the skills that say how to write or read the log are changed with it. Notes in the C# files point at entries of 10 to 18 December, which stay in `log/LOG.md`.
Evidence: ten open pull requests clashed with main on 30 Dec, every one in the log page. With each entry moved to a file and all ten merged one after the other in a scratch copy, six go in
without a clash. The other four change the same lines of `log/state.yaml`, `log/STATUS.md` or a README as another one, which a person has to settle.
The CI rule was tried on eight made-up changes. The checks on links, route numbers, size and speed pass.
Rejected: git's union rule for this one page (`merge=union`). It joins the open branches well here, but I could not show that GitHub's own merge follows it, and it says nothing when it mixes two entries.
Not solved: two pull requests that change the same line of `log/STATUS.md` or `log/state.yaml` still clash, and should: only one can be true.
