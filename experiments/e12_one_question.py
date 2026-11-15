"""E12 check: show the single question that identifies all four OpenTitan prim_fifo_sync configurations (raw outputs,
depth 4). Rebuilds the witness pool and asks identify() for each intent; prints and appends the question used."""
from pathlib import Path

from clear.families import interpretations, otfifo
from clear.formal import compare
from clear.query import identify, render
from clear.sim import minimize, replay

WORK = Path.home() / "clear-work" / "e12q"
fam = otfifo(4)
cands = interpretations(fam)
pool = []
for i in range(4):
    for j in range(i + 1, 4):
        r = compare(cands[i], cands[j], WORK / f"{i}{j}")
        if r["verdict"] == "distinguished":
            pool.append(minimize(cands[i], cands[j], r["trace"], WORK / f"m{i}{j}"))
seen = set()
for c in cands:
    r = identify(cands, c, pool, WORK / "id")
    print(c.describe(), r["status"], r.get("class"), [q.get("options") for q in r["questions"]])
    for q in r["questions"]:
        if q["trace"] not in seen:
            seen.add(q["trace"])
            tr = pool[q["trace"]]
            outs = replay(cands, [tr], WORK / "r")[0]
            md = render(fam, tr, [(c2.describe(), outs[k]) for k, c2 in enumerate(cands)])
            print(md)
            p = Path(__file__).resolve().parent.parent / "results" / "questions_opentitan.md"
            p.write_text(p.read_text() + "\n## depth 4: the identifying question (all four configurations)\n\n" + md + "\n")
