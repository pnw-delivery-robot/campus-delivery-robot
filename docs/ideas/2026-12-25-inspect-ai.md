# Let a tool hold our pass lines (Inspect AI)

| | |
| --- | --- |
| State | kept for tests of AI; can't tell yet for a live model |
| Who | Claude, asked by Jih |
| Tool and version | [Inspect AI](https://inspect.aisi.org.uk) 0.3.298, free, no account |
| Where it ran | computer only |

**No pass line was written for Inspect itself.** It was the scorer of [Ask the cart why it stopped](2026-12-25-ros-mcp.md), so read this as a finding, not an exam.

**We thought this could work because** a test of an AI needs the cases, the right answers and the score in one place that anyone can rerun.

**What happened:**
- It scored the same 24 carts three ways (Claude, script, monitor's word) with one command each, and gave the same counts as a separate hand-written check: 24, 24 and 14.
- **Without a paid API key it can't ask Claude itself.** Claude Code agents asked the carts and Inspect scored their saved answers.
- The live way, where Inspect starts the cart and the model asks it, ran from start to end with a pretend model only. With a real one it needs an API key, which costs money, so nobody has run it.
- For checks without AI in them, pytest does the same with less.

**Kept or dropped:** kept for tests where an AI answers. Not for the cart's own tests.

**Do it again:** `inspect eval inspect_task.py@ask_the_cart`, see [tools/ask_cart](../../tools/ask_cart/README.md).

**Next:** nothing until there is an API key.
