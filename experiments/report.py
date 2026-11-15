"""Turn results/*.json into results/summary.md and the E2 figure. Needs matplotlib (WSL `py` env)."""
from __future__ import annotations

import json
from collections import Counter
import math
import statistics as st
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RES = Path(__file__).resolve().parent.parent / "results"

# Reference palette, light mode, slots 1-4 in order (adjacent pairs pass validate_palette.js for lines).
SERIES = {"formal_po": "#2a78d6", "formal_whole": "#eb6834", "s1000": "#1baf7a", "s100": "#eda100"}
INK, INK2, MUTED, GRID, AXIS, SURF = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def load(name):
    p = RES / f"{name}.json"
    return json.loads(p.read_text()) if p.exists() else None


def e1_tables(e1) -> list[str]:
    md = ["## E1. Distinguishability of candidate readings", "",
          "| hypothesis space | readings | pairs | distinguished | proved equivalent | bounded only | "
          "behavioral classes | min. question length (median / max cycles) | median check time (s) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for key, r in e1.items():
        pairs = r["pairs"]
        v = [p["verdict"] for p in pairs]
        lens = [p["len_min"] for p in pairs if p["verdict"] == "distinguished"]
        secs = [p.get("export_s", 0) + p["pdr"].get("secs", 0) + p.get("bmc", {}).get("secs", 0) for p in pairs]
        md.append(f"| {key} | {len(r['cands'])} | {len(pairs)} | {v.count('distinguished')} | "
                  f"{v.count('equivalent')} | {v.count('bounded_equal')} | {len(r['classes'])} | "
                  f"{st.median(lens) if lens else '-'} / {max(lens) if lens else '-'} | {st.median(secs):.1f} |")
    md.append("")
    for key, r in e1.items():
        names = r["cands"]
        md += [f"Classes for {key}: " + "; ".join("{" + ", ".join(names[i] for i in c) + "}" for c in r["classes"]), ""]
    for key in [k for k in e1 if k.startswith("fifo")]:
        r = e1[key]
        n = len(r["cands"])
        cell = {}
        for p in r["pairs"]:
            s = "≡" if p["verdict"] == "equivalent" else (str(p["len_min"]) if p["verdict"] == "distinguished" else "?")
            cell[(p["i"], p["j"])] = cell[(p["j"], p["i"])] = s
        md += [f"Matrix for {key} (number = cycles in the minimized distinguishing scenario, ≡ = proved equivalent by PDR):", "",
               "| | " + " | ".join(str(j) for j in range(n)) + " |", "|---" * (n + 1) + "|"]
        for i in range(n):
            md.append(f"| {i}: {r['cands'][i]} | " + " | ".join("." if i == j else cell[(i, j)] for j in range(n)) + " |")
        md.append("")
    return md


def e2_table(e2) -> list[str]:
    md = ["## E2. Formal analysis vs random-simulation clustering", "",
          f"Random simulation: {e2['trials']} independent runs from reset per setting; a run counts if the two "
          "readings produce different outputs at any cycle. Formal: PDR then BMC from reset.", "",
          "| design | axis | size | kick prob. | formal verdict | first divergence (cycle) | formal time (s) | "
          "sim detect, 100 cycles | sim detect, 1000 cycles |", "|---|---|---|---|---|---|---|---|---|"]
    for r in e2["rows"]:
        t = r.get("export_s", 0) + r["pdr_s"] + (r.get("bmc_s") or 0)
        md.append(f"| {r['family']} | {r['axis']} | {r['size']} | {r.get('p_kick', '-')} | {r['verdict']} | "
                  f"{r.get('div_cycle', '-')} | {t:.1f} | {r['sim']['100']['detect']:.3f} | {r['sim']['1000']['detect']:.3f} |")
    return md + [""]


def e3_table(e3) -> list[str]:
    md = ["## E3. Counterexample-guided clarification against a hidden intent", "",
          "| hypothesis space | classes k | autonomous ceiling (uniform intent) | questions mean / max | "
          "log2 k | lower bound (binary) | intent identified and proved equivalent | out-of-hypothesis intent |",
          "|---|---|---|---|---|---|---|---|"]
    for key, r in e3.items():
        ooh = "; ".join(f"{o['intent']}: {o['status']} after {o['questions']} q" for o in r["out_of_hypothesis"])
        md.append(f"| {key} | {r['classes']} | {r['autonomous_ceiling_uniform']:.3f} | "
                  f"{r['questions_mean']:.2f} / {r['questions_max']} | {math.log2(r['classes']):.2f} | "
                  f"{r['lower_bound_binary']} | {r['in_hypothesis_correct']:.0%} | {ooh} |")
    return md + [""]


def _spread(points, gap):
    """Nudge endpoint labels apart vertically so they never collide (points: list of [y, ...])."""
    order = sorted(range(len(points)), key=lambda i: points[i][0])
    ys = [points[i][0] for i in order]
    for k in range(1, len(ys)):
        ys[k] = max(ys[k], ys[k - 1] + gap)
    out = [0.0] * len(points)
    for k, i in enumerate(order):
        out[i] = ys[k]
    return out


def fig_e2(e2, e2b=None) -> None:
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 8.5, "axes.edgecolor": AXIS,
                         "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED})
    panels = [("fifo", "FULL_RW", "FIFO: accept a write when full\nand read in the same cycle?", "FIFO depth (entries)"),
              ("watchdog", "OFF_BY_ONE", "Watchdog: time out after N\nor N+1 idle cycles?", "N (cycles)")]
    per_out = {}
    for r in (e2b or {}).get("rows", []):
        per_out[(r["family"], r["size"], r["axis"])] = r["per_output"]["verdict"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True, facecolor=SURF)
    handles = {}
    for ax, (fam, axis, title, xl) in zip(axes, panels):
        rows = sorted((r for r in e2["rows"] if r["family"] == fam and r["axis"] == axis and r.get("p_kick", 0.5) == 0.5),
                      key=lambda r: r["size"])
        xs = [r["size"] for r in rows]
        # A solver timeout has no verdict: it is a gap in the line (NaN), never a 0% point.
        found = lambda v: 1.0 if v == "distinguished" else (math.nan if v == "unknown" else 0.0)
        series = []
        if fam == "fifo":
            if all((fam, x, axis) in per_out for x in xs):
                series.append(("formal_po", "Formal, one miter per output", "o", [found(per_out[(fam, x, axis)]) for x in xs]))
            series.append(("formal_whole", "Formal, whole-design miter", "D", [found(r["verdict"]) for r in rows]))
        else:  # a single output: the whole-design miter is the per-output miter
            series.append(("formal_po", "Formal, one miter per output", "o", [found(r["verdict"]) for r in rows]))
        series += [("s1000", "Random sim, 1000 cycles", "s", [r["sim"]["1000"]["detect"] for r in rows]),
                   ("s100", "Random sim, 100 cycles", "^", [r["sim"]["100"]["detect"] for r in rows])]
        ax.set_facecolor(SURF)
        for key, label, mk, ys in series:
            (h,) = ax.plot(xs, ys, color=SERIES[key], lw=1.6, marker=mk, ms=6, markeredgecolor=SURF,
                           markeredgewidth=1.2, label=label, zorder=3)
            handles[label] = h
        if fam == "fifo":
            # Solver timeouts are not "no difference": draw them as open markers and say so once.
            tx = [r["size"] for r in rows if r["verdict"] == "unknown"]
            if tx:
                ax.plot(tx, [0.0] * len(tx), linestyle="none", marker="D", ms=6, markerfacecolor=SURF,
                        markeredgecolor=SERIES["formal_whole"], markeredgewidth=1.4, zorder=4)
                # Placed in the empty band between the 100% line and the falling sim curves.
                ax.text(tx[0] * 0.72, 0.62, "Open diamonds: whole-design\nmiter timed out, no verdict",
                        ha="left", va="center", fontsize=7, color=INK2, zorder=5)
        # One endpoint label per distinct value, so equal endpoints do not stack up unlabeled.
        pct = lambda v: f"{v:.1%}" if 0 < v < 0.01 else f"{v:.0%}"
        ends: dict[str, float] = {}
        for _, _, _, ys in series:
            if not math.isnan(ys[-1]):
                ends.setdefault(pct(ys[-1]), ys[-1])
        labels = sorted(ends.items(), key=lambda kv: kv[1])
        for (txt, v), ly in zip(labels, _spread([[v] for _, v in labels], 0.075)):
            ax.annotate(txt, (xs[-1], v), xytext=(xs[-1] * 1.12, ly),
                        textcoords="data", va="center", fontsize=7.5, color=INK2)
        ax.set_xscale("log", base=2)
        ax.set_xticks(xs)
        ax.set_xticklabels([str(x) for x in xs])
        ax.set_xlim(xs[0] / 1.3, xs[-1] * 1.75)
        ax.set_ylim(-0.05, 1.12)
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
        ax.yaxis.grid(True, color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(length=0)
        ax.set_title(title, fontsize=8.5, color=INK, loc="left")
        ax.set_xlabel(xl)
    axes[0].set_ylabel("Runs that expose the ambiguity")
    order = [k for k in ("Formal, one miter per output", "Formal, whole-design miter",
                         "Random sim, 1000 cycles", "Random sim, 100 cycles") if k in handles]
    fig.legend([handles[k] for k in order], order, loc="upper center", ncol=4, frameon=False, fontsize=7.5,
               labelcolor=INK2, bbox_to_anchor=(0.5, 1.0), handlelength=1.6, columnspacing=1.2)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    for ext in ("png", "pdf"):
        fig.savefig(RES / f"fig_e2_detection.{ext}", dpi=220, facecolor=SURF)


def e2b_table(e2b) -> list[str]:
    md = ["## E2b. Formal cost: whole-design miter vs one miter per output", "",
          "Witness pairs stop at the first separating output (narrow outputs first); their whole-design numbers "
          "are in E2. The IMPL pair is an equivalence and needs every output.", "",
          "| FIFO depth | pair | whole: verdict (s) | per-output: verdict (s) | first divergence (cycle) | "
          "per-output verdicts | sim cross-check of proof |",
          "|---|---|---|---|---|---|---|"]
    for r in e2b["rows"]:
        p = r["per_output"]
        w = r.get("whole")
        whole = f"{w['verdict']} ({w['secs']:.1f})" if w else "see E2"
        outs = ", ".join(f"{k}: {v}" for k, v in p["outputs"].items())
        x = r.get("xchk_divergences")
        md.append(f"| {r['size']} | conventional vs {r['axis']} | {whole} | {p['verdict']} ({p['secs']:.1f}) | "
                  f"{p['div_cycle'] or '-'} | {outs} | {'-' if x is None else f'{x} of 300 runs diverge'} |")
    return md + [""]


def e4_table(e4) -> list[str]:
    md = ["## E4. Environment contracts (FIFO depth 4, 9 readings)", "",
          "Classes and the worst-case number of questions to identify a hidden intent, per contract and observation "
          "model. Witnesses must be legal under the contract for both readings; every witness passed the replay and "
          "legality audit and every proof survived 300 contract-respecting random runs.", "",
          "| contract | raw: classes | raw: questions max (mean) | valid-masked: classes | valid-masked: questions max (mean) | out-of-hypothesis reading still distinguishable |",
          "|---|---|---|---|---|---|"]
    e3 = load("e3") or {}
    for name in ("none", "no_write_when_full", "no_read_when_empty", "both"):
        cells = []
        for obs in ("raw", "valid"):
            r = e4.get(f"{name}/{obs}")
            if name == "none":
                q = e3.get(f"fifo4/{obs}", {})
                cells += [str(r["classes"]), f"{q.get('questions_max', '-')} ({q.get('questions_mean', 0):.2f})"]
            else:
                cells += [str(r["classes"]), f"{r['questions_max']} ({r['questions_mean']:.2f})"]
        ooh = "yes (E3)" if name == "none" else ("yes" if all(
            e4[f"{name}/{o}"]["ooh_cap_minus_one"] == "distinguished" for o in ("raw", "valid")) else "no")
        md.append(f"| {name.replace('_', ' ')} | " + " | ".join(cells) + f" | {ooh} |")
    md.append("")
    for name in ("no_write_when_full", "no_read_when_empty", "both"):
        for obs in ("raw", "valid"):
            r = e4[f"{name}/{obs}"]
            md.append(f"Classes under {name}/{obs}: " + "; ".join("{" + ", ".join(c) + "}" for c in r["class_members"]))
    return md + [""]


def e5_table(e5) -> list[str]:
    d = e5["discovery"]
    md = ["## E5. Relational invariants: Houdini at depth 4, checked at every depth", "",
          f"Templates: {e5['templates']}. Houdini at depth 4: {d['iterations']} SAT rounds, {d['secs']:.1f} s; kept: "
          + ", ".join(d["kept"]) + ".",
          f"Negative control (conventional vs FULL_RW, depth 4): Houdini proves equivalence = "
          f"{e5['negative_control_full_rw']['proves_equivalence']}.", "",
          "| FIFO depth | latches (nordff) | plain PDR, whole miter (E2b) | inv + PDR, folded export | inv + PDR, nordff export | ABC 1-induction, nordff: step (s) | ABC 1-induction, folded | Yosys SAT 1-induction (Houdini at depth): proves, time (s) | random-sim cross-check |",
          "|---|---|---|---|---|---|---|---|---|"]
    e2b = load("e2b") or {"rows": []}
    conf = load("e5_confirm") or {}
    plain = {r["size"]: r["whole"] for r in e2b["rows"] if r["axis"] == "IMPL"}
    nd = {r["depth"]: r for r in conf.get("nordff", [])}
    ab = {k: {r["depth"]: r for r in conf.get("abc", {}).get(k, [])} for k in ("nordff", "folded")}

    def pdr(v, t):
        return f"{v} ({t:.0f} s)" if v == "proved" else f"{v} (gave up at {t:.0f} s)"

    for r in e5["rows"]:
        D = r["depth"]
        p = plain.get(D)
        ps = (f"{p['verdict']} ({p['secs']:.0f} s)" if p["verdict"] == "equivalent" else f"{p['verdict']}") if p else "not run"
        n, an, af = nd.get(D), ab["nordff"].get(D), ab["folded"].get(D)
        x = r.get("xchk_divergences")
        cells = [str(D), str(an["step"].get("latches")) if an else "-", ps, pdr(r["pdr"], r["pdr_total_s"]),
                 pdr(n["pdr"], n["pdr_total_s"]) if n else "-",
                 f"{an['base']['verdict']}, {an['step']['verdict']} ({an['step']['secs']:.1f})" if an else "-",
                 af["step"]["verdict"] if af else "-", f"{r['sat']['proves']}, {r['sat']['secs']:.1f}",
                 "-" if x is None else f"{x} of 300 runs diverge"]
        md.append("| " + " | ".join(cells) + " |")
    ctl = conf.get("abc", {}).get("controls", [])
    if ctl:
        md += ["", "Controls (conventional vs FULL_RW, same invariant): " + "; ".join(
            f"{c['name']}: base {c['base']['verdict']}, step {c['step']['verdict']}" for c in ctl) + "."]
    c = conf.get("control")
    if c:
        md += [f"Control at depth 256 (nordff): Yosys SAT Houdini proves = {c['sat_houdini_proves']} ({c['sat_secs']:.0f} s); "
               f"PDR {c['pdr']} in {c['pdr_s']:.0f} s."]
    return md + [""]


def e6_table(e6) -> list[str]:
    md = ["## E6/E7. Witness lifting and folded questions", "",
          "| ambiguity | template (segment lengths as a function of size) | one-time small-witness cost (s) | target sizes verified | longest verified witness (cycles) | replay time at largest size (s) | rows shown after folding |",
          "|---|---|---|---|---|---|---|"]
    for L in e6["rows"]:
        if L["status"] != "ok":
            md.append(f"| {L['family']} {L['axis']} | {L['status']} | | | | | |")
            continue
        tpl = "; ".join(f"{','.join(f'{k}={v}' for k, v in s['inputs'].items())}: {s['length']}" for s in L["template"])
        small = sum(s.get("secs", 0) for s in L["small"])
        ok = [t for t in L["targets"] if t["verified"]]
        big = max(ok, key=lambda t: t["size"]) if ok else None
        md.append(f"| {L['family']} {L['axis']} | {tpl} | {small:.1f} | {len(ok)} of {len(L['targets'])} "
                  f"({', '.join(str(t['size']) for t in ok)}) | {big['length'] if big else '-'} | "
                  f"{big['replay_s']:.2f} | {big.get('rows_folded', '-')} of {big.get('rows_full', '-')} |"
                  if big else f"| {L['family']} {L['axis']} | {tpl} | {small:.1f} | 0 | - | - | - |")
    return md + [""]


def e8_table(e8) -> list[str]:
    return ["## E8. Arbiter (4 requesters, 16 readings)", "",
            f"Pairs: {len(e8['pairs'])}; distinguished {e8['distinguished']}, proved equivalent {e8['equivalent']}, "
            f"other {e8['other']}. Behavioral classes: {len(e8['classes'])}. Minimized question length median "
            f"{e8['len_min_median']} cycles, max {e8['len_min_max']}. Identification: questions mean "
            f"{e8['questions_mean']:.2f}, max {e8['questions_max']}, largest option count {e8['max_options']}, binary "
            f"lower bound {e8['lower_bound_binary']}, correct {e8['correct']:.0%}. Out-of-hypothesis intent: "
            + "; ".join(f"{o['intent']}: {o['status']} after {o['questions']} q" for o in e8["ooh"]), ""]


def e9_table(e9) -> list[str]:
    md = ["## E9. Identification with wrong answers (400 sessions per cell, intent cycled over classes)", "",
          "| hypothesis space | k | answer error rate | elimination: accuracy | elimination: questions | Bayesian: accuracy | Bayesian: unresolved | Bayesian: questions mean (max) |",
          "|---|---|---|---|---|---|---|---|"]
    for key, r in e9.items():
        for eps in ("0.0", "0.05", "0.1", "0.2"):
            h, b = r["results"][f"hard@{eps}"], r["results"][f"bayes@{eps}"]
            md.append(f"| {key} | {r['classes']} | {float(eps):.0%} | {h['accuracy']:.1%} | {h['questions_mean']:.2f} | "
                      f"{b['accuracy']:.1%} | {b['unresolved']:.1%} | {b['questions_mean']:.2f} ({b['questions_max']}) |")
    return md + [""]


def e10_table(e10) -> list[str]:
    md = ["## E10. Factored triage", "",
          "| hypothesis space | axes relevant (of total) | context-dependent axes | predicted classes 2^r | classes from all pairs | checks: factored vs pairwise |",
          "|---|---|---|---|---|---|"]
    for key, r in e10.items():
        md.append(f"| {key} | {', '.join(r['relevant']) or 'none'} ({len(r['relevant'])} of {len(r['axes'])}) | "
                  f"{', '.join(r['context_dependent']) or 'none'} | {r['predicted_classes']} | {r['pairwise_classes']} | "
                  f"{r['checks_factored']} vs {r['checks_pairwise']} |")
    return md + [""]


def e11_table(e11) -> list[str]:
    md = ["## E11. Silent acceptance of out-of-hypothesis intents, and confirmation", "",
          "| hypothesis space | out-of-hypothesis intent | outcome of identification | random confirmation: catch with 1 / 3 questions | mutant-directed confirmation | in-hypothesis sessions flagged (cost) |",
          "|---|---|---|---|---|---|"]
    for key, r in e11.items():
        out = f"{r['status']} after {r['questions']} q" + (f" (matched {r['matched_class']})" if r.get("matched_class") else "")
        rnd = f"{r['catch_1']:.1%} / {r['catch_3']:.1%}" if "catch_1" in r else "-"
        m = r.get("mutant_confirmation")
        mut = f"caught: {m['caught']} ({m['question_cycles']}-cycle question)" if m else "-"
        c = r["in_hypothesis_cost"]
        md.append(f"| {key} | {r['ooh']} | {out} | {rnd} | {mut} | {c['in_h_flagged']} of {c['in_h_sessions']} "
                  f"(+{c['questions_added']} questions) |")
    return md + [""]


def fig_scaling(e2b, e5, e6) -> None:
    """Time to a verdict as the FIFO grows: proofs (left) and FULL_RW witnesses (right)."""
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 8.5, "axes.edgecolor": AXIS,
                         "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED})
    col = {"plain": "#eb6834", "inv": "#1baf7a", "ind": "#2a78d6", "bmc": "#eb6834", "lift": "#6250d6"}
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3), sharey=True, facecolor=SURF)
    handles = []

    def series(ax, xs, ys, ok, key, label, mk, ls="-", lab_off=None):
        # Timeouts are drawn as open markers at the time the engine gave up; they are not verdicts.
        good = [(x, y) for x, y, o in zip(xs, ys, ok) if o]
        bad = [(x, y) for x, y, o in zip(xs, ys, ok) if not o]
        if good:
            (h,) = ax.plot(*zip(*good), color=col[key], lw=1.6, ls=ls, marker=mk, ms=6, markeredgecolor=SURF,
                           markeredgewidth=1.2, zorder=3, label=label)
            handles.append((ax, h))
            if lab_off is not None:
                x, y = good[-1]
                ax.annotate(label, (x, y), xytext=lab_off, textcoords="offset points", fontsize=7, color=INK2,
                            ha="right" if lab_off[0] < 0 else "left")
        if bad:
            ax.plot([x for x, _ in bad], [y for _, y in bad], linestyle="none", marker=mk, ms=6, markerfacecolor=SURF,
                    markeredgecolor=col[key], markeredgewidth=1.4, zorder=4)

    imp = sorted((r for r in e2b["rows"] if r["axis"] == "IMPL"), key=lambda r: r["size"])
    series(axes[0], [r["size"] for r in imp], [r["whole"]["secs"] for r in imp],
           [r["whole"]["verdict"] == "equivalent" for r in imp], "plain", "plain PDR", "D")
    series(axes[0], [r["depth"] for r in e5["rows"]], [r["pdr_total_s"] for r in e5["rows"]],
           [r["pdr"] == "proved" for r in e5["rows"]], "inv", "invariant + PDR", "o")
    conf = load("e5_confirm") or {}
    ab = conf.get("abc", {}).get("nordff", [])
    if ab:
        series(axes[0], [r["depth"] for r in ab], [r["base"]["secs"] + r["step"]["secs"] for r in ab],
               [r["base"]["verdict"] == "base_holds" and r["step"]["verdict"] == "inductive" for r in ab], "ind",
               "invariant + 1-induction (ABC)", "s")
    series(axes[0], [r["depth"] for r in e5["rows"]], [r["sat"]["secs"] for r in e5["rows"]],
           [r["sat"]["proves"] for r in e5["rows"]], "ind", "invariant + 1-induction (Yosys SAT)", "v", ls="--")
    fr = sorted((r for r in e2b["rows"] if r["axis"] == "FULL_RW"), key=lambda r: r["size"])
    series(axes[1], [r["size"] for r in fr], [r["per_output"]["secs"] for r in fr],
           [r["per_output"]["verdict"] == "distinguished" for r in fr], "bmc", "BMC, one miter per output", "D",
           lab_off=(6, -4))
    L = next(x for x in e6["rows"] if x["family"] == "fifo" and x["axis"] == "FULL_RW")
    small = sum(s.get("secs", 0) for s in L["small"])
    tg = L["targets"]
    series(axes[1], [t["size"] for t in tg], [small + t["replay_s"] for t in tg], [t["verified"] for t in tg],
           "lift", "lifted witness, replayed", "^", lab_off=(-6, 8))
    for ax, title in zip(axes, ("Proving two FIFO encodings equivalent", "Finding the FULL_RW witness")):
        ax.set_facecolor(SURF)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        xs = [4, 16, 64, 256, 1024]
        ax.set_xticks(xs)
        ax.set_xticklabels([str(x) for x in xs])
        ax.set_xticks([8, 32, 128, 512], minor=True)
        ax.set_xticklabels([], minor=True)
        ax.set_xlim(3.2, 1024 * 1.6)
        ax.set_ylim(0.008, 5000)
        ax.text(3.5, 2600, "open marker: engine gave up, no verdict", fontsize=6.5, color=MUTED)
        ax.yaxis.grid(True, color=GRID, lw=0.6, which="major")
        ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(length=0)
        ax.set_title(title, fontsize=8.5, color=INK, loc="left")
        ax.set_xlabel("FIFO depth (entries)")
    axes[0].set_ylabel("Time to verdict (s)")
    for ax in axes:
        hs = [h for a, h in handles if a is ax]
        ax.legend(hs, [h.get_label() for h in hs], loc="lower right", frameon=False, fontsize=6.8, labelcolor=INK2,
                  handlelength=3.6, borderaxespad=0.3)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(RES / f"fig_scaling.{ext}", dpi=220, facecolor=SURF)


