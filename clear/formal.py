"""Formal distinguishability between two candidate readings.

A miter compares the observable outputs of two candidates driven by the same inputs from the
reset (all-zero) state. Yosys builds the miter and exports an AIG; ABC checks it. The verdict is:

  equivalent     PDR (IC3) proved the miter output is never 1: no input sequence tells them apart.
  distinguished  BMC (ABC bmc3, frames in increasing order) found a shortest separating trace.
  bounded_equal  no separating trace within the frame bound and no unbounded proof.
  unknown        both engines ran out of time.

Note: do not pass -ignore_gold_x to `miter`. Once undefined values become constants (setundef, or
two-valued SAT) its mask degenerates to "ignore every bit where gold is 0", which hides divergences
and can turn a real difference into a false proof.
"""
from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path

from .families import Cand


def _sh(cmd: list[str], cwd: Path, timeout: float) -> str:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr


def export_aig(a: Cand, b: Cand, work: Path, powerup_any: bool = False) -> float:
    """Write the two readings' miter as an AIG. By default every register starts at zero. With powerup_any=True,
    registers without an explicit initial value start unconstrained (write_aiger -zinit adds an input for each); this
    models arbitrary power-up contents and is only meaningful when the family forces a reset in the first cycle,
    which then sets every register that has a reset."""
    if powerup_any and not a.family.reset_init:
        raise ValueError("powerup_any needs a family with reset_init=True")
    (work / "cands.v").write_text(a.wrapper() + b.wrapper())
    ys = [
        f"read_verilog -sv {a.family.core_file}",
        "read_verilog -sv cands.v",
        "hierarchy -check",
        "proc",
        "async2sync",  # imported IP (OpenTitan) uses asynchronous reset; a no-op for the pilot's own cores
        "flatten",
        "memory",
        "opt_clean",
        f"miter -equiv -flatten {a.module} {b.module} miter",
        "hierarchy -top miter",
        "flatten",
        "opt_clean",
        "dffunmap",
        "techmap",
        "setundef -zero -undriven" if powerup_any else "setundef -zero -init -undriven",
        "abc -g AND",
        "opt_clean",
        "write_aiger -zinit -map miter.map miter.aig",
    ]
    (work / "aig.ys").write_text("\n".join(ys) + "\n")
    t0 = time.perf_counter()
    log = _sh(["yosys", "-q", "aig.ys"], work, 300)
    if not (work / "miter.aig").exists():
        raise RuntimeError(f"AIG export failed:\n{log[-2000:]}")
    return time.perf_counter() - t0


def pdr(work: Path, timeout: int) -> dict:
    """Unbounded check with ABC's PDR. Returns status proved / cex (with frame) / unknown."""
    t0 = time.perf_counter()
    try:
        log = _sh(["yosys-abc", "-c", f"read_aiger miter.aig; print_stats; pdr -T {timeout}"], work, timeout + 30)
    except subprocess.TimeoutExpired:
        log = ""
    secs = time.perf_counter() - t0
    if "Property proved" in log:
        return {"status": "proved", "secs": secs}
    # A miter that synthesis reduced to a constant has no latches and no gates; PDR then reports UNDECIDED for a
    # property that can never fail (a constant-true output would have been asserted in frame 0 instead).
    if re.search(r"lat\s*=\s*0\s+and\s*=\s*0\b", log) and "asserted" not in log and "UNDECIDED" in log:
        return {"status": "proved", "secs": secs, "note": "constant miter"}
    m = re.search(r"asserted in frame (\d+)", log)
    if m:
        return {"status": "cex", "frame": int(m.group(1)), "secs": secs}
    return {"status": "unknown", "secs": secs}


def _input_map(work: Path) -> dict[int, tuple[str, int]]:
    """AIGER input index -> (signal name without the miter's in_ prefix, bit)."""
    m = {}
    for line in (work / "miter.map").read_text().splitlines():
        parts = line.split()
        if parts and parts[0] == "input":
            name = parts[3].lstrip("\\")
            m[int(parts[1])] = (name[3:] if name.startswith("in_") else name, int(parts[2]))
    return m


