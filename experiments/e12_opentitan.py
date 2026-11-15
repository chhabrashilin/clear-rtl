"""E12: CLEAR-RTL triage on production IP. The readings are the configuration parameters of OpenTitan's
prim_fifo_sync (Pass, OutputZeroIfEmpty), elaborated from the upstream RTL (experiments/ot_import.py).

For each depth and observation model: all-pairs triage (PDR merge proofs cross-checked by four-state random
simulation, BMC witnesses replayed in Icarus and minimized), classes, identification of every class, and one
rendered question per axis. A four-state check measures what the two-valued, zero-initialized formal model does
to the OutputZeroIfEmpty ambiguity: storage is not reset, so in simulation the empty FIFO shows X at once, while
the formal model needs a full lap to expose a stale value. Writes results/e12.json and results/questions_opentitan.md."""
import json
import statistics as st
import time
from concurrent.futures import ProcessPoolExecutor

from clear.families import Cand, interpretations, otfifo
from clear.query import identify, render
from clear.sim import random_divergence, replay
from experiments.pilot import JOBS, RES, WORK, _classes, _pair_job


def triage(depth: int, obs: str) -> dict:
    fam = otfifo(depth)
    cands = interpretations(fam, obs)
    idx = [(i, j) for i in range(len(cands)) for j in range(i + 1, len(cands))]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(JOBS) as ex:
        res = list(ex.map(_pair_job, [(cands[i], cands[j], f"ot{depth}_{obs}_{i}_{j}") for i, j in idx]))
    pairs = dict(zip(idx, res))
    classes = _classes(len(cands), pairs)
    reps = [cands[c[0]] for c in classes]
    pool = [r["trace_min"] for r in res if r["verdict"] == "distinguished"]
    runs = []
    for ci, c in enumerate(classes):
        r = identify(reps, cands[c[-1]], pool, WORK / "e12id") if len(classes) > 1 else {
            "status": "identified", "class": 0, "questions": []}
        runs.append({"intent": cands[c[-1]].describe(), "status": r["status"], "class": r.get("class"),
                     "true_class": ci, "questions": len(r["questions"])})
    out = {"depth": depth, "obs": obs, "cands": [c.describe() for c in cands], "classes": classes,
           "pairs": [{"a": cands[i].describe(), "b": cands[j].describe(), "verdict": pairs[(i, j)]["verdict"],
                      "len_min": pairs[(i, j)].get("len_min"), "xchk": pairs[(i, j)].get("xchk_divergences"),
                      "pdr_s": pairs[(i, j)]["pdr"]["secs"]} for i, j in idx],
           "questions_max": max(r["questions"] for r in runs), "questions_mean": st.mean(r["questions"] for r in runs),
           "identified": sum(r["status"] == "identified" and r["class"] == r["true_class"] for r in runs),
           "runs": runs, "wall_s": time.perf_counter() - t0}
    out["_pairs"], out["_cands"] = pairs, cands
    return out


def main() -> None:
    rows, md = [], ["# Questions generated from OpenTitan prim_fifo_sync parameters", "",
                    "Readings are the IP's own parameters; A is Pass=0, OutputZeroIfEmpty=0, B sets one parameter. "
                    "OpenTitan's defaults are Pass=1, OutputZeroIfEmpty=1.", ""]
    for depth in (4, 8):
        for obs in ("raw", "valid", "valid_nodepth"):
            t = triage(depth, obs)
            pairs, cands = t.pop("_pairs"), t.pop("_cands")
            rows.append(t)
            print(f"[e12] depth {depth} {obs}: {len(t['cands'])} readings -> {len(t['classes'])} classes; "
                  f"{[(p['a'], p['b'], p['verdict'], p['len_min']) for p in t['pairs']]}; q max {t['questions_max']}",
                  flush=True)
            if obs == "raw":
                for k in cands[0].family.axes:
                    j = next(n for n, c in enumerate(cands) if c.p == {**{a: 0 for a in c.p}, k: 1})
                    p = pairs[(0, j)]
                    if p["verdict"] == "distinguished":
                        o = replay([cands[0], cands[j]], [p["trace_min"]], WORK / "e12render")[0]
                        md += [f"## depth {depth}: {k}", "", render(cands[0].family, p["trace_min"],
                               [("A: " + cands[0].describe(), o[0]), ("B: " + k, o[1])]), ""]
    # Four-state check of the OutputZeroIfEmpty ambiguity on raw outputs.
    xs = []
    for depth in (4, 8):
        fam = otfifo(depth)
        a, b = Cand(fam, (("PASS", 0), ("OUTPUT_ZERO_IF_EMPTY", 0))), Cand(fam, (("PASS", 0), ("OUTPUT_ZERO_IF_EMPTY", 1)))
        firsts = random_divergence(a, b, 300, 100, 5, WORK / "e12x" / str(depth))
        hit = [f for f in firsts if f]
        formal = next(p["len_min"] for r in rows if r["depth"] == depth and r["obs"] == "raw" for p in r["pairs"]
                      if p["a"] == "conventional" and p["b"] == "OUTPUT_ZERO_IF_EMPTY")
        xs.append({"depth": depth, "four_state_detect": len(hit) / len(firsts),
                   "four_state_first_median": st.median(hit) if hit else None, "formal_two_valued_len": formal})
        print(f"[e12] X check depth {depth}: {xs[-1]}", flush=True)
    (RES / "e12.json").write_text(json.dumps({"rows": rows, "x_check": xs}, indent=1))
    (RES / "questions_opentitan.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