def e5b_table(rows) -> list[str]:
    md = ["## E5 baselines: ABC's own engines on the plain miter (no invariant)", "",
          "| FIFO depth | `dprove` | `scorr` then `pdr` | `ind -F 2` | `ind -F 5` | `ind -F 10` |", "|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['depth']} | " + " | ".join(
            f"{r[k]['verdict']} ({r[k]['secs']:.1f} s)" if k in r else "-"
            for k in ("dprove", "scorr_pdr", "ind2", "ind5", "ind10")) + " |")
    return md + [""]


def e12_table(e12) -> list[str]:
    md = ["## E12. OpenTitan prim_fifo_sync: the IP's parameters as readings", "",
          "| depth | observation model | classes | pairs proved equal | question lengths (cycles) | questions max | identified | triage wall time (s) |",
          "|---|---|---|---|---|---|---|---|"]
    for r in e12["rows"]:
        lens = sorted({p["len_min"] for p in r["pairs"] if p["len_min"]})
        eq = sum(p["verdict"] == "equivalent" for p in r["pairs"])
        md.append(f"| {r['depth']} | {r['obs']} | {len(r['classes'])} | {eq} of {len(r['pairs'])} | "
                  f"{', '.join(map(str, lens))} | {r['questions_max']} | {r['identified']} of {len(r['classes'])} | "
                  f"{r['wall_s']:.1f} |")
    md += ["", "Four-state check of OutputZeroIfEmpty (raw outputs): " + "; ".join(
        f"depth {x['depth']}: simulation diverges in {x['four_state_detect']:.0%} of runs at median cycle "
        f"{x['four_state_first_median']:.0f}, two-valued formal witness {x['formal_two_valued_len']} cycles"
        for x in e12["x_check"]) + ".", ""]
    return md


