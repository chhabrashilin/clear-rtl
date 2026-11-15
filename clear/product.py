"""Product-machine checks that go beyond plain output equivalence.

Environment contracts. A real block sits inside a protocol: a FIFO user may promise never to write
when the FIFO is full. A divergence then counts only on input sequences that respect the contract,
and it must respect it for *both* readings shown in a question (the engineer must be able to say
the scenario is legal whichever reading is intended). Readings that differ only on illegal inputs
are equivalent for that environment, so their question is never asked.

Relational invariants. Proving two state encodings equivalent can need an invariant that relates
them (occupancy count = write pointer - read pointer). We prove "outputs equal AND I", which implies
"outputs equal". I is proposed (here by template enumeration filtered with Houdini; in the full system
also by an LLM) and is always checked, never trusted: a wrong proposal can cost time, not soundness.
"""
from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from .families import Cand, Family, _w
from .formal import _sh, bmc, pdr
from .sim import Trace, _build_and_run, _decls, _packed, first_divergence, replay, unpack_out

TRUE = "1'b1"

@dataclass(frozen=True)
class Env:
    """A per-cycle legality predicate over inputs and both readings' outputs.

    verilog: uses input names and A.<output> / B.<output>.
    python:  the same predicate over dicts i (inputs), a and b (outputs), used to audit witnesses.
    Idle inputs (all zero) must always be legal; contract-aware random simulation relies on it."""
    name: str
    verilog: str
    python: str

    def v(self, pa: str, pb: str) -> str:
        s = re.sub(r"\bA\.(\w+)", pa + r"\1", self.verilog)
        return re.sub(r"\bB\.(\w+)", pb + r"\1", s)

    def holds(self, i: dict, a: dict, b: dict) -> bool:
        return bool(eval(self.python, {}, {"i": i, "a": a, "b": b}))  # noqa: S307 (fixed, repo-local strings)


def fifo_contracts() -> dict[str, Env]:
    nw = ("!(wr_en && (A.full || B.full))", "not (i['wr_en'] and (a['full'] or b['full']))")
    nr = ("!(rd_en && (A.empty || B.empty))", "not (i['rd_en'] and (a['empty'] or b['empty']))")
    return {
        "no_write_when_full": Env("no_write_when_full", *nw),
        "no_read_when_empty": Env("no_read_when_empty", *nr),
        "both": Env("both", f"({nw[0]}) && ({nr[0]})", f"({nw[1]}) and ({nr[1]})"),
    }


def _product_v(a: Cand, b: Cand, env: Env | None, inv: str | None, debug: bool, cands: list[str] | None = None,
               mask: list[bool] | None = None) -> str:
    f = a.family
    ports = ["input clk"] + [f"input {_w(s)}{s.name}" for s in f.inputs] + ["output trigger"]
    sigs = list(f.outputs) + (list(f.debug) if debug else [])
    L = [f"module product ({', '.join(ports)});"]
    for p, c in (("a_", a), ("b_", b)):
        for s in sigs:
            L.append(f"  wire {_w(s)}{p}{s.name};")
        conns = [".clk(clk)"] + [f".{s.name}({s.name})" for s in f.inputs] + [f".{s.name}({p}{s.name})" for s in sigs]
        L.append(f"  {c.dbg_module if debug else c.module} u_{p[0]} ({', '.join(conns)});")
    L.append(f"  wire env_now = {env.v('a_', 'b_') if env else TRUE};")
    L.append("  reg env_bad = 1'b0;")
    L.append("  always @(posedge clk) if (!env_now) env_bad <= 1'b1;")
    L.append("  wire outs_eq = " + " && ".join(f"(a_{s.name} == b_{s.name})" for s in f.outputs) + ";")
    if cands is not None:  # Houdini: every candidate as one bit; ok = conjunction of the active ones
        L.append(f"  (* keep *) wire [{len(cands) - 1}:0] cvec;")
        for k, e in enumerate(cands):
            L.append(f"  assign cvec[{k}] = {_sub(e)};")
        act = [f"cvec[{k}]" for k, m in enumerate(mask) if m]
        L.append(f"  (* keep *) wire ok = {' && '.join(act) if act else TRUE};")
    L.append(f"  wire inv_ok = {_sub(inv) if inv else TRUE};")
    L.append("  assign trigger = !env_bad && env_now && !(outs_eq && inv_ok);")
    L.append("endmodule")
    return "\n".join(L) + "\n"


def _sub(expr: str) -> str:
    return re.sub(r"\bB\.(\w+)", r"b_\1", re.sub(r"\bA\.(\w+)", r"a_\1", expr))


def _write_sources(a: Cand, b: Cand, work: Path, debug: bool) -> None:
    work.mkdir(parents=True, exist_ok=True)
    for x in work.glob("*"):
        if x.is_file():
            x.unlink()
    mods = {}
    for c in (a, b):
        mods[c.dbg_module if debug else c.module] = c.wrapper(debug=debug)
    (work / "cands.v").write_text("".join(mods.values()))


