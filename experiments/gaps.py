"""Experiments that close gaps found in the pilot (E4 to E10).

E4   environment contracts: which ambiguities survive when the block's users obey a protocol
E5   relational invariants found by Houdini make equivalence proofs scale (the E2b bottleneck)
E6   witness lifting across sizes: deep counterexamples without deep BMC (with E7 folded questions)
E8   a third design (round-robin arbiter) with priority and latency ambiguities
E9   identification when the engineer sometimes answers wrongly
E10  factored triage: per-axis relevance checks instead of all pairs

Usage (eda env, repo root):  python -m experiments.gaps e4|e5|e6|e8|e9|e10|all
"""
from __future__ import annotations

import json
import math
import random
import statistics as st
import sys
import time
from concurrent.futures import ProcessPoolExecutor

from clear.families import Cand, arbiter, fifo, interpretations, watchdog
from clear.formal import compare
from clear.lift import lift
from clear.noisy import bayes, hard
from clear.product import (audit_witness, check, fifo_contracts, fifo_templates, houdini,
                           random_divergence_env)
from clear.query import compact_rows, identify, lower_bound, render, render_compact
from clear.sim import random_divergence, replay, unpack_out
from experiments.pilot import JOBS, RES, WORK, _classes, _pair_job, _save


def axis(fam, name, value=1):
    return Cand(fam, tuple((k, int(k == name) * value) for k in fam.axes))


# ---------------------------------------------------------------------------
# E4 environment contracts

def _env_job(args):
    a, b, env, tag = args
    work = WORK / "e4" / tag
    r = check(a, b, work, env=env, max_steps=40)
    if r["verdict"] == "distinguished":
        au = audit_witness(a, b, r["trace"], env, work / "audit")
        if au["div_cycle"] is None or not au["legal"]:
            raise RuntimeError(f"witness fails audit {a.module} vs {b.module} under {env.name}: {au}")
        r["audit"] = au
        r["len"] = len(r["trace"])
    elif r["verdict"] == "equivalent":
        firsts = random_divergence_env(a, b, env, 300, 300, 99, work / "xchk")
        r["xchk_divergences"] = sum(1 for f in firsts if f)
        if r["xchk_divergences"]:
            raise RuntimeError(f"unsound contract proof {a.module} vs {b.module} under {env.name}")
    return r


def _legal_matrix(cands, pool, env, work):
    """legal[t][c]: trace t respects the contract when the design is reading c."""
    fam = cands[0].family
    outs = replay(cands, pool, work)
    leg = []
    for t, tr in enumerate(pool):
        row = []
        for c in range(len(cands)):
            o = [unpack_out(fam, v) for v in outs[t][c]]
            row.append(all(env.holds(tr[i], o[i], o[i]) for i in range(len(tr))))
        leg.append(row)
    return leg


def _identify_env(reps, intent, pool, legal, work):
    """E3's loop, restricted to questions whose scenario is legal under every reading still shown."""
    outs = replay(reps + [intent], pool, work)
    live, asked = list(range(len(reps))), []
    while len(live) > 1:
        best = None
        for t, tr in enumerate(pool):
            if not all(legal[t][c] for c in live):
                continue
            g = {}
            for c in live:
                g.setdefault(tuple(outs[t][c]), []).append(c)
            if len(g) < 2:
                continue
            key = (sum(len(v) ** 2 for v in g.values()) / len(live), len(tr))
            if best is None or key < best[0]:
                best = (key, t, g)
        if best is None:
            return {"status": "stuck", "questions": len(asked)}
        _, t, g = best
        ans = tuple(outs[t][len(reps)])
        asked.append(len(g))
        if ans not in g:
            return {"status": "abstain", "questions": len(asked)}
        live = g[ans]
    return {"status": "identified", "class": live[0], "questions": len(asked)}


