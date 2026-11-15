"""E13 (Study B pilot): triage LLM-generated readings, identify hidden intents, and score baselines.

Run in the WSL `eda` env after experiments/e13_generate.py (plain samples, --enum, --param). For every specification:
  1. validate every reading (non-empty, Yosys elaborates it with the given parameters, ports match the header,
     Icarus compiles it); invalid plain samples count as wrong answers for every baseline;
  2. simulate every reading and every hidden intent on a fixed bank of random traces from reset. Different outputs
     separate two readings for certain (the diverging trace is a replayed witness). Readings with identical outputs
     are merged only if PDR proves them equivalent and 300 four-state random runs agree; an unknown or bounded
     verdict never merges;
  3. witnesses between classes are bank traces truncated at the first divergence, or BMC witnesses when the bank
     did not separate two classes;
  4. CLEAR-RTL identifies each hidden intent in five configurations of its hypothesis space (plain samples; plus
     enumerated readings with or without the convention catalog; plus a parameterized reading family with or without
     the catalog). The simulated engineer answers by running the intent on the question's scenario. Each commit is
     also scored with a confirmation round of m = 1, 2, 3 yes/no reviews of the design on random 40-cycle scenarios;
  5. baselines (single sample, majority vote, cross-family consensus) use the plain samples only.
Writes results/e13.json and results/questions_e13.md."""
from __future__ import annotations

import itertools
import json
import random
import re
import statistics as st
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from clear.families import Cand, Family
from clear.formal import compare
from clear.query import identify, render
from clear.sim import first_divergence, minimize, random_divergence, replay
from experiments.e13_specs import BY_NAME, CATALOG_AXES, MODELS, NON_CATALOG_AXES, SPECS, Spec

REPO = Path(__file__).resolve().parent.parent
RES = REPO / "results"
GEN = RES / "e13" / "gen"
WORK = Path.home() / "clear-work" / "e13"
REF_FILES = {"fifo_core": "fifo_core.v", "watchdog_core": "watchdog_core.v", "arbiter_core": "arbiter_core.v"}
VIEWS = {"samples": {"sample"},
         "samples+enum": {"sample", "enum_nocat"}, "samples+enum+catalog": {"sample", "enum_cat"},
         "samples+param": {"sample", "param_nocat"}, "samples+param+catalog": {"sample", "param_cat"}}
BANK, BANK_LEN, MAX_OPEN = 60, 40, 6


# ---------------------------------------------------------------------------
# Readings