def bmc(a: Cand, work: Path, frames: int, timeout: int = 600) -> dict:
    """Shortest separating trace by ABC bmc3, which unrolls frames in increasing order."""
    cex = work / "cex.txt"
    cex.unlink(missing_ok=True)
    t0 = time.perf_counter()
    log = _sh(["yosys-abc", "-c", f"read_aiger miter.aig; bmc3 -F {frames} -T {timeout}; write_cex -n cex.txt"],
              work, timeout + 30)
    secs = time.perf_counter() - t0
    m = re.search(r"asserted in frame (\d+)", log)
    if not m or not cex.exists():
        # Running out of time is not evidence of equivalence: report it separately from a completed bound.
        timed_out = secs >= timeout - 2 or "timeout" in log.lower()
        return {"status": "timeout" if timed_out else "none", "bound": frames, "secs": secs}
    imap = _input_map(work)
    names = [s.name for s in a.family.inputs]
    length = int(m.group(1)) + 1
    trace = [{n: 0 for n in names} for _ in range(length)]
    for line in cex.read_text().splitlines():
        mm = re.fullmatch(r"pi(\d+)@(\d+)=([01])", line.strip())
        if not mm:
            continue
        idx, frame, val = int(mm.group(1)), int(mm.group(2)), int(mm.group(3))
        name, bit = imap[idx]
        if name in trace[0] and frame < length and val:
            trace[frame][name] |= 1 << bit
    if a.family.reset_init:
        # Frame 0 is the forced reset cycle (see Family.reset_init); simulation adds its own reset row.
        trace, length = trace[1:], length - 1
    return {"status": "cex", "trace": trace, "length": length, "secs": secs}


def compare_per_output(a: Cand, b: Cand, work: Path, max_steps: int = 80, pdr_timeout: int = 120,
                       bmc_timeout: int = 600, stop_at_first: bool = False) -> dict:
    """Check each observable output in its own miter. Two readings are equivalent iff every output is,
    so this is sound and complete, and each miter keeps only that output's cone of influence.
    Narrow outputs go first; with stop_at_first the first witness ends the check (still a sound
    'distinguished', though another output might have a shorter witness)."""
    per = {}
    for s in sorted(a.family.outputs, key=lambda s: s.width):
        pa, pb = Cand(a.family, a.params, f"only_{s.name}"), Cand(b.family, b.params, f"only_{s.name}")
        per[s.name] = compare(pa, pb, work / s.name, max_steps, pdr_timeout, bmc_timeout)
        if stop_at_first and per[s.name]["verdict"] == "distinguished":
            break
    secs = sum(r.get("export_s", 0) + r["pdr"]["secs"] + r.get("bmc", {}).get("secs", 0) for r in per.values())
    verdicts = {k: r["verdict"] for k, r in per.items()}
    wit = [r for r in per.values() if r["verdict"] == "distinguished"]
    if wit:
        best = min(wit, key=lambda r: len(r["trace"]))
        return {"verdict": "distinguished", "trace": best["trace"], "per_output": verdicts, "secs": secs}
    if all(v == "equivalent" for v in verdicts.values()):
        verdict = "equivalent"
    else:
        verdict = "unknown" if "unknown" in verdicts.values() else "bounded_equal"
    return {"verdict": verdict, "per_output": verdicts, "secs": secs}


def compare(a: Cand, b: Cand, work: Path, max_steps: int = 80, pdr_timeout: int = 120,
            bmc_timeout: int = 600) -> dict:
    if a.module == b.module:
        return {"a": a.module, "b": b.module, "pdr": {"status": "identical", "secs": 0.0}, "verdict": "equivalent"}
    work.mkdir(parents=True, exist_ok=True)
    for f in work.glob("*"):
        if f.is_file():
            f.unlink()
    export_s = export_aig(a, b, work)
    p = pdr(work, pdr_timeout)
    out = {"a": a.module, "b": b.module, "export_s": export_s, "pdr": p}
    if p["status"] == "proved":
        out["verdict"] = "equivalent"
        return out
    # A PDR counterexample at frame k bounds the shortest trace, so BMC need not search past it.
    frames = p["frame"] + 2 if p["status"] == "cex" else max_steps
    r = bmc(a, work, frames, bmc_timeout)
    out["bmc"] = {k: v for k, v in r.items() if k != "trace"}
    if r["status"] == "cex":
        out["verdict"] = "distinguished"
        out["trace"] = r["trace"]
    else:
        out["verdict"] = "unknown" if r["status"] == "timeout" else "bounded_equal"
    return out


def prove_any_powerup(a: Cand, b: Cand, work: Path, timeout: int = 120) -> dict:
    """PDR on the miter with unconstrained power-up values for every register that reset does not set. A proof here
    holds for any power-up contents of non-reset state (memories); a counterexample means the readings differ only
    when such state starts non-zero (the zero-initialized model would call them equal)."""
    work.mkdir(parents=True, exist_ok=True)
    for f in work.glob("*"):
        if f.is_file():
            f.unlink()
    export_aig(a, b, work, powerup_any=True)
    return pdr(work, timeout)