def e4() -> dict:
    fam = fifo(4)
    out = {}
    e1 = json.loads((RES / "e1.json").read_text())
    for obs in fam.obs_models():
        cands = interpretations(fam, obs, [{"IMPL": 1}])
        out[f"none/{obs}"] = {"classes": len(e1[f"fifo4/{obs}"]["classes"]),
                              "class_members": [[cands[i].describe() for i in c] for c in e1[f"fifo4/{obs}"]["classes"]]}
        for name, env in fifo_contracts().items():
            idx = [(i, j) for i in range(len(cands)) for j in range(i + 1, len(cands))]
            t0 = time.perf_counter()
            with ProcessPoolExecutor(JOBS) as ex:
                res = list(ex.map(_env_job, [(cands[i], cands[j], env, f"{name}_{obs}_{i}_{j}") for i, j in idx]))
            pairs = dict(zip(idx, res))
            classes = _classes(len(cands), pairs)
            reps = [cands[c[0]] for c in classes]
            pool = [r["trace"] for r in res if r["verdict"] == "distinguished"]
            nq, status = [], []
            if len(classes) > 1:
                legal = _legal_matrix(reps + [cands[c[-1]] for c in classes], pool, env, WORK / "e4legal")
                for ci, c in enumerate(classes):
                    r = _identify_env(reps, cands[c[-1]], pool, [row[:len(reps)] for row in legal],
                                      WORK / "e4id")
                    nq.append(r["questions"])
                    status.append(r["status"] == "identified" and r["class"] == ci)
            # The out-of-hypothesis reading (full raised one entry early) must stay visible under the contract.
            ooh = _env_job((cands[0], Cand(fam, (("CAP_MINUS_ONE", 1),), obs), env, f"{name}_{obs}_ooh"))
            v = [r["verdict"] for r in res]
            out[f"{name}/{obs}"] = {
                "classes": len(classes),
                "class_members": [[cands[i].describe() for i in c] for c in classes],
                "distinguished": v.count("distinguished"), "equivalent": v.count("equivalent"),
                "other": len(v) - v.count("distinguished") - v.count("equivalent"),
                "questions_max": max(nq) if nq else 0, "questions_mean": st.mean(nq) if nq else 0,
                "identified_all": all(status) if status else True,
                "witness_len_max": max((r["len"] for r in res if r["verdict"] == "distinguished"), default=0),
                "ooh_cap_minus_one": ooh["verdict"],
                "wall_s": time.perf_counter() - t0,
            }
            print(f"[e4] {name}/{obs}: {out[f'{name}/{obs}']}", flush=True)
            _save("e4", out)
    return out


# ---------------------------------------------------------------------------
# E5 relational invariants

def e5() -> dict:
    f4 = fifo(4)
    b4, i4 = interpretations(f4)[0], Cand(f4, (("IMPL", 1),))
    tmpl4 = fifo_templates(f4)
    h = houdini(b4, i4, tmpl4, WORK / "e5" / "h4")
    neg = houdini(b4, axis(f4, "FULL_RW"), tmpl4, WORK / "e5" / "neg4")
    kept = [n for n in h["kept"] if not n.startswith("out ")]
    out = {"templates": len(tmpl4), "discovery": h, "negative_control_full_rw": {
        "proves_equivalence": neg["proves_equivalence"], "kept": neg["kept"], "secs": neg["secs"]},
        "invariant": kept, "rows": []}
    print(f"[e5] discovery {h['secs']:.1f}s kept={h['kept']}; control proves={neg['proves_equivalence']}", flush=True)
    for D in (4, 8, 16, 32, 64, 128, 256, 512, 1024):
        fam = fifo(D)
        a, b = interpretations(fam)[0], Cand(fam, (("IMPL", 1),))
        tm = fifo_templates(fam)
        ex = dict(tm)
        inv = " && ".join(f"({ex[n]})" for n in kept)
        t0 = time.perf_counter()
        r = check(a, b, WORK / "e5" / f"pdr{D}", inv=inv, pdr_timeout=900)
        row = {"depth": D, "pdr": r["verdict"], "pdr_total_s": time.perf_counter() - t0,
               "export_s": r["export_s"], "pdr_s": r["pdr"]["secs"]}
        hh = houdini(a, b, tm, WORK / "e5" / f"sat{D}", start=[n in kept or n.startswith("out ") for n, _ in tm],
                     timeout=3600)
        row["sat"] = {"proves": hh["proves_equivalence"], "iterations": hh["iterations"], "secs": hh["secs"],
                      "dropped": hh["dropped"]}
        if D in (4, 64, 1024):
            c = check(a, axis(fam, "FULL_RW"), WORK / "e5" / f"ctl{D}", inv=inv, pdr_timeout=900)
            row["control_full_rw"] = c["verdict"]
        if D <= 256:
            firsts = random_divergence(a, b, 300, 2000, 7, WORK / "e5xchk")
            row["xchk_divergences"] = sum(1 for f in firsts if f)
            if row["xchk_divergences"]:
                raise RuntimeError(f"unsound invariant proof at depth {D}")
        out["rows"].append(row)
        print(f"[e5] {row}", flush=True)
        _save("e5", out)
    return out


# ---------------------------------------------------------------------------
# E6 witness lifting (+ E7 folded questions)