def _export(a: Cand, work: Path, nordff: bool = False) -> float:
    # With an invariant, keep output registers as registers (memory -nordff): otherwise Yosys folds them into a
    # registered read address that the invariant does not mention, and "outputs equal AND I" stops being inductive.
    ys = [f"read_verilog -sv {a.family.core_file}", "read_verilog -sv cands.v", "read_verilog -sv product.v",
          "hierarchy -check -top product", "proc", "async2sync", "flatten", "memory -nordff" if nordff else "memory", "opt_clean",
          "dffunmap", "techmap",
          "setundef -zero -init -undriven", "abc -g AND", "opt_clean",
          "write_aiger -zinit -map miter.map miter.aig"]
    (work / "aig.ys").write_text("\n".join(ys) + "\n")
    t0 = time.perf_counter()
    log = _sh(["yosys", "-q", "aig.ys"], work, 900)
    if not (work / "miter.aig").exists():
        raise RuntimeError(f"AIG export failed:\n{log[-2000:]}")
    return time.perf_counter() - t0


def check(a: Cand, b: Cand, work: Path, env: Env | None = None, inv: str | None = None, max_steps: int = 80,
          pdr_timeout: int = 120, bmc_timeout: int = 300) -> dict:
    """Like formal.compare, on the product machine with an optional contract and invariant.

    Without an invariant: equivalent / distinguished (with a contract-respecting witness) / bounded_equal
    / unknown. With an invariant: proved (outputs equal AND I is invariant) / refuted (some trace breaks
    outputs-equal or I; the invariant may simply be wrong) / unknown."""
    debug = inv is not None
    _write_sources(a, b, work, debug)
    (work / "product.v").write_text(_product_v(a, b, env, inv, debug))
    export_s = _export(a, work, nordff=debug)
    p = pdr(work, pdr_timeout)
    out = {"a": a.module, "b": b.module, "env": env.name if env else None, "export_s": export_s, "pdr": p}
    if p["status"] == "proved":
        out["verdict"] = "proved" if debug else "equivalent"
        return out
    if debug:
        out["verdict"] = "refuted" if p["status"] == "cex" else "unknown"
        return out
    frames = p["frame"] + 2 if p["status"] == "cex" else max_steps
    r = bmc(a, work, frames, bmc_timeout)
    out["bmc"] = {k: v for k, v in r.items() if k != "trace"}
    if r["status"] == "cex":
        out["verdict"] = "distinguished"
        out["trace"] = r["trace"]
    else:
        out["verdict"] = "unknown" if r["status"] == "timeout" else "bounded_equal"
    return out


def audit_witness(a: Cand, b: Cand, trace: Trace, env: Env | None, work: Path) -> dict:
    """Cross-engine check of a product-machine witness: it must diverge in simulation, and every
    cycle up to the divergence must satisfy the contract for both readings."""
    fam = a.family
    outs = replay([a, b], [trace], work)[0]
    d = first_divergence(outs[0], outs[1])
    legal = True
    if d is not None and env is not None:
        for t in range(d + 1):
            if not env.holds(trace[t], unpack_out(fam, outs[0][t]), unpack_out(fam, outs[1][t])):
                legal = False
                break
    return {"div_cycle": None if d is None else d + 1, "legal": legal}


def random_divergence_env(a: Cand, b: Cand, env: Env, trials: int, length: int, seed: int, work: Path) -> list[int]:
    """Contract-respecting random simulation: draw inputs, and replace an illegal draw by idle inputs."""
    fam = a.family
    stim, zero = [], []
    for s in fam.inputs:
        if s.name == "rst":
            continue
        zero.append(f"{s.name} = 0;")
        if s.name in fam.p_one:
            stim.append(f"        {s.name} = (($random(seed) & 32'hffff) < {int(fam.p_one[s.name] * 65536)});")
        else:
            stim.append(f"        {s.name} = $random(seed);")
    tb = "\n".join([
        "module tb;",
        *_decls(fam, [a, b]),
        "  integer seed, t, c, first;",
        "  initial begin",
        f"    seed = {seed};",
        f"    for (t = 0; t < {trials}; t = t + 1) begin",
        f"      rst = 1; {' '.join(zero)} #1; clk = 1; #1; clk = 0;",
        "      rst = 0; first = 0;",
        f"      for (c = 1; c <= {length} && first == 0; c = c + 1) begin",
        *stim,
        "        #1;",
        f"        if (!({env.v('o0_', 'o1_')})) begin {' '.join(zero)} #1; end",
        f"        if ({_packed(fam, 0)} !== {_packed(fam, 1)}) first = c;",
        "        clk = 1; #1; clk = 0;",
        "      end",
        '      $display("D %0d", first);',
        "    end",
        "    $finish;",
        "  end",
        "endmodule",
    ]) + "\n"
    return [int(x) for x in _build_and_run(fam, [a, b], tb, work)]


