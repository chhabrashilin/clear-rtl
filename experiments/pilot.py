"""CLEAR-RTL pilot experiments.

E1  distinguishability matrix over a hypothesis space, per observation model
E2  formal BMC vs random-simulation clustering as the distinguishing corner state gets deeper
E3  counterexample-guided clarification against a hidden intent (in and out of the hypothesis space)

Usage (inside the eda env, from the repo root):  python -m experiments.pilot e1|e2|e3|all
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from clear.families import Cand, fifo, interpretations, watchdog
from clear.formal import compare, compare_per_output
from clear.query import identify, lower_bound, render
from clear.sim import first_divergence, minimize, random_divergence, replay

REPO = Path(__file__).resolve().parent.parent
RES = REPO / "results"
WORK = Path.home() / "clear-work"
JOBS = max(1, (os.cpu_count() or 2) // 2)


def families():
    """The hypothesis spaces used in E1 and E3."""
    f = fifo(4)
    w = watchdog(8)
    return [
        (f, [{"IMPL": 1}], [{"CAP_MINUS_ONE": 1}]),   # extra impl variant; out-of-hypothesis intent
        (w, [], [{"N": 7}]),
    ]


def _pair_job(args):
    a, b, tag = args
    work = WORK / "e1" / tag
    r = compare(a, b, work)
    if r["verdict"] == "distinguished":
        # Cross-engine check 1: the formal counterexample must diverge in an independent simulator
        # (minimize raises if it does not).
        r["trace_min"] = minimize(a, b, r["trace"], work / "min")
        r["len_bmc"], r["len_min"] = len(r["trace"]), len(r["trace_min"])
    elif r["verdict"] == "equivalent":
        # Cross-engine check 2: a proof must survive randomized simulation. Necessary, not sufficient,
        # but it catches a misconfigured miter, which is how the -ignore_gold_x problem surfaced.
        firsts = random_divergence(a, b, 300, 300, 99, work / "xchk")
        r["xchk_divergences"] = sum(1 for f in firsts if f)
        if r["xchk_divergences"]:
            raise RuntimeError(f"unsound proof: {a.module} vs {b.module} diverge in simulation")
    return r


def _classes(n: int, pairs: dict) -> list[list[int]]:
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for (i, j), r in pairs.items():
        if r["verdict"] == "equivalent":
            parent[find(i)] = find(j)
    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    return sorted(groups.values())


def e1() -> dict:
    out = {}
    for fam, extra, _ in families():
        for obs in fam.obs_models():
            cands = interpretations(fam, obs, extra)
            idx = [(i, j) for i in range(len(cands)) for j in range(i + 1, len(cands))]
            t0 = time.perf_counter()
            with ProcessPoolExecutor(JOBS) as ex:
                res = list(ex.map(_pair_job, [(cands[i], cands[j], f"{fam.name}_{obs}_{i}_{j}") for i, j in idx]))
            pairs = dict(zip(idx, res))
            classes = _classes(len(cands), pairs)
            key = f"{fam.name}/{obs}"
            out[key] = {
                "spec": fam.spec,
                "cands": [c.describe() for c in cands],
                "params": [c.p for c in cands],
                "pairs": [{"i": i, "j": j, **pairs[(i, j)]} for i, j in idx],
                "classes": classes,
                "wall_s": time.perf_counter() - t0,
            }
            v = [r["verdict"] for r in res]
            print(f"[e1] {key}: {len(cands)} readings, {len(classes)} classes, "
                  f"{v.count('distinguished')} distinguished / {v.count('equivalent')} proved equal / "
                  f"{v.count('bounded_equal')} bounded, {out[key]['wall_s']:.0f}s", flush=True)
    _save("e1", out)
    _write_questions(out)
    return out


def _write_questions(e1res: dict) -> None:
    """Render the questions an engineer would see for single-axis disagreements."""
    md = ["# Clarification questions generated from formal counterexamples", ""]
    fams = {f.name: f for f, _, _ in families()}
    for key, r in e1res.items():
        fname, obs = key.split("/")
        fam = fams[fname]
        extra = families()[[f.name for f, _, _ in families()].index(fname)][1]
        cands = interpretations(fam, obs, extra)
        for p in r["pairs"]:
            a, b = cands[p["i"]], cands[p["j"]]
            diff = [k for k in fam.axes if a.p.get(k, 0) != b.p.get(k, 0)]
            if p["verdict"] != "distinguished" or a.describe() != "conventional" or len(diff) != 1 \
                    or any(k not in fam.axes for k in b.p if b.p[k]):
                continue
            outs = replay([a, b], [p["trace_min"]], WORK / "render")[0]
            md += [f"## {key}: {diff[0]}", "",
                   f"BMC trace {p['len_bmc']} cycles, minimized to {p['len_min']}.", "",
                   render(fam, p["trace_min"], [("A: " + a.describe(), outs[0]), ("B: " + b.describe(), outs[1])]),
                   ""]
    (RES / "questions.md").write_text("\n".join(md))


def _div_cycle(a, b, r):
    """First cycle (1-based) where the BMC counterexample diverges when replayed in simulation."""
    if r["verdict"] != "distinguished":
        return None
    outs = replay([a, b], [r["trace"]], WORK / "e2rep")[0]
    d = first_divergence(outs[0], outs[1])
    if d is None:
        raise RuntimeError(f"BMC trace does not replay: {a.module} vs {b.module}")
    return d + 1


def e2() -> dict:
    rows = []
    trials = 1000

    def sim_rates(a, b, lengths, p_one=None):
        rates = {}
        for L in lengths:
            firsts = random_divergence(a, b, trials, L, 12345, WORK / "e2sim", p_one)
            hit = [f for f in firsts if f]
            rates[str(L)] = {"detect": len(hit) / trials, "median_cycle": sorted(hit)[len(hit) // 2] if hit else None}
        return rates

    for depth in (4, 8, 16, 32, 64):
        fam = fifo(depth)
        base = interpretations(fam)[0]
        for axis in ("FULL_RW", "EMPTY_BYPASS"):
            other = Cand(fam, tuple((k, int(k == axis)) for k in fam.axes))
            r = compare(base, other, WORK / "e2" / f"fifo{depth}_{axis}", max_steps=depth + 10, pdr_timeout=300)
            row = {"family": "fifo", "size": depth, "axis": axis, "verdict": r["verdict"],
                   "div_cycle": _div_cycle(base, other, r), "export_s": r["export_s"], "pdr_s": r["pdr"]["secs"],
                   "bmc_s": r.get("bmc", {}).get("secs"), "sim": sim_rates(base, other, (100, 1000))}
            rows.append(row)
            print(f"[e2] {row}", flush=True)
    for n in (4, 8, 16, 32, 64):
        fam = watchdog(n)
        base = interpretations(fam)[0]
        other = Cand(fam, (("OFF_BY_ONE", 1), ("PULSE", 0)))
        r = compare(base, other, WORK / "e2" / f"wdt{n}", max_steps=n + 10, pdr_timeout=300)
        for p in (0.5, 0.1):
            row = {"family": "watchdog", "size": n, "axis": "OFF_BY_ONE", "p_kick": p, "verdict": r["verdict"],
                   "div_cycle": _div_cycle(base, other, r), "export_s": r["export_s"], "pdr_s": r["pdr"]["secs"],
                   "bmc_s": r.get("bmc", {}).get("secs"), "sim": sim_rates(base, other, (100, 1000), {"kick": p})}
            rows.append(row)
            print(f"[e2] {row}", flush=True)
    _save("e2", {"trials": trials, "rows": rows})
    return rows


def e2b() -> dict:
    """Formal cost at scale with one miter per output. Witness pairs (FULL_RW, EMPTY_BYPASS) stop at the
    first separating output; the whole-design numbers for them are in E2. The equivalence proof between
    the two FIFO implementations (IMPL) needs every output, so it is run both ways."""
    rows = []
    for depth in (4, 8, 16, 32, 64):
        fam = fifo(depth)
        base = interpretations(fam)[0]
        pairs = [(axis, Cand(fam, tuple((k, int(k == axis)) for k in fam.axes))) for axis in ("FULL_RW", "EMPTY_BYPASS")]
        pairs.append(("IMPL", Cand(fam, (("IMPL", 1),))))
        for axis, other in pairs:
            row = {"family": "fifo", "size": depth, "axis": axis}
            if axis == "IMPL":
                t0 = time.perf_counter()
                w = compare(base, other, WORK / "e2b" / f"w{depth}_{axis}", max_steps=depth + 10,
                            pdr_timeout=180, bmc_timeout=180)
                row["whole"] = {"verdict": w["verdict"], "secs": time.perf_counter() - t0}
            t0 = time.perf_counter()
            p = compare_per_output(base, other, WORK / "e2b" / f"p{depth}_{axis}", max_steps=depth + 10,
                                   pdr_timeout=180, bmc_timeout=180, stop_at_first=(axis != "IMPL"))
            row["per_output"] = {"verdict": p["verdict"], "secs": time.perf_counter() - t0,
                                 "div_cycle": _div_cycle(base, other, p), "outputs": p["per_output"]}
            if p["verdict"] == "equivalent":
                firsts = random_divergence(base, other, 300, 2000, 7, WORK / "e2b_xchk")
                row["xchk_divergences"] = sum(1 for f in firsts if f)
                if row["xchk_divergences"]:
                    raise RuntimeError(f"unsound proof: {row}")
            rows.append(row)
            print(f"[e2b] {row}", flush=True)
            _save("e2b", {"rows": rows})
    return rows


def e3(e1res: dict | None = None) -> dict:
    e1res = e1res or json.loads((RES / "e1.json").read_text())
    out = {}
    for fam, extra, ooh in families():
        for obs in fam.obs_models():
            key = f"{fam.name}/{obs}"
            r = e1res[key]
            cands = interpretations(fam, obs, extra)
            classes = r["classes"]
            reps = [cands[c[0]] for c in classes]
            pool = [p["trace_min"] for p in r["pairs"] if p["verdict"] == "distinguished"]
            # Hidden intent: a different member of the class when one exists (so the agent never sees
            # the exact module it must match), plus intents outside the hypothesis space.
            intents = [(cands[c[-1]], ci) for ci, c in enumerate(classes)]
            intents += [(Cand(fam, tuple(sorted(o.items())), obs), None) for o in ooh]
            runs = []
            for intent, true_class in intents:
                res = identify(reps, intent, pool, WORK / "e3" / key.replace("/", "_"))
                run = {"intent": intent.describe(), "true_class": true_class, **res}
                if res["status"] == "identified":
                    chk = compare(reps[res["class"]], intent, WORK / "e3chk")
                    run["final_check"] = chk["verdict"]
                    run["correct"] = res["class"] == true_class and chk["verdict"] == "equivalent"
                else:
                    run["correct"] = true_class is None and res["status"] == "abstain"
                runs.append(run)
            k = len(classes)
            inh = [x for x in runs if x["true_class"] is not None]
            nq = [len(x["questions"]) for x in inh]
            maxopt = max((q["options"] for x in runs for q in x["questions"]), default=2)
            out[key] = {
                "classes": k,
                "pool": len(pool),
                "autonomous_ceiling_uniform": 1 / k,
                "lower_bound_binary": lower_bound(k, 2),
                "lower_bound_observed_options": lower_bound(k, maxopt),
                "questions_mean": sum(nq) / len(nq),
                "questions_max": max(nq),
                "in_hypothesis_correct": sum(x["correct"] for x in inh) / len(inh),
                "out_of_hypothesis": [{"intent": x["intent"], "status": x["status"],
                                       "questions": len(x["questions"])} for x in runs if x["true_class"] is None],
                "runs": runs,
            }
            print(f"[e3] {key}: k={k} ceiling={1 / k:.3f} questions mean={out[key]['questions_mean']:.2f} "
                  f"max={out[key]['questions_max']} (log2 k={math.log2(k):.2f}) "
                  f"correct={out[key]['in_hypothesis_correct']:.2f} ooh={out[key]['out_of_hypothesis']}", flush=True)
    _save("e3", out)
    return out


def _save(name: str, obj) -> None:
    RES.mkdir(exist_ok=True)
    (RES / f"{name}.json").write_text(json.dumps(obj, indent=1, default=str))


def _versions() -> dict:
    v = {}
    for cmd in (["yosys", "-V"], ["iverilog", "-V"]):
        r = subprocess.run(cmd, capture_output=True, text=True)
        v[cmd[0]] = (r.stdout or r.stderr).splitlines()[0]
    v["python"] = sys.version.split()[0]
    v["jobs"] = JOBS
    return v


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    _save("env", _versions())
    if what == "questions":
        _write_questions(json.loads((RES / "e1.json").read_text()))
        sys.exit(0)
    r1 = e1() if what in ("e1", "all") else None
    if what in ("e2", "all"):
        e2()
    if what in ("e2b", "all"):
        e2b()
    if what in ("e3", "all"):
        e3(r1)