def e6() -> dict:
    targets = [16, 32, 64, 128, 256, 512, 1024]
    jobs = [("fifo", "FULL_RW", fifo), ("fifo", "EMPTY_BYPASS", fifo),
            ("watchdog", "OFF_BY_ONE", watchdog), ("watchdog", "PULSE", watchdog)]
    out = {"rows": []}
    md = ["# Folded clarification questions for lifted witnesses", ""]
    for famname, ax, make in jobs:
        pair = lambda fam, ax=ax: (interpretations(fam)[0], axis(fam, ax))
        t0 = time.perf_counter()
        L = lift(make, pair, (4, 8), targets, WORK / "e6" / f"{famname}_{ax}")
        L["family"], L["axis"], L["wall_s"] = famname, ax, time.perf_counter() - t0
        # E7: how long is the question an engineer reads, before and after folding?
        for tg in L["targets"]:
            tr = tg.pop("trace", None)
            if not tr:
                continue
            fam = make(tg["size"])
            a, b = pair(fam)
            outs = replay([a, b], [tr], WORK / "e7")[0]
            opts = [("A: " + a.describe(), outs[0]), ("B: " + b.describe(), outs[1])]
            tg["rows_full"] = len(tr)
            tg["rows_folded"] = len(compact_rows(fam, tr, opts))
            if tg["size"] in (64, 1024):
                md += [f"## {fam.name}: {ax}", "", render_compact(fam, tr, opts), ""]
        out["rows"].append(L)
        print(f"[e6] {famname} {ax}: {L['status']} template={L.get('template')} "
              f"{[(t['size'], t['verified'], t.get('length'), t.get('rows_folded'), round(t['replay_s'], 2)) for t in L['targets']]}",
              flush=True)
        _save("e6", out)
    (RES / "questions_folded.md").write_text("\n".join(md))
    return out


# ---------------------------------------------------------------------------
# E8 arbiter

def e8() -> dict:
    fam = arbiter(4)
    cands = interpretations(fam)
    idx = [(i, j) for i in range(len(cands)) for j in range(i + 1, len(cands))]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(JOBS) as ex:
        res = list(ex.map(_pair_job, [(cands[i], cands[j], f"arb4_{i}_{j}") for i, j in idx]))
    pairs = dict(zip(idx, res))
    classes = _classes(len(cands), pairs)
    reps = [cands[c[0]] for c in classes]
    pool = [r["trace_min"] for r in res if r["verdict"] == "distinguished"]
    runs = []
    intents = [(cands[c[-1]], ci) for ci, c in enumerate(classes)] + [(Cand(fam, (("DESCEND", 1),)), None)]
    for intent, true_class in intents:
        r = identify(reps, intent, pool, WORK / "e8id")
        ok = (r["status"] == "identified" and r["class"] == true_class) if true_class is not None \
            else r["status"] == "abstain"
        runs.append({"intent": intent.describe(), "true_class": true_class, "status": r["status"],
                     "questions": len(r["questions"]), "options": [q["options"] for q in r["questions"]],
                     "correct": ok})
    inh = [x for x in runs if x["true_class"] is not None]
    v = [r["verdict"] for r in res]
    lens = [r["len_min"] for r in res if r["verdict"] == "distinguished"]
    out = {"spec": fam.spec, "cands": [c.describe() for c in cands], "classes": classes,
           "distinguished": v.count("distinguished"), "equivalent": v.count("equivalent"),
           "other": len(v) - v.count("distinguished") - v.count("equivalent"),
           "len_min_median": st.median(lens), "len_min_max": max(lens),
           "questions_mean": st.mean(x["questions"] for x in inh), "questions_max": max(x["questions"] for x in inh),
           "max_options": max(o for x in runs for o in x["options"]),
           "lower_bound_binary": lower_bound(len(classes), 2), "correct": sum(x["correct"] for x in inh) / len(inh),
           "ooh": [x for x in runs if x["true_class"] is None], "runs": runs, "wall_s": time.perf_counter() - t0,
           "pool": pool,
           "pairs": [{"i": i, "j": j, **{k: pairs[(i, j)][k] for k in ("verdict",) if k in pairs[(i, j)]},
                      "len_min": pairs[(i, j)].get("len_min")} for i, j in idx]}
    # One example question per axis, against the conventional reading.
    md = ["# Arbiter clarification questions", ""]
    base = cands[0]
    for k in fam.axes:
        j = cands.index(axis(fam, k))
        p = pairs[(0, j)]
        if p["verdict"] == "distinguished":
            o = replay([base, cands[j]], [p["trace_min"]], WORK / "e8render")[0]
            md += [f"## {k}", "", render(fam, p["trace_min"], [("A: conventional", o[0]), ("B: " + k, o[1])]), ""]
    (RES / "questions_arbiter.md").write_text("\n".join(md))
    print(f"[e8] {len(cands)} readings -> {len(classes)} classes; distinguished={out['distinguished']} "
          f"equivalent={out['equivalent']} q mean={out['questions_mean']:.2f} max={out['questions_max']} "
          f"opts={out['max_options']} correct={out['correct']} ooh={out['ooh']}", flush=True)
    _save("e8", out)
    return out