def e13_tables(e13) -> list[str]:
    sc = e13["scores"]
    order = [n for n in ["fifo", "watchdog", "arbiter", "seqdet", "s2p", "edge_detect", "counter", "up_counter",
                         "load_reg", "majority"] if n in sc]
    amb = [n for n in order if sc[n]["ambiguous"]]
    views = ["samples", "samples+enum", "samples+enum+catalog", "samples+param", "samples+param+catalog"]

    def pct(x):
        return "-" if x is None else f"{100 * x:.0f}%"

    def mean(f, names):
        v = [f(sc[n]) for n in names]
        v = [x for x in v if x is not None]
        return sum(v) / len(v) if v else None

    md = ["## E13. Study B pilot: LLM-generated readings, uniformly random hidden intent", "",
          "Baselines use the plain samples (6 models, 3 samples each). CLEAR-RTL cells: coverage / correct commit / "
          "wrong commit / abstain / questions (mean).", "",
          "| spec | intents | valid samples | sample classes | ceiling | single sample | majority | consensus | "
          + " | ".join(views) + " |", "|---|---|---|---|---|---|---|---|" + "---|" * len(views)]
    for n in order:
        s = sc[n]
        cons = "deferred" if s["consensus_deferred"] else pct(s["cross_family_consensus"])
        cells = [n + ("" if s["ambiguous"] else " (control)"), str(s["intents"]), pct(s["valid_rate_samples"]),
                 str(s["sample_classes"]), pct(s["ceiling"]), pct(s["single_sample"]), pct(s["majority_all"]), cons]
        for v in views:
            x = s["views"].get(v)
            cells.append("-" if not x else f"{pct(x['coverage'])} / {pct(x['correct_commit'])} / "
                         f"{pct(x['wrong_commit'])} / {pct(x['abstain'])} / {x['questions_mean']:.1f}")
        md.append("| " + " | ".join(cells) + " |")
    if amb:
        cells = ["**macro mean, ambiguous**", "", pct(mean(lambda s: s["valid_rate_samples"], amb)), "",
                 pct(mean(lambda s: s["ceiling"], amb)), pct(mean(lambda s: s["single_sample"], amb)),
                 pct(mean(lambda s: s["majority_all"], amb)), pct(mean(lambda s: s["cross_family_consensus"], amb))]
        for v in views:
            cells.append(" / ".join(pct(mean(lambda s, k=k: s["views"][v][k], amb))
                                    for k in ("coverage", "correct_commit", "wrong_commit", "abstain"))
                         + f" / {mean(lambda s: s['views'][v]['questions_mean'], amb):.1f}")
        md.append("| " + " | ".join(cells) + " |")
    md += ["", "Realism checks (macro mean over ambiguous specs): options per question, the 4-option cap, minimized "
           "witnesses, and a confirmation round of m random 40-cycle scenario reviews.", "",
           "| view | classes (mean) | options max | wrong commit | with 4-option cap: wrong / questions | minimized witnesses: wrong / question length | wrong after confirmation m=1 / 2 / 3 |",
           "|---|---|---|---|---|---|---|"]
    for v in views:
        def g(key, vv=v):
            return mean(lambda s: s["views"].get(vv, {}).get(key), amb)
        k4 = v + "|k4"
        mn = v + "|min"
        has_min = all(mn in sc[n]["views"] for n in amb)
        md.append(f"| {v} | {g('classes'):.1f} | {max(sc[n]['views'][v]['options_max'] for n in amb)} | "
                  f"{pct(g('wrong_commit'))} | {pct(g('wrong_commit', k4))} / {g('questions_mean', k4):.1f} | "
                  + (f"{pct(g('wrong_commit', mn))} / {g('question_length_mean', mn):.1f} vs {g('question_length_mean'):.1f}"
                     if has_min else "not computed (too many class pairs)")
                  + f" | {pct(g('wrong_after_confirm1'))} / {pct(g('wrong_after_confirm2'))} / "
                    f"{pct(g('wrong_after_confirm3'))} |")
    md += ["", "Single-sample accuracy by model (mean over intents):", "",
           "| model | " + " | ".join(order) + " |", "|---|" + "---|" * len(order)]
    for m in next(iter(sc.values()))["single_by_model"]:
        md.append(f"| {m} | " + " | ".join(pct(sc[n]["single_by_model"].get(m)) for n in order) + " |")
    md += ["", "Invalid readings by source and reason:", ""]
    reasons = Counter()
    for d in e13["specs"].values():
        for s in d["items"]:
            if s["invalid"]:
                reasons[(s["tag"], s["model"], s["invalid"].split(":")[0])] += 1
    md += [f"- {t}, {m}: {r} ({c})" for (t, m, r), c in sorted(reasons.items())] or ["- none"]
    return md + [""]


def main() -> None:
    env, e1, e2, e3 = load("env"), load("e1"), load("e2"), load("e3")
    e2b = load("e2b")
    e4, e5, e6, e8, e9, e10, e11 = (load(n) for n in ("e4", "e5", "e6", "e8", "e9", "e10", "e11"))
    e5b, e12, e13 = load("e5_baselines"), load("e12"), load("e13")
    md = ["# CLEAR-RTL pilot results", "", f"Environment: {env}", ""]
    if e1:
        md += e1_tables(e1)
    if e2:
        md += e2_table(e2)
        fig_e2(e2, e2b)
        md += ["![E2 detection](fig_e2_detection.png)", ""]
    if e2b:
        md += e2b_table(e2b)
    if e3:
        md += e3_table(e3)
    for data, fn in ((e4, e4_table), (e5, e5_table), (e6, e6_table), (e8, e8_table), (e9, e9_table),
                     (e10, e10_table), (e11, e11_table), (e5b, e5b_table), (e12, e12_table), (e13, e13_tables)):
        if data:
            md += fn(data)
    if e2b and e5 and e6:
        fig_scaling(e2b, e5, e6)
        md += ["![Scaling](fig_scaling.png)", ""]
    (RES / "summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
