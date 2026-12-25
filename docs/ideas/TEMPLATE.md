# <The idea in a few plain words>

<!-- Copy this file to docs/ideas/YYYY-MM-DD-<short-name>.md. Keep it to one page.
     Fill in and push part 1 BEFORE the first run that counts. Fill in part 2 after it. -->

| | |
| --- | --- |
| State | planned / running / kept / dropped / can't tell yet |
| Who | <a name, or the agent and who asked> |
| Tool and version | <name, version or commit, link, licence> |
| Where it ran | <computer only: which simulator / bench / real cart> |

## Part 1: before the run

**We think this could work because** <one or two sentences: the problem on our cart, and why this might fix it>.

**What we compare it with:** <what we do today, on the same runs>.

**Pass line:** <one number and its limit, on a stated number of runs, for example "at most 5 of 100 trips fail">.

**We drop it if:** <the result, cost or time that ends it>.

**What a pass would not prove:** <for example "says nothing about the real cart: the campus has no rain">.

Written on <date>, commit <the commit that added part 1>.

## Part 2: after the run

**Result:** <the number against the pass line, and how many runs>. **Passed / failed / can't tell.**

**Kept or dropped:** <which, and why. If we kept it despite a fail, say who decided>.

**What went wrong or surprised us:** <failed runs count too; never leave this out>.

**Do it again:** `<the exact command>`, <settings, random seed, where the raw results are>.

**Next:** <one step, or "nothing">.

<!-- If the pass line had to change after a run, keep the old line, add the new one with the date and the reason,
     and run again on fresh cases. Then add or update the row in docs/ideas/README.md. -->