# ---------------------------------------------------------------------------
# E9 noisy oracle

def _answer_table(fam, cands, classes, pool, work):
    reps = [cands[c[0]] for c in classes]
    intents = [cands[c[-1]] for c in classes]
    outs = replay(reps + intents, pool, work)
    return [[tuple(outs[t][c]) for c in range(len(reps) + len(intents))] for t in range(len(pool))]


def e9() -> dict:
    spaces = []
    e1 = json.loads((RES / "e1.json").read_text())
    for key, fam, extra in (("fifo4/raw", fifo(4), [{"IMPL": 1}]), ("wdt8/raw", watchdog(8), [])):
        r = e1[key]
        cands = interpretations(fam, "raw", extra)
        pool = [p["trace_min"] for p in r["pairs"] if p["verdict"] == "distinguished"]
        spaces.append((key, fam, cands, r["classes"], pool))
    e8r = json.loads((RES / "e8.json").read_text())
    spaces.append(("arb4/raw", arbiter(4), interpretations(arbiter(4)), e8r["classes"], e8r["pool"]))
    out = {}
    for key, fam, cands, classes, pool in spaces:
        k = len(classes)
        table = _answer_table(fam, cands, classes, pool, WORK / "e9" / key.replace("/", "_"))
        lengths = [len(t) for t in pool]
        res = {}
        for eps in (0.0, 0.05, 0.1, 0.2):
            for pol in ("hard", "bayes"):
                rng = random.Random(2026)
                acc, qs, unres = 0, [], 0
                trials = 400
                for tr in range(trials):
                    c = tr % k
                    col = k + c
                    if pol == "hard":
                        r = hard(table, lengths, k, col, eps, rng)
                    else:
                        r = bayes(table, lengths, k, col, eps, max(eps, 0.05), 0.05, 4 * math.ceil(math.log2(k)) + 2, rng)
                    qs.append(r["questions"])
                    if r["status"] == "identified" and r["class"] == c:
                        acc += 1
                    if r["status"] == "unresolved":
                        unres += 1
                res[f"{pol}@{eps}"] = {"accuracy": acc / trials, "unresolved": unres / trials,
                                       "questions_mean": st.mean(qs), "questions_max": max(qs)}
        out[key] = {"classes": k, "pool": len(pool), "results": res}
        print(f"[e9] {key}: {res}", flush=True)
    _save("e9", out)
    return out


# ---------------------------------------------------------------------------
# E10 factored triage

def e10() -> dict:
    out = {}
    e1 = json.loads((RES / "e1.json").read_text())
    e8r = json.loads((RES / "e8.json").read_text()) if (RES / "e8.json").exists() else None
    spaces = [("fifo4/raw", fifo(4), "raw"), ("fifo4/valid", fifo(4), "valid"), ("wdt8/raw", watchdog(8), "raw"),
              ("arb4/raw", arbiter(4), "raw")]
    for key, fam, obs in spaces:
        names = list(fam.axes)
        rel, checks, t0 = {}, 0, time.perf_counter()
        for ax in names:
            verdicts = []
            for ctx in (0, 1):  # other axes all off, then all on
                p0 = tuple((k, (ctx if k != ax else 0)) for k in names)
                p1 = tuple((k, (ctx if k != ax else 1)) for k in names)
                r = compare(Cand(fam, p0, obs), Cand(fam, p1, obs), WORK / "e10" / f"{key.replace('/', '_')}_{ax}_{ctx}")
                verdicts.append(r["verdict"])
                checks += 1
            rel[ax] = verdicts
        relevant = [ax for ax, v in rel.items() if "distinguished" in v]
        context_dependent = [ax for ax, v in rel.items() if len(set(v)) > 1]
        k_pairwise = len(e1[key]["classes"]) if key in e1 else (len(e8r["classes"]) if e8r else None)
        n = 2 ** len(names) + (1 if key.startswith("fifo") else 0)
        out[key] = {"axes": rel, "relevant": relevant, "context_dependent": context_dependent,
                    "predicted_classes": 2 ** len(relevant), "pairwise_classes": k_pairwise,
                    "checks_factored": checks, "checks_pairwise": n * (n - 1) // 2,
                    "secs": time.perf_counter() - t0}
        print(f"[e10] {key}: {out[key]}", flush=True)
    _save("e10", out)
    return out


