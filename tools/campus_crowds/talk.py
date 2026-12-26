"""Made-up students read campus news, talk about it and change their plans: MiroFish's engine (OASIS) on its own.

    python tools/campus_crowds/talk.py --out DIR --url http://localhost:8088/v1 [--what-if "snow warning"] [--runs 1-3] [--no-talk]

`--no-talk` leaves OASIS out: each student reads the news alone and answers, no conversation (plain Python is enough for that).

Optional, and apart from the rest: needs Python 3.11 and `camel-oasis==0.2.5` (Apache-2.0) and a language model behind an
OpenAI-style address; docs/campus-crowds.md starts a free one on this computer. No key, no account, nothing leaves the
computer. The students are invented: no name, no real person. Simulation only.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

NEWS = {
    "normal": "Reminder: the library in the Student Union is open 8 am to 8 pm tomorrow. Have a good Tuesday.",
    "snow warning": "Winter storm warning for Hammond tomorrow: 10 to 14 inches of snow, wind chill of -15 F, travel "
                    "strongly discouraged. Campus stays open for now.",
    "free lunch at the union": "Free hot lunch for all students tomorrow at 12:00 in the Student Union, while it lasts.",
    "career fair": "Career fair tomorrow, 10 am to 2 pm, in the Nelson building: 60 employers, all majors, internships.",
    "classes online": "All classes tomorrow are held online on Brightspace. Buildings stay open, no class meets in person.",
}
STUDENTS, WITH_CLASS, ROUNDS = 24, 18, 2
MAJORS = ["nursing", "mechanical engineering", "computer science", "business", "biology", "psychology", "education", "history"]
MOODS = ["careful", "sociable", "always short of money", "hard-working", "easily bored", "worried about grades"]
ASK = ("Forget the website. It is the evening before. What will you do tomorrow, given your timetable, your situation and "
       "everything you read? Answer with exactly one line and nothing else, yes or no in each place:\n"
       "CAMPUS=yes/no; UNION_AT_NOON=yes/no; NELSON_BUILDING=yes/no")


def students(seed):
    r = random.Random(seed)
    out = []
    for i in range(STUDENTS):
        has = i < WITH_CLASS
        lives = "lives in a residence hall on campus" if i % 6 == 0 else f"drives {r.randint(10, 45)} minutes to campus"
        when = f"has class on campus tomorrow at {r.choice(['8:00', '9:30', '11:00', '12:30', '14:00'])} in the " \
               f"{r.choice(['Gyte', 'Powers', 'Classroom Office', 'Anderson', 'Porter'])} building" if has \
            else "has no class tomorrow and usually stays home on such days"
        out.append((has, f"{r.choice(MOODS)} {r.choice(MAJORS)} student at a commuter university in Hammond, Indiana; {lives}; {when}"))
    return out


def counter():
    """Counts tokens by length (4 characters each): the usual counter downloads a table from the internet first."""
    from camel.utils import BaseTokenCounter

    class ByLength(BaseTokenCounter):
        def count_tokens_from_messages(self, messages):  # noqa: DEAD - camel calls it
            return sum(len(str(m.get("content") or "")) // 4 + 8 for m in messages)

        def encode(self, text):
            return list(range(len(text) // 4 + 1))

        def decode(self, token_ids):  # noqa: ARG002 - camel's own signature
            return ""
    return ByLength()


async def once(name, run, url, out: Path):
    import oasis
    from camel.models import ModelFactory
    from camel.types import ModelPlatformType
    from oasis import ActionType, AgentGraph, LLMAction, ManualAction, SocialAgent, UserInfo
    model = ModelFactory.create(model_platform=ModelPlatformType.OPENAI_COMPATIBLE_MODEL, model_type="local", api_key="none", url=url,
                                model_config_dict={"temperature": 0.7, "max_tokens": 160, "seed": run}, timeout=900, token_counter=counter())
    # camel takes max_tokens, the longest answer, for the whole memory; the server gives each of 4 talkers 6,144
    type(model).token_limit = property(lambda self: 5500)
    graph, people = AgentGraph(), students(run)
    acts = [ActionType.CREATE_COMMENT, ActionType.LIKE_POST, ActionType.DO_NOTHING]
    for i, (_, text) in enumerate([(None, "the university's news desk")] + people):
        graph.add_agent(SocialAgent(agent_id=i, user_info=UserInfo(user_name=f"s{i}", name=f"student {i}", description=text, recsys_type="reddit",
                                    profile={"other_info": {"user_profile": text, "gender": "unsaid", "age": 20, "mbti": "unsaid",
                                                            "country": "USA"}}),
                                    agent_graph=graph, model=model, available_actions=acts))
    db = out / f"{name.replace(' ', '_')}_{run}.db"
    db.unlink(missing_ok=True)
    env = oasis.make(agent_graph=graph, platform=oasis.DefaultPlatformType.REDDIT, database_path=str(db), semaphore=4)
    await env.reset()
    t = time.time()
    everyone = [a for i, a in graph.get_agents() if i > 0]
    desk = graph.get_agent(0)
    await env.step({desk: ManualAction(ActionType.CREATE_POST, {"content": NEWS[name]})})
    for _ in range(ROUNDS):
        await env.step({a: LLMAction() for a in everyone})
    gate = asyncio.Semaphore(4)

    async def ask(a):
        async with gate:
            return (await a.perform_interview(ASK))["content"]
    said = await asyncio.gather(*(ask(a) for a in everyone))
    await env.close()
    import sqlite3
    return summary(name, run, t, said, [r[0] for r in sqlite3.connect(db).execute("select content from comment")])


def alone(name, run, url):
    """The same students, news and question, without OASIS and without any talk."""
    web = urllib.request.build_opener(urllib.request.ProxyHandler({}))      # the model is on this computer

    def ask(student):
        body = {"model": "local", "temperature": 0.7, "seed": run, "max_tokens": 60, "messages": [
            {"role": "system", "content": f"You are this student: {student[1]}."},
            {"role": "user", "content": f"The university's news desk writes: {NEWS[name]}\n\n{ASK}"}]}
        q = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with web.open(q, timeout=900) as r:
            return json.load(r)["choices"][0]["message"]["content"]
    t = time.time()
    with ThreadPoolExecutor(2) as pool:
        return summary(name, run, t, list(pool.map(ask, students(run))), [])


def summary(name, run, t, said, talk):
    clear = [s for s in said if all(re.search(k + r"\s*=\s*(yes|no)", s, re.IGNORECASE) for k in ("CAMPUS", "UNION_AT_NOON", "NELSON_BUILDING"))]

    def share(key):
        return round(sum(bool(re.search(key + r"\s*=\s*yes", s, re.IGNORECASE)) for s in clear) / max(1, len(clear)), 3)
    return {"what_if": name, "run": run, "minutes": round((time.time() - t) / 60, 1), "clear_answers": len(clear),
            "campus": share("CAMPUS"), "union_noon": share("UNION_AT_NOON"), "nelson": share("NELSON_BUILDING"),
            "own_timetable": WITH_CLASS / STUDENTS, "comments": len(talk), "sample": talk[:4], "answers": said}


def judge(rows):
    normal = {r["run"]: r for r in rows if r["what_if"] == "normal"}
    right = []
    for r in rows:
        n = normal.get(r["run"])
        if n is None:
            continue
        ok = {"normal": abs(r["campus"] - r["own_timetable"]) <= 0.15, "snow warning": r["campus"] < n["campus"],
              "classes online": r["campus"] < n["campus"], "free lunch at the union": r["union_noon"] > n["union_noon"],
              "career fair": r["nelson"] > n["nelson"]}[r["what_if"]]
        right.append((r["what_if"], r["run"], ok))
    spread = {w: round(max(x) - min(x), 3) for w in NEWS if (x := [r["campus"] for r in rows if r["what_if"] == w])}
    return {"right": sum(ok for *_, ok in right), "of": len(right), "wrong": [x[:2] for x in right if not x[2]], "spread": spread,
            "pass": len(right) == 15 and sum(ok for *_, ok in right) >= 12 and max(spread.values()) <= 0.15}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--url", default="http://localhost:8088/v1")
    ap.add_argument("--what-if", choices=list(NEWS), default=None)
    ap.add_argument("--runs", default="1-3")
    ap.add_argument("--no-talk", action="store_true")
    a = ap.parse_args()
    a.out = a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    os.chdir(a.out)                     # OASIS writes its logs where it is started
    file = a.out / "talk.json"
    rows = json.loads(file.read_text())["runs"] if file.exists() else []
    lo, hi = (int(x) for x in a.runs.split("-"))
    for run in range(lo, hi + 1):
        for name in [a.what_if] if a.what_if else NEWS:
            if any(r["what_if"] == name and r["run"] == run for r in rows):
                continue
            rows.append(alone(name, run, a.url) if a.no_talk else asyncio.run(once(name, run, a.url, a.out)))
            file.write_text(json.dumps({"verdict": judge(rows), "runs": rows}, indent=1, ensure_ascii=False) + "\n")
            print({k: v for k, v in rows[-1].items() if k not in ("answers", "sample")}, flush=True)
    print(json.dumps(judge(rows)))


if __name__ == "__main__":
    main()
