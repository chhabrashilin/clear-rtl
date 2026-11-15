"""Counterexample-guided clarification: pick trace queries, ask an oracle, shrink the hypothesis set."""
from __future__ import annotations

import math
from pathlib import Path

from .families import Cand, Family
from .sim import Trace, first_divergence, replay, unpack_out


def identify(classes: list[Cand], intent: Cand, pool: list[Trace], work: Path) -> dict:
    """Generalized binary search over behavioral classes.

    Each query is a distinguishing trace; its answer options are the distinct output sequences the
    live classes produce on it (each option is formally guaranteed to be a different behavior). The
    oracle stands in for the engineer: it answers with its own behavior on the trace, or "none of
    these" when its behavior matches no option, which makes the agent abstain instead of guessing."""
    outs = replay(classes + [intent], pool, work)
    live = list(range(len(classes)))
    asked = []
    while len(live) > 1:
        best = None
        for t, tr in enumerate(pool):
            groups: dict[tuple, list[int]] = {}
            for c in live:
                groups.setdefault(tuple(outs[t][c]), []).append(c)
            if len(groups) < 2:
                continue
            expected_left = sum(len(g) ** 2 for g in groups.values()) / len(live)
            key = (expected_left, len(tr))
            if best is None or key < best[0]:
                best = (key, t, groups)
        if best is None:
            return {"status": "stuck", "live": live, "questions": asked}
        _, t, groups = best
        answer = tuple(outs[t][len(classes)])
        q = {"trace": t, "length": len(pool[t]), "options": len(groups), "live_before": len(live)}
        if answer not in groups:
            q["answer"] = "none of these"
            asked.append(q)
            return {"status": "abstain", "live": live, "questions": asked}
        live = groups[answer]
        q["answer"] = [classes[c].describe() for c in live]
        asked.append(q)
    return {"status": "identified", "class": live[0], "questions": asked}


def lower_bound(k: int, max_options: int) -> int:
    """Any strategy with at most m answer options per question needs ceil(log_m k) questions
    in the worst case to single out one of k distinguishable classes."""
    return 0 if k <= 1 else math.ceil(math.log(k) / math.log(max(2, max_options)) - 1e-9)


def render(fam: Family, trace: Trace, options: list[tuple[str, list[int]]]) -> str:
    """Markdown for one clarification question: the input scenario plus each option's outputs on
    the cycles where the options disagree."""
    # Show every input except an unused reset: an all-zero column (kick never asserted) is the point.
    shown_inputs = [s.name for s in fam.inputs if s.name != "rst" or any(row.get("rst") for row in trace)]
    divs = sorted({i for _, a in options for _, b in options if a != b
                   for i in range(len(trace)) if a[i] != b[i]})
    first = divs[0] if divs else len(trace) - 1
    lines = [f"Spec: \"{fam.spec}\"", "",
             f"Scenario from reset ({len(trace)} cycles); the readings first disagree at cycle {first + 1}.", ""]
    head = ["cycle", *shown_inputs] + [f"{lbl}" for lbl, _ in options]
    lines.append("| " + " | ".join(head) + " |")
    lines.append("|" + "---|" * len(head))
    for i, row in enumerate(trace):
        cells = [str(i + 1)] + [str(row.get(n, 0)) for n in shown_inputs]
        for _, seq in options:
            o = unpack_out(fam, seq[i])
            cells.append(" ".join(f"{k}={v}" for k, v in o.items()))
        mark = " **<- differs**" if i in divs else ""
        lines.append("| " + " | ".join(cells) + " |" + mark)
    lines += ["", "Which behavior is intended? (or: either is fine / this cannot happen / none of these)"]
    return "\n".join(lines)


def compact_rows(fam: Family, trace: Trace, options: list[tuple[str, list[int]]]) -> list[tuple[int, int]]:
    """Fold the scenario into groups of consecutive cycles that the engineer can read as one step:
    same control inputs, no option's outputs change, and no disagreement. Returns (first, last) cycles."""
    divs = {i for _, a in options for _, b in options for i in range(len(trace)) if a[i] != b[i]}

    def ctrl(i):
        return tuple((k, v) for k, v in sorted(trace[i].items()) if k not in fam.data_inputs)

    groups, i = [], 0
    while i < len(trace):
        j = i
        while (j + 1 < len(trace) and i not in divs and j + 1 not in divs and ctrl(j + 1) == ctrl(i)
               and all(seq[j + 1] == seq[j] for _, seq in options)):
            j += 1
        groups.append((i, j))
        i = j + 1
    return groups


def render_compact(fam: Family, trace: Trace, options: list[tuple[str, list[int]]]) -> str:
    """The same question with uneventful stretches folded into one row (e.g. 'cycles 2-63, 62x')."""
    shown = [s.name for s in fam.inputs if s.name != "rst" or any(row.get("rst") for row in trace)]
    divs = {i for _, a in options for _, b in options for i in range(len(trace)) if a[i] != b[i]}
    first = min(divs) if divs else len(trace) - 1
    lines = [f"Spec: \"{fam.spec}\"", "",
             f"Scenario from reset ({len(trace)} cycles, folded); the readings first disagree at cycle {first + 1}.", ""]
    head = ["cycles", *shown] + [lbl for lbl, _ in options]
    lines += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for i, j in compact_rows(fam, trace, options):
        span = f"{i + 1}" if i == j else f"{i + 1}-{j + 1} ({j - i + 1}x)"
        cells = [span]
        for n in shown:
            vals = [trace[t].get(n, 0) for t in range(i, j + 1)]
            if len(set(vals)) == 1:
                cells.append(str(vals[0]))
            else:  # data that changes inside a folded stretch: first values and how many there are
                cells.append(f"{vals[0]}, {vals[1]}, ... ({len(vals)} values)" if len(vals) > 2 else ", ".join(map(str, vals)))
        for _, seq in options:
            cells.append(" ".join(f"{k}={v}" for k, v in unpack_out(fam, seq[i]).items()))
        lines.append("| " + " | ".join(cells) + " |" + (" **<- differs**" if i in divs else ""))
    lines += ["", "Which behavior is intended? (or: either is fine / this cannot happen / none of these)"]
    return "\n".join(lines)


__all__ = ["identify", "lower_bound", "render", "render_compact", "compact_rows", "first_divergence"]