# ---------------------------------------------------------------------------
# E11 confirmation round against silent acceptance of out-of-hypothesis intents

def e11() -> dict:
    """After identification, ask r extra questions drawn at random from the witness pool, restricted to
    questions on which the identified class has a definite behavior (all of them). An out-of-hypothesis intent
    that was accepted silently is caught when its behavior differs from the identified class's on a
    confirmation question ("none of these"). Measures the catch probability and the cost in questions."""
    e1 = json.loads((RES / "e1.json").read_text())
    e8r = json.loads((RES / "e8.json").read_text())
    spaces = [("fifo4/raw", fifo(4), interpretations(fifo(4), "raw", [{"IMPL": 1}]), e1["fifo4/raw"]["classes"],
               [p["trace_min"] for p in e1["fifo4/raw"]["pairs"] if p["verdict"] == "distinguished"],
               Cand(fifo(4), (("CAP_MINUS_ONE", 1),))),
              ("wdt8/raw", watchdog(8), interpretations(watchdog(8)), e1["wdt8/raw"]["classes"],
               [p["trace_min"] for p in e1["wdt8/raw"]["pairs"] if p["verdict"] == "distinguished"],
               Cand(watchdog(8), (("N", 7),))),
              ("arb4/raw", arbiter(4), interpretations(arbiter(4)), e8r["classes"], e8r["pool"],
               Cand(arbiter(4), (("DESCEND", 1),)))]
    out = {}
    for key, fam, cands, classes, pool, ooh in spaces:
        reps = [cands[c[0]] for c in classes]
        r = identify(reps, ooh, pool, WORK / "e11" / key.replace("/", "_"))
        row = {"ooh": ooh.describe(), "status": r["status"], "questions": len(r["questions"])}
        if r["status"] == "identified":
            outs = replay([reps[r["class"]], ooh], pool, WORK / "e11rep")
            differ = [t for t in range(len(pool)) if outs[t][0] != outs[t][1]]
            f = len(differ) / len(pool)
            row.update({"matched_class": reps[r["class"]].describe(), "pool": len(pool),
                        "pool_exposing": len(differ), "catch_1": f, "catch_2": 1 - (1 - f) ** 2,
                        "catch_3": 1 - (1 - f) ** 3, "shortest_exposing": min(len(pool[t]) for t in differ) if differ else None})
        # Mutant-directed confirmation: mutate the identified class along a catalog axis that is not in H
        # and ask the witness between the class and its mutant. Applied to every intent, in or out of H,
        # so the cost is measured as well as the catch rate.
        conf = {"in_h_flagged": 0, "in_h_sessions": 0, "questions_added": 0}
        for intent in [cands[c[-1]] for c in classes] + [ooh]:
            rr = identify(reps, intent, pool, WORK / "e11" / "conf")
            if rr["status"] != "identified":
                continue
            ident = reps[rr["class"]]
            mut = Cand(fam, tuple(sorted({**ident.p, **dict(ooh.params)}.items())))
            c = compare(ident, mut, WORK / "e11" / "mut")
            if c["verdict"] != "distinguished":
                continue
            from clear.sim import minimize
            tr = minimize(ident, mut, c["trace"], WORK / "e11" / "mut" / "min")
            o = replay([ident, mut, intent], [tr], WORK / "e11rep2")[0]
            flagged = o[2] != o[0]
            if intent is ooh:
                row["mutant_confirmation"] = {"mutant": mut.describe(), "question_cycles": len(tr), "caught": flagged,
                                              "intent_matches_mutant": o[2] == o[1]}
            else:
                conf["in_h_sessions"] += 1
                conf["in_h_flagged"] += int(flagged)
                conf["questions_added"] += 1
        row["in_hypothesis_cost"] = conf
        out[key] = row
        print(f"[e11] {key}: {row}", flush=True)
    _save("e11", out)
    return out


if __name__ == "__main__":
    what = (sys.argv[1] if len(sys.argv) > 1 else "all").split(",")
    for name, fn in (("e4", e4), ("e8", e8), ("e10", e10), ("e6", e6), ("e9", e9), ("e5", e5), ("e11", e11)):
        if name in what or "all" in what:
            fn()