def load_items(spec: Spec) -> list[dict]:
    items = []
    for fam, model in MODELS:
        for p in sorted((GEN / spec.name).glob(f"{fam}_{model}_*.json")):
            j = json.loads(p.read_text(encoding="utf-8"))
            items.append({"id": p.stem, "src": p.stem, "tag": "sample", "family": fam, "model": model,
                          "model_id": j.get("model_id"), "code": j.get("code", ""), "params": {}})
    for p in sorted((GEN / spec.name).glob("enum_*.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        tag = "enum_cat" if p.stem.startswith("enum_cat") else "enum_nocat"
        for r, code in enumerate(j.get("readings", [])):
            items.append({"id": f"{p.stem}_r{r + 1}", "src": f"{p.stem}_r{r + 1}", "tag": tag, "family": j["family"],
                          "model": j["model"], "model_id": j.get("model_id"), "code": code, "params": {}})
    for p in sorted((GEN / spec.name).glob("param_*.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        if j["family"] != "claude":
            # Parameterized families come from Claude Sonnet for every spec: the free-tier Gemini quota ran out
            # before Gemini's families were complete, and mixing families unevenly across specs would confound views.
            continue
        tag = "param_cat" if p.stem.startswith("param_cat") else "param_nocat"
        code = j.get("code", "")
        opens = sorted({int(x) for x in re.findall(r"\bparameter\b[^;,)]*?\bOPEN_(\d+)\b", code)})[:MAX_OPEN]
        if not opens:  # the family could not be parsed: keep one invalid item so the failure is counted
            items.append({"id": f"{p.stem}_none", "src": p.stem, "tag": tag, "family": j["family"], "model": j["model"],
                          "model_id": j.get("model_id"), "code": "", "params": {}, "n_open": 0})
            continue
        for bits in itertools.product((0, 1), repeat=len(opens)):
            items.append({"id": f"{p.stem}_c{''.join(map(str, bits))}", "src": p.stem, "tag": tag,
                          "family": j["family"], "model": j["model"], "model_id": j.get("model_id"), "code": code,
                          "params": {f"OPEN_{o}": b for o, b in zip(opens, bits)}, "n_open": len(opens)})
    return items


def rename(code: str, prefix: str) -> str:
    names = re.findall(r"^\s*module\s+([A-Za-z_]\w*)", code, flags=re.M)
    code = re.sub(r"^\s*`(timescale|default_nettype)\b.*$", "", code, flags=re.M)
    for n in sorted(set(names), key=len, reverse=True):
        code = re.sub(rf"\b{re.escape(n)}\b", prefix + n, code)
    return code + "\n`default_nettype wire\n"


def validate(spec: Spec, s: dict, work: Path) -> str | None:
    """None if the reading is usable, else the reason it is not."""
    if not s["code"].strip():
        return "no code"
    work.mkdir(parents=True, exist_ok=True)
    top = s["prefix"] + spec.name
    (work / "s.v").write_text(s["renamed"])
    prm = {**spec.params, **s["params"]}
    ch = " ".join(f"-chparam {k} {v}" for k, v in prm.items())
    ys = f"read_verilog -sv s.v; hierarchy -top {top} {ch}; proc; flatten; write_json p.json"
    r = subprocess.run(["yosys", "-q", "-p", ys], cwd=work, capture_output=True, text=True, timeout=300)
    if r.returncode or not (work / "p.json").exists():
        log = (r.stdout + r.stderr).strip().splitlines()
        return "yosys: " + (log[-1][:160] if log else "failed")
    ports = {n: (p["direction"], len(p["bits"]))
             for n, p in json.loads((work / "p.json").read_text())["modules"][top]["ports"].items()}
    want = {"clk": ("input", 1), **{x.name: ("input", x.width) for x in spec.inputs},
            **{x.name: ("output", x.width) for x in spec.outputs}}
    if ports != want:
        return f"interface mismatch: {sorted(set(ports.items()) ^ set(want.items()))[:4]}"
    pv = [f"-P{top}.{k}={v}" for k, v in prm.items()]
    r = subprocess.run(["iverilog", "-g2012", "-o", "/dev/null", "-s", top, *pv, "s.v"], cwd=work,
                       capture_output=True, text=True, timeout=120)
    if r.returncode:
        log = r.stderr.strip().splitlines()
        return "iverilog: " + (log[0][:160] if log else "failed")
    return None


def _w(x) -> str:
    return f"[{x.width - 1}:0] " if x.width > 1 else ""


def build_core(spec: Spec, valid: list[dict], path: Path) -> None:
    ios = ["input clk"] + [f"input {_w(x)}{x.name}" for x in spec.inputs] + \
          [f"output {_w(x)}{x.name}" for x in spec.outputs]
    conns = ", ".join([".clk(clk)"] + [f".{x.name}({x.name})" for x in spec.inputs + spec.outputs])
    lines = [f"module e13_{spec.name}_core #(parameter SEL = 0) ({', '.join(ios)});", "  generate"]
    branches = []
    for i, s in enumerate(valid):
        prm = ", ".join(f".{k}({v})" for k, v in {**spec.params, **s["params"]}.items())
        branches.append((i, f"{s['prefix']}{spec.name} {'#(' + prm + ') ' if prm else ''}u ({conns});"))
    for j, (_, mod, p) in enumerate(spec.intents):
        ps = ", ".join(f".{k}({v})" for k, v in p.items())
        branches.append((1000 + j, f"{mod} {'#(' + ps + ') ' if ps else ''}u ({conns});"))
    for n, (sel, inst) in enumerate(branches):
        lines += [f"    {'if' if n == 0 else 'else if'} (SEL == {sel}) begin : b{sel}", f"      {inst}", "    end"]
    lines += ["  endgenerate", "endmodule", ""]
    src = []
    for mod in sorted({m for _, m, _ in spec.intents}):
        text = (REPO / "rtl" / REF_FILES.get(mod, "e13_refs.v")).read_text()
        if text not in src:
            src.append(text)
    seen = set()
    for s in valid:
        if s["prefix"] not in seen:
            seen.add(s["prefix"])
            src.append(s["renamed"])
    path.write_text("\n".join(src) + "\n" + "\n".join(lines))


def bank(spec: Spec, seed: int = 7) -> list[list[dict[str, int]]]:
    rng = random.Random(seed)
    out = []
    for _ in range(BANK):
        tr = []
        for _ in range(BANK_LEN):
            row = {}
            for x in spec.inputs:
                if x.name == "rst":
                    row["rst"] = 0
                elif x.width == 1:
                    row[x.name] = int(rng.random() < spec.p_one.get(x.name, 0.5))
                else:
                    row[x.name] = rng.randrange(1 << x.width)
            tr.append(row)
        out.append(tr)
    return out


# ---------------------------------------------------------------------------
# Triage

def prove_equal(a: Cand, b: Cand, work: Path) -> dict:
    try:
        r = compare(a, b, work, max_steps=40, pdr_timeout=60, bmc_timeout=300)
    except Exception as e:  # unusual RTL that the formal export rejects: never merge
        return {"verdict": "error", "error": str(e)[:200]}
    if r["verdict"] == "equivalent":
        firsts = random_divergence(a, b, 300, 200, 11, work / "xchk")
        if any(firsts):
            r["verdict"] = "unsound_proof_rejected"
    elif r["verdict"] == "distinguished":
        try:
            r["trace_min"] = minimize(a, b, r["trace"], work / "min")
        except RuntimeError:  # BMC and simulation disagree: never merge, never ask; count it
            r["verdict"] = "engine_disagreement"
    return r


def ident(live: list[int], intent: int, pool: list[dict], max_opts: int | None = None) -> dict:
    """Generalized binary search, as clear.query.identify, on precomputed witness outputs.
    pool[m] = {"len": cycles, "out": {index: tuple of outputs}}; live/intent are indices into "out"."""
    asked = []
    live = list(live)
    while len(live) > 1:
        best = None
        for m, w in enumerate(pool):
            groups: dict[tuple, list[int]] = {}
            for c in live:
                groups.setdefault(w["out"][c], []).append(c)
            if len(groups) < 2 or (max_opts and len(groups) > max_opts):
                continue
            key = (sum(len(g) ** 2 for g in groups.values()) / len(live), w["len"])
            if best is None or key < best[0]:
                best = (key, m, groups)
        if best is None:
            return {"status": "stuck", "live": live, "questions": asked}
        _, m, groups = best
        ans = pool[m]["out"][intent]
        q = {"trace": m, "length": pool[m]["len"], "options": len(groups)}
        if ans not in groups:
            asked.append(q)
            return {"status": "abstain", "questions": asked}
        live = groups[ans]
        asked.append(q)
    return {"status": "identified", "class": live[0], "questions": asked}


def run_spec(name: str) -> dict:
    spec = BY_NAME[name]
    t0 = time.perf_counter()
    work = WORK / name
    work.mkdir(parents=True, exist_ok=True)
    items = load_items(spec)
    prefixes = {}
    for i, s in enumerate(items):
        s["prefix"] = prefixes.setdefault(s["src"], f"s{len(prefixes)}_")
        s["renamed"] = rename(s["code"], s["prefix"])
        s["invalid"] = validate(spec, s, work / "val" / str(i))
    valid = [s for s in items if not s["invalid"]]
    build_core(spec, valid, work / "core.v")
    fam = Family(name=f"e13{name}", spec=spec.text, core_file=work / "core.v", core_module=f"e13_{name}_core",
                 inputs=spec.inputs, outputs=spec.outputs, fixed={}, axes={}, p_one=spec.p_one,
                 masks={"obs": spec.mask} if spec.mask else {}, data_inputs=spec.data_inputs, reset_init=True)
    obs = "obs" if spec.mask else "raw"
    cand = [Cand(fam, (("SEL", i),), obs) for i in range(len(valid))]
    icand = [Cand(fam, (("SEL", 1000 + j),), obs) for j in range(len(spec.intents))]
    allc = cand + icand
    n = len(cand)
    traces = bank(spec)
    outs = replay(allc, traces, work / "bank")  # outs[t][c][cycle]
    sigs = [tuple(tuple(outs[t][c]) for t in range(len(traces))) for c in range(len(allc))]
    proofs = Counter()
    # Cluster: different bank signatures are distinct; equal signatures merge only on a proof.
    reps, member = [], {}
    for i in range(n):
        for ci, r in enumerate(reps):
            if sigs[i] != sigs[r]:
                continue
            res = prove_equal(cand[i], cand[r], work / f"c{i}_{r}")
            proofs[res["verdict"]] += 1
            if res["verdict"] == "equivalent":
                member[i] = ci
                break
        else:
            member[i] = len(reps)
            reps.append(i)
    # Which class each intent is (scoring only), and which intents are the same behavior.
    intent_class = []
    for j in range(len(icand)):
        hit = None
        for x, r in enumerate(reps):
            if sigs[n + j] == sigs[r]:
                res = prove_equal(icand[j], cand[r], work / f"i{j}_{r}")
                proofs[res["verdict"]] += 1
                if res["verdict"] == "equivalent":
                    hit = x
                    break
        intent_class.append(hit)
    ikind, irep = [], []
    for j in range(len(icand)):
        for k, r in enumerate(irep):
            if sigs[n + j] == sigs[n + r] and \
                    prove_equal(icand[j], icand[r], work / f"ii{j}_{r}")["verdict"] == "equivalent":
                ikind.append(k)
                break
        else:
            ikind.append(len(irep))
            irep.append(j)
    # Witness pool between class representatives, with outputs for every representative and intent.
    pool, pool_pair, bmc_traces = [], [], []
    keys = reps + [n + j for j in irep]
    unresolved = []
    for x in range(len(reps)):
        for y in range(x + 1, len(reps)):
            a, b = reps[x], reps[y]
            if sigs[a] != sigs[b]:
                d, t = min((first_divergence(outs[t][a], outs[t][b]), t) for t in range(len(traces))
                           if outs[t][a] != outs[t][b])
                pool.append({"len": d + 1, "bank": (t, d), "out": {k: tuple(outs[t][k][: d + 1]) for k in keys}})
                pool_pair.append((x, y))
            else:
                res = prove_equal(cand[b], cand[a], work / f"f{x}_{y}")
                proofs[res["verdict"]] += 1
                if res.get("trace_min"):
                    pool.append({"len": len(res["trace_min"]), "trace": res["trace_min"], "out": None})
                    pool_pair.append((x, y))
                    bmc_traces.append(len(pool) - 1)
                else:
                    unresolved.append((x, y))
    if bmc_traces:
        o = replay([allc[k] for k in keys], [pool[m]["trace"] for m in bmc_traces], work / "bmcw")
        for m, om in zip(bmc_traces, o):
            pool[m]["out"] = {k: tuple(om[q]) for q, k in enumerate(keys)}
    # Identification per view; confirmation by m random 40-cycle scenario reviews.
    tags = [{valid[i]["tag"] for i in range(n) if member[i] == c} for c in range(len(reps))]
    runs = {}
    for (view, allowed), cap in [(v, c) for v in VIEWS.items() for c in (None, 4)]:
        vc = [c for c in range(len(reps)) if tags[c] & allowed]
        vpool = [w for w, (x, y) in zip(pool, pool_pair) if x in vc and y in vc]
        vr = []
        for j in irep:
            truth = intent_class[j]
            if not vc:
                res = {"status": "no valid reading", "questions": []}
            elif len(vc) == 1:
                res = {"status": "identified", "class": reps[vc[0]], "questions": []}
            else:
                res = ident([reps[c] for c in vc], n + j, vpool, cap)
            if res["status"] == "identified":
                got = reps.index(res["class"])
                outcome = "correct" if got == truth else "wrong"
                # Confirmation: the engineer reviews the chosen design on bank scenarios 0..m-1 (yes/no).
                rep = res["class"]
                detect = next((m + 1 for m in range(3) if outs[m][rep] != outs[m][n + j]), None)
            elif res["status"] == "abstain":
                outcome = "correct_abstain" if truth not in vc else "abstain_but_covered"
                detect = None
            else:
                outcome, detect = res["status"], None
            vr.append({"intent": spec.intents[j][0], "covered": truth in vc, "status": res["status"],
                       "questions": len(res["questions"]), "question_lengths": [q["length"] for q in res["questions"]],
                       "options": [q["options"] for q in res["questions"]], "outcome": outcome,
                       "confirm_detects_at": detect})
        runs[view if cap is None else view + "|k4"] = {"classes": len(vc), "runs": vr}
    # Answer tables for the noisy-answer study (experiments/e13_noisy.py): per question, an integer id for each
    # class representative's and each intent's behavior.
    tables = {}
    for view in ("samples", "samples+enum+catalog", "samples+param+catalog"):
        vc = [c for c in range(len(reps)) if tags[c] & VIEWS[view]]
        vpool = [w for w, (x, y) in zip(pool, pool_pair) if x in vc and y in vc]
        cols = [reps[c] for c in vc] + [n + j for j in irep]
        rows = []
        for w in vpool:
            ids: dict = {}
            rows.append([ids.setdefault(w["out"][c], len(ids)) for c in cols])
        tables[view] = {"k": len(vc), "truth": [vc.index(intent_class[j]) if intent_class[j] in vc else None
                                               for j in irep],
                        "lengths": [w["len"] for w in vpool], "table": rows}
    # The same identification with minimized witnesses (readable questions), for views with at most 60 class
    # pairs: measures what minimization costs in silent acceptance (doubt 36 in paper/doubt_log.md).
    min_cache = {}
    for view in ("samples", "samples+enum", "samples+enum+catalog"):
        vc = [c for c in range(len(reps)) if tags[c] & VIEWS[view]]
        vp = [(w, xy) for w, xy in zip(pool, pool_pair) if xy[0] in vc and xy[1] in vc]
        if len(vc) < 2 or len(vp) > 60:
            continue
        mtr = []
        for w, (x, y) in vp:
            if (x, y) not in min_cache:
                tr = traces[w["bank"][0]][: w["bank"][1] + 1] if "bank" in w else w["trace"]
                min_cache[(x, y)] = minimize(cand[reps[x]], cand[reps[y]], tr, work / f"m{x}_{y}")
            mtr.append(min_cache[(x, y)])
        vr = []
        for j in irep:
            truth = intent_class[j]
            res = identify([cand[reps[c]] for c in vc], icand[j], mtr, work / f"idmin_{view}")
            if res["status"] == "identified":
                outcome = "correct" if vc[res["class"]] == truth else "wrong"
            elif res["status"] == "abstain":
                outcome = "correct_abstain" if truth not in vc else "abstain_but_covered"
            else:
                outcome = res["status"]
            vr.append({"intent": spec.intents[j][0], "covered": truth in vc, "status": res["status"],
                       "questions": len(res["questions"]), "question_lengths": [q["length"] for q in res["questions"]],
                       "options": [q["options"] for q in res["questions"]], "outcome": outcome,
                       "confirm_detects_at": None})
        runs[view + "|min"] = {"classes": len(vc), "runs": vr}
    # Cross-check of the fast identification against clear.query.identify on the plain-sample view.
    vc = [c for c in range(len(reps)) if "sample" in tags[c]]
    check = []
    if len(vc) > 1:
        vpool = [(w, xy) for w, xy in zip(pool, pool_pair) if xy[0] in vc and xy[1] in vc]
        tr = [traces[w["bank"][0]][: w["bank"][1] + 1] if "bank" in w else w["trace"] for w, _ in vpool]
        for j in irep[:4]:
            a = identify([cand[reps[c]] for c in vc], icand[j], tr, work / "idchk")
            b = ident([reps[c] for c in vc], n + j, [w for w, _ in vpool])
            check.append(a["status"] == b["status"] and len(a["questions"]) == len(b["questions"]) and
                         (a["status"] != "identified" or reps[vc[a["class"]]] == b["class"]))
    # Example question: the two largest classes among the plain samples, minimized for display.
    md = []
    size = Counter(member[i] for i in range(n) if valid[i]["tag"] == "sample")
    if len(size) >= 2:
        a, b = [c for c, _ in size.most_common(2)]
        k = next((m for m, (x, y) in enumerate(pool_pair) if {x, y} == {a, b}), None)
        if k is not None:
            x, y = pool_pair[k]
            w = pool[k]
            tr = traces[w["bank"][0]][: w["bank"][1] + 1] if "bank" in w else w["trace"]
            tr = minimize(cand[reps[x]], cand[reps[y]], tr, work / "render_min")
            o = replay([cand[reps[x]], cand[reps[y]]], [tr], work / "render")[0]
            md = [f"## {name}", "", render(fam, tr, [(f"class {x} ({size[x]} of the plain samples)", o[0]),
                                                     (f"class {y} ({size[y]} of the plain samples)", o[1])]), ""]
    out = {
        "spec": name, "ambiguous": spec.ambiguous, "obs": obs,
        "items": [{"id": s["id"], "src": s["src"], "tag": s["tag"], "family": s["family"], "model": s["model"],
                   "model_id": s["model_id"], "invalid": s["invalid"], "n_open": s.get("n_open")} for s in items],
        "valid_ids": [s["id"] for s in valid], "class_of_valid": [member[i] for i in range(n)],
        "n_classes": len(reps), "class_tags": [sorted(t) for t in tags],
        "witness_lengths": [w["len"] for w in pool], "unresolved_pairs": unresolved,
        "intents": [x[0] for x in spec.intents], "intent_class": intent_class, "intent_kind": ikind,
        "intent_reps": irep, "views": runs, "answer_tables": tables, "proof_verdicts": dict(proofs),
        "ident_crosscheck": check,
        "wall_s": time.perf_counter() - t0, "question_md": md,
    }
    print(f"[e13] {name}: {len(valid)}/{len(items)} valid, {len(reps)} classes, intents->classes {intent_class}, "
          + "; ".join(f"{v}: {dict(Counter(r['outcome'] for r in out['views'][v]['runs']))}" for v in VIEWS)
          + f", crosscheck {check}, {out['wall_s']:.0f} s", flush=True)
    return out


# ---------------------------------------------------------------------------
# Scoring

def score(d: dict) -> dict:
    """Accuracy under an intent drawn uniformly from the spec's distinct intents."""
    samples = [s for s in d["items"] if s["tag"] == "sample"]
    cls = dict(zip(d["valid_ids"], d["class_of_valid"]))
    kinds = sorted(set(d["intent_kind"]))
    truth = {}
    for j, k in enumerate(d["intent_kind"]):
        truth.setdefault(k, d["intent_class"][j])

    def single(keep):
        ss = [s for s in samples if keep(s)]
        if not ss:
            return None
        return st.mean(sum(1 for s in ss if truth[k] is not None and cls.get(s["id"]) == truth[k]) / len(ss)
                       for k in kinds)

    def vote(keep):
        c = Counter(cls[s["id"]] for s in samples if keep(s) and s["id"] in cls)
        if not c:
            return 0.0
        top = max(c.values())
        win = [x for x, v in c.items() if v == top]
        return st.mean(sum(1 for w in win if truth[k] == w) / len(win) for k in kinds)

    fams = sorted({s["family"] for s in samples})
    fam_of, n_of = {}, Counter()
    for s in samples:
        if s["id"] in cls:
            fam_of.setdefault(cls[s["id"]], set()).add(s["family"])
            n_of[cls[s["id"]]] += 1
    agreed = [c for c, f in fam_of.items() if len(f) == len(fams)]
    if agreed:
        top = max(n_of[c] for c in agreed)
        cons = [c for c in agreed if n_of[c] == top]
        consensus = st.mean(sum(1 for w in cons if truth[k] == w) / len(cons) for k in kinds)
    else:
        consensus = 0.0
    out = {"spec": d["spec"], "ambiguous": d["ambiguous"], "intents": len(kinds),
           "valid_rate_samples": sum(1 for s in samples if s["id"] in cls) / max(1, len(samples)),
           "sample_classes": len({cls[s["id"]] for s in samples if s["id"] in cls}),
           "ceiling": 1 / len(kinds), "single_sample": single(lambda s: True),
           "single_by_model": {m: single(lambda s, m=m: s["model"] == m) for _, m in MODELS},
           "majority_all": vote(lambda s: True),
           "majority_by_family": {f: vote(lambda s, f=f: s["family"] == f) for f in fams},
           "cross_family_consensus": consensus, "consensus_deferred": not agreed, "views": {}}
    for view, v in d["views"].items():
        o = [r["outcome"] for r in v["runs"]]
        nn = max(1, len(o))
        res = {"classes": v["classes"], "coverage": sum(r["covered"] for r in v["runs"]) / nn,
               "correct_commit": o.count("correct") / nn, "wrong_commit": o.count("wrong") / nn,
               "abstain": (o.count("correct_abstain") + o.count("abstain_but_covered")) / nn,
               "questions_mean": st.mean(r["questions"] for r in v["runs"]) if v["runs"] else 0,
               "questions_max": max((r["questions"] for r in v["runs"]), default=0),
               "question_length_mean": st.mean(L for r in v["runs"] for L in r["question_lengths"])
               if any(r["question_lengths"] for r in v["runs"]) else None,
               "options_max": max((x for r in v["runs"] for x in r["options"]), default=0),
               "options_mean": st.mean(x for r in v["runs"] for x in r["options"])
               if any(r["options"] for r in v["runs"]) else None,
               "outcomes": dict(Counter(o))}
        for m in (1, 2, 3):
            caught = sum(1 for r in v["runs"] if r["outcome"] == "wrong" and r["confirm_detects_at"]
                         and r["confirm_detects_at"] <= m)
            res[f"wrong_after_confirm{m}"] = (o.count("wrong") - caught) / nn
        out["views"][view] = res
    return out


def main() -> None:
    names = sys.argv[1].split(",") if len(sys.argv) > 1 else [s.name for s in SPECS]
    with ProcessPoolExecutor(min(len(names), 5)) as ex:
        res = list(ex.map(run_spec, names))
    path = RES / "e13.json"
    prev = json.loads(path.read_text()) if path.exists() else {"specs": {}}
    prev.setdefault("specs", {})
    for d in res:
        prev["specs"][d["spec"]] = d
    prev["scores"] = {nm: score(d) for nm, d in prev["specs"].items()}
    path.write_text(json.dumps(prev, indent=1, default=str))
    md = ["# Questions generated from LLM-written readings (E13)", "",
          "Each question separates the two largest behavioral classes among the plain samples.", ""]
    for s in SPECS:
        if s.name in prev["specs"]:
            md += prev["specs"][s.name]["question_md"]
    (RES / "questions_e13.md").write_text("\n".join(md))
    for nm, sc in prev["scores"].items():
        print(nm, {k: v for k, v in sc.items() if k not in ("single_by_model", "views")}, flush=True)
        for v, x in sc["views"].items():
            print("   ", v, {k: (round(val, 3) if isinstance(val, float) else val) for k, val in x.items()
                             if k != "outcomes"}, flush=True)


if __name__ == "__main__":
    main()
