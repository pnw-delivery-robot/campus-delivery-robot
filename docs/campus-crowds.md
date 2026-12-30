# People on the campus: a made-up weekday

**Simulation only. Nobody has counted people on PNW's Hammond campus. Every crowd here is invented** until somebody does.
What it is for: letting the cart meet a class change before it meets a real one, and giving the rerouting work a first
table of people per walk and quarter hour.

## How it works

1. **Who walks when** (`tools/campus_crowds/day.py`). `params/campus_day.yaml` holds the timetable, the number of students,
   staff and dorm beds, the habits (coming early, coming late, lunch, going home) and PNW's calendar. Each number is marked
   `known`, with its source, or `guess`, with a low and a high value. A simulated day draws every guess once, so many days
   show how much the answer hangs on what we do not know.
2. **Which way** (`walks.py`, `walk.py`). Everyone goes from a real door or car park to a real door, over the walkway lines of
   the route graph, by roughly the shortest way. Some people go between the joined buildings indoors and are not seen.
3. **Walking** (SUMO, a free traffic simulator from the German Aerospace Center). People step round each other in half-metre strips.
4. **The cart** (`cart.py`) drives from the Student Union to Calumet Hall among them, with the real cart's own stopping rule
   (`cart_perception/cart_perception/core.py`): stop when somebody is less than about 0.95 m ahead, start again a second after the way is free.
5. **What-ifs.** Snow, free lunch, a career fair, a day online: factors on a normal day. A crowd of made-up students with a
   language model can suggest more (`talk.py`), but none of its numbers are used.

## Do it yourself

```bash
pip install pyyaml numpy pillow matplotlib trimesh pygltflib scipy shapely opencv-python-headless networkx \
    eclipse-sumo==1.29.0.1 libsumo==1.29.0.1 sumo-data==1.29.0.1      # all three alike, or SUMO does not start
python tools/unity_look/build_all.py --skip-checks --out /tmp/campus --work /tmp/campus_work    # once, about 7 minutes
python tests/campus_crowds_check.py                                                             # seconds, no campus needed
python tools/campus_crowds day   --campus /tmp/campus --out /tmp/crowd --date 2027-01-20 --what-if "snow warning"
python tools/campus_crowds week  --campus /tmp/campus --out /tmp/week --date 2027-01-20 --days 3    # a whole week, one table
python tools/campus_crowds check --campus /tmp/campus --out /tmp/check --seeds 401-460           # the pass lines, about 7 minutes
```

`day` writes `counts.csv`: `edge_id, from_time, people_low, people_middle, people_high`. The ids are those of
`cart_navigation/graphs/pnw_hammond.geojson` at the same commit. Both directions of a walk carry the same number, because
people are counted per walk. Look walks up by position if the graph has changed since.

## What holds and what does not

60 random weekdays, simulation only ([the full record](ideas/2026-12-26-sumo-class-change.md)):

| Question | Answer |
| --- | --- |
| Does the cart get stuck in a class change? | Not in 60 trips (run again on 30 Dec 2026); the longest stand was 4 s. The middle trip is 2.0 % slower than on an empty campus. With 2 and 3 times the people: no trip of 20 stuck, 2.4 % and 2.2 % slower |
| Do people walk at a real speed? | Yes, 1.32 m/s (measured elsewhere: 1.2 to 1.5) |
| Does a day have the shape of a real campus day? | **No, not shown.** Our people bunch at class changes about four times as much as five other US campuses did in 1993. The busiest hour is right (10:00 to 12:00 on 58 of 60 days) |
| Can made-up students tell us what snow or free food changes? Partly. MiroFish's engine was too slow here and its students copied each other, so it is dropped. Asked one by one, 12 of 15 runs went the right way, but the sizes are not to be trusted ([record](ideas/2026-12-26-mirofish-crowd.md)) |

So trust *which* walks are busy and *around when*; do not trust *how many* people until somebody has counted. SUMO's people brush past
the cart, so nothing here is about contact or safety.

## Which tool does what

| Tool | What it does | Here |
| --- | --- | --- |
| SUMO | moves people on a map; no reasons, no opinions | used |
| MiroFish (AGPL-3.0) | made-up people read news, talk and change their minds; **no map, no positions, no walking** (read in its code, 26 Dec 2026). Needs a paid language model and a Zep account. Its code stays out of this repo | tried its engine, OASIS (Apache-2.0), with a free model on our own computer: [dropped](ideas/2026-12-26-mirofish-crowd.md) |
| AgentSociety 2 (Apache-2.0) | made-up people with a language model who also move over a map, on foot or by car | read, not run: [why](ideas/2026-12-26-agentsociety.md) |
| Unity's own people (`CampusRhythm.cs`) | what the cart sees in Unity; how many and when is chosen by hand | unchanged; feeding them from this timetable is the next step |

## The optional language model

Only for `talk.py`; the crowd itself needs none. Free, no account, nothing leaves the computer: build
[llama.cpp](https://github.com/ggml-org/llama.cpp) (we used tag b13716), get a Qwen3 model file (Apache-2.0; `docker model pull ai/qwen3` or
Hugging Face), then

```bash
llama-server -m qwen3-4b.gguf --jinja -c 4096 -np 2 --port 8088        # leave it running
python tools/campus_crowds/talk.py --out /tmp/talk --no-talk           # plain Python, about 30 minutes on 4 processor cores
```

Without `--no-talk` it also needs Python 3.11 and `pip install camel-oasis==0.2.5 "mcp<1.13" "pydantic<2.12"`, with `-np 2 -c 12288` for the
server, and hours on a computer without a graphics card.

## Make it truer, best first

1. **The real timetable.** PNW's public class search (bannerprod.pnw.edu, "Class Schedules" on the registrar's page) has every
   class' time and building. It replaces the biggest guess. The cloud computer cannot open that site.
2. **One count.** Two people, one Tuesday, 10:45 to 11:15, one at the walk north of Gyte and one on the walk to Calumet Hall: a
   tally per 5 minutes. No names, no pictures. That is enough to check the shape and the size of a class change.
3. **Unity.** Let `Pedestrians` take its numbers and doors from here instead of `CampusRhythm`'s chosen ones.
