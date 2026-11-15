"""Witness lifting across a size parameter.

BMC cost grows with the depth of the distinguishing state, so a FIFO of depth 1024 is out of reach.
But ambiguities in parameterized designs are usually about a rule ("a write when full and reading"),
and the shortest witness has the same shape at every size: fill, then do the corner operation. We
find minimized witnesses at two small sizes, describe each as run-length segments of control inputs,
fit each segment length as a linear function of the size, extrapolate to the target size, and replay
the extrapolated trace on the target-size readings. The replay is the check: a lifted trace counts
only if the target-size readings really diverge on it, so lifting can fail but cannot lie.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from .families import Cand, Family
from .formal import compare
from .sim import Trace, first_divergence, minimize, replay


def segments(fam: Family, trace: Trace) -> list[tuple[tuple, int]]:
    """Run-length segments over the control projection (data inputs and rst ignored)."""
    segs: list[list] = []
    for row in trace:
        key = tuple(sorted((k, v) for k, v in row.items() if k not in fam.data_inputs and k != "rst"))
        if segs and segs[-1][0] == key:
            segs[-1][1] += 1
        else:
            segs.append([key, 1])
    return [(k, n) for k, n in segs]


def expand(fam: Family, segs: list[tuple[tuple, int]]) -> Trace:
    names = [s.name for s in fam.inputs]
    tr = []
    for key, n in segs:
        row = {k: 0 for k in names}
        row.update(dict(key))
        tr += [dict(row) for _ in range(n)]
    return fam.canon(tr) if fam.canon else tr


def small_witness(make: Callable[[int], Family], pair: Callable[[Family], tuple[Cand, Cand]], size: int,
                  work: Path) -> dict:
    fam = make(size)
    a, b = pair(fam)
    t0 = time.perf_counter()
    r = compare(a, b, work / f"s{size}", max_steps=4 * size + 16)
    if r["verdict"] != "distinguished":
        return {"size": size, "verdict": r["verdict"]}
    tr = minimize(a, b, r["trace"], work / f"s{size}" / "min")
    return {"size": size, "verdict": "distinguished", "trace": tr, "segments": segments(fam, tr),
            "secs": time.perf_counter() - t0}


def lift(make: Callable[[int], Family], pair: Callable[[Family], tuple[Cand, Cand]], sizes: tuple[int, int],
         targets: list[int], work: Path, slack: int = 3) -> dict:
    s1, s2 = sizes
    w1, w2 = small_witness(make, pair, s1, work), small_witness(make, pair, s2, work)
    out = {"sizes": sizes, "small": [{k: v for k, v in w.items() if k != "trace"} for w in (w1, w2)], "targets": []}
    if w1["verdict"] != "distinguished" or w2["verdict"] != "distinguished":
        out["status"] = "no small witness"
        return out
    g1, g2 = w1["segments"], w2["segments"]
    if [k for k, _ in g1] != [k for k, _ in g2]:
        out["status"] = "segment shapes differ"
        return out
    slopes = [(n2 - n1) / (s2 - s1) for (_, n1), (_, n2) in zip(g1, g2)]
    out["template"] = [{"inputs": dict(k), "length": f"{n1} + {sl:g}*(size-{s1})"} for (k, n1), sl in zip(g1, slopes)]
    for T in targets:
        fam = make(T)
        a, b = pair(fam)
        base = [(k, max(1, round(n1 + sl * (T - s1)))) for (k, n1), sl in zip(g1, slopes)]
        grow = [i for i, sl in enumerate(slopes) if sl]
        # Try the extrapolation first, then small corrections to the growing segments, all in one replay.
        variants = [base]
        for d in range(1, slack + 1):
            for sign in (1, -1):
                v = [(k, n + sign * d if i in grow else n) for i, (k, n) in enumerate(base)]
                if all(n >= 1 for _, n in v):
                    variants.append(v)
        traces = [expand(fam, v) for v in variants]
        t0 = time.perf_counter()
        outs = replay([a, b], traces, work / f"t{T}")
        secs = time.perf_counter() - t0
        hit = None
        for v, tr, o in zip(variants, traces, outs):
            d = first_divergence(o[0], o[1])
            if d is not None:
                hit = {"length": len(tr), "div_cycle": d + 1, "exact_extrapolation": v is base, "trace": tr}
                break
        out["targets"].append({"size": T, "verified": hit is not None, **(hit or {}), "replay_s": secs,
                               "variants_tried": len(variants)})
    out["status"] = "ok"
    return out
