# AgentSociety: made-up people who also move

| | |
| --- | --- |
| State | not run, decided from reading |
| Who | an agent, asked by jih to compare it with MiroFish |
| Tool and version | AgentSociety 2, https://github.com/tsinghua-fib-lab/AgentSociety, read on 26 Dec 2026, Apache-2.0 |
| Where it ran | nowhere |

**The idea:** unlike MiroFish, its people have places and move over a map on foot or by car (its `mobility_space` module). So one
tool could decide why people go and also move them.

**Against it, for our case:**

- It needs a language model for every person. A 2026 study (arXiv 2606.13835, Santos, Viana and Silva) ran about 500 such
  people for a week in Paris and ten days in Shanghai, and puts the cost at about 175 and 192 dollars at a cheap model's prices (AgentSociety 1 with small changes, not version 2).
- That study found what people do and in which order fairly close to real data, but not where they go: the lengths of
  their trips were 9 to 15 km away from the real ones on average.
- Where and when is exactly what a class timetable already tells us, for free.

**So:** the timetable and SUMO decide where and when. A language-model crowd is only asked what a timetable cannot know.
Its licence would let us use its code, unlike MiroFish's. Look at it again if we want people who change plans half way.

**What this does not prove:** we did not run it. The study used older settings and whole cities, not a campus.