# ---------------------------------------------------------------------------
# Houdini over template invariants

def fifo_templates(fam: Family) -> list[tuple[str, str]]:
    """Candidate relational invariants for two FIFO readings: every equality between same-width terms
    built from each side's verification view (count, pointers, pointer difference, low pointer bits,
    memory), plus equality of each observable output. Nothing here knows which encoding is which."""
    aw = fam.debug[0].width - 1
    wide, low = [], []
    for X in ("A", "B"):
        wide += [(f"{X}.count", f"{X}.dbg_count"), (f"{X}.wp", f"{X}.dbg_wp"), (f"{X}.rp", f"{X}.dbg_rp"),
                 (f"{X}.wp-{X}.rp", f"({X}.dbg_wp - {X}.dbg_rp)")]
        low += [(f"{X}.wp_lo", f"{X}.dbg_wp[{aw - 1}:0]"), (f"{X}.rp_lo", f"{X}.dbg_rp[{aw - 1}:0]")]
    cands = []
    for terms, width in ((wide, aw + 1), (low, aw)):
        for (n1, e1), (n2, e2) in combinations(terms, 2):
            cands.append((f"{n1} == {n2}", f"({e1}) == ({e2})"))
    cands.append(("A.mem == B.mem", "A.dbg_mem == B.dbg_mem"))
    for s in fam.outputs:
        cands.append((f"out {s.name}", f"A.{s.name} == B.{s.name}"))
    return cands


def houdini(a: Cand, b: Cand, cands: list[tuple[str, str]], work: Path, timeout: int = 900,
            start: list[bool] | None = None) -> dict:
    """Largest subset of the candidates that holds initially and is inductive (1-step), by Houdini:
    drop every candidate that fails, repeat until the conjunction is preserved by a transition.
    Engine: Yosys SAT. Returns the surviving candidates and whether every output equality survived
    (which proves the readings equivalent)."""
    names = [n for n, _ in cands]
    exprs = [e for _, e in cands]
    mask = list(start) if start is not None else [True] * len(cands)
    _write_sources(a, b, work, True)
    t0 = time.perf_counter()
    iters, dropped = 0, []

    def run(args: str) -> tuple[bool, dict[int, str]]:
        (work / "product.v").write_text(_product_v(a, b, None, None, True, exprs, mask))
        # -nordff: keep rd_data as a register instead of folding it into a registered read address,
        # so the state the templates talk about is the state the RTL declares.
        ys = [f"read_verilog -sv {a.family.core_file}", "read_verilog -sv cands.v", "read_verilog -sv product.v",
              "hierarchy -check -top product", "proc", "async2sync", "flatten", "memory -nordff", "opt_clean",
              f"sat {args} -show cvec"]
        (work / "h.ys").write_text("\n".join(ys) + "\n")
        r = subprocess.run(["yosys", "-l", "h.log", "h.ys"], cwd=work, capture_output=True, text=True,
                           timeout=max(10, timeout - (time.perf_counter() - t0)))
        log = (work / "h.log").read_text() if (work / "h.log").exists() else r.stdout
        if "SUCCESS!" in log:
            return True, {}
        if "FAIL!" not in log:
            raise RuntimeError(f"unexpected sat output:\n{log[-1500:]}")
        vals = {}
        for m in re.finditer(r"^\s*(\d+)\s+\\cvec\s+\S+\s+\S+\s+([01x]+)\s*$", log, re.M):
            vals[int(m.group(1))] = m.group(2)
        return False, vals

    # Base case: the all-zero initial state (any inputs in the first cycle).
    while True:
        iters += 1
        ok, vals = run("-seq 1 -set-init-zero -prove ok 1")
        if ok:
            break
        bits = vals[1][::-1]
        for k in range(len(cands)):
            if mask[k] and bits[k] != "1":
                mask[k] = False
                dropped.append((names[k], "initial"))
    # Inductive step: from any state where the active candidates hold, they hold after one step.
    while True:
        iters += 1
        ok, vals = run("-seq 2 -set-at 1 ok 1 -prove ok 1 -prove-skip 1")
        if ok:
            break
        bits = vals[2][::-1]
        hit = False
        for k in range(len(cands)):
            if mask[k] and bits[k] != "1":
                mask[k] = False
                hit = True
                dropped.append((names[k], "step"))
        if not hit:
            raise RuntimeError("Houdini made no progress")
    outs = [k for k, n in enumerate(names) if n.startswith("out ")]
    return {"kept": [names[k] for k in range(len(cands)) if mask[k]], "mask": mask, "dropped": dropped,
            "iterations": iters, "secs": time.perf_counter() - t0,
            "proves_equivalence": all(mask[k] for k in outs)}
