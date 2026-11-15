"""Icarus Verilog helpers: trace replay, random-stimulus divergence search, trace minimization."""
from __future__ import annotations

import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .families import Cand, Family

Trace = list[dict[str, int]]


def _compile(fam: Family, cands: list[Cand], tb: str, work: Path) -> None:
    work.mkdir(parents=True, exist_ok=True)
    unique = {c.module: c.wrapper() for c in cands}
    (work / "cands.v").write_text("".join(unique.values()))
    (work / "tb.v").write_text(tb)
    r = subprocess.run(["iverilog", "-g2012", "-o", "tb.vvp", str(fam.core_file), "cands.v", "tb.v"],
                       cwd=work, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr)


def _run(work: Path, args: tuple[str, ...] = ()) -> list[str]:
    r = subprocess.run(["vvp", "-n", "tb.vvp", *args], cwd=work, capture_output=True, text=True, timeout=3600)
    return [ln[2:] for ln in r.stdout.splitlines() if ln.startswith("D ")]


def _build_and_run(fam: Family, cands: list[Cand], tb: str, work: Path) -> list[str]:
    _compile(fam, cands, tb, work)
    return _run(work)


def _decls(fam: Family, cands: list[Cand]) -> list[str]:
    lines = ["  reg clk = 0;"]
    lines += [f"  reg {'[%d:0] ' % (s.width - 1) if s.width > 1 else ''}{s.name};" for s in fam.inputs]
    for k, c in enumerate(cands):
        for s in fam.outputs:
            lines.append(f"  wire {'[%d:0] ' % (s.width - 1) if s.width > 1 else ''}o{k}_{s.name};")
        conns = [".clk(clk)"] + [f".{s.name}({s.name})" for s in fam.inputs]
        conns += [f".{s.name}(o{k}_{s.name})" for s in fam.outputs]
        lines.append(f"  {c.module} u{k} ({', '.join(conns)});")
    return lines


def _packed(fam: Family, k: int) -> str:
    return "{" + ", ".join(f"o{k}_{s.name}" for s in fam.outputs) + "}"


def pack_out_widths(fam: Family) -> list[tuple[str, int]]:
    return [(s.name, s.width) for s in fam.outputs]


def unpack_out(fam: Family, v: int) -> dict[str, int]:
    out, shift = {}, sum(s.width for s in fam.outputs)
    for s in fam.outputs:
        shift -= s.width
        out[s.name] = (v >> shift) & ((1 << s.width) - 1)
    return out


def replay(cands: list[Cand], traces: list[Trace], work: Path) -> list[list[list[int]]]:
    """outs[t][c][cycle] = packed observable outputs of candidate c on trace t (sampled before each edge).

    Every trace starts with a reset cycle and runs in its own simulator process, so state that reset does not
    clear (memories in imported IP) cannot leak from one trace into the next; this matches the formal model,
    which starts each check from power-up. Outputs are printed in binary and undefined bits read as 0, bit by
    bit, matching the two-valued formal model."""
    fam = cands[0].family
    widths = [s.width for s in fam.inputs]
    total = sum(widths)
    rows, spans = [], []
    for tr in traces:
        rows.append(1 << (total - 1))  # reset row: rst=1, other inputs 0
        start = len(rows)
        for cyc in tr:
            v = 0
            for s in fam.inputs:
                v = (v << s.width) | (cyc.get(s.name, 0) & ((1 << s.width) - 1))
            rows.append(v)
        spans.append((start, len(rows)))
    (work).mkdir(parents=True, exist_ok=True)
    (work / "stim.hex").write_text("\n".join(f"{r:x}" for r in rows) + "\n")
    lhs = "{" + ", ".join(s.name for s in fam.inputs) + "}"
    fmt = " ".join(["%b"] * len(cands))
    args = ", ".join(_packed(fam, k) for k in range(len(cands)))
    tb = "\n".join([
        "module tb;",
        *_decls(fam, cands),
        f"  reg [{total - 1}:0] tb_stim [0:{len(rows) - 1}];",
        "  integer tb_i, tb_first, tb_last;",
        "  initial begin",
        '    $readmemh("stim.hex", tb_stim);',
        '    if (!$value$plusargs("first=%d", tb_first)) tb_first = 0;',
        f'    if (!$value$plusargs("last=%d", tb_last)) tb_last = {len(rows)};',
        "    for (tb_i = tb_first; tb_i < tb_last; tb_i = tb_i + 1) begin",
        f"      {lhs} = tb_stim[tb_i];",
        "      #1;",
        f'      $display("D {fmt}", {args});',
        "      clk = 1; #1; clk = 0;",
        "    end",
        "    $finish;",
        "  end",
        "endmodule",
    ]) + "\n"
    _compile(fam, cands, tb, work)
    jobs = [(f"+first={s - 1}", f"+last={e}") for s, e in spans]
    with ThreadPoolExecutor(8) as ex:
        per = list(ex.map(lambda a: _run(work, a), jobs))
    unknown = str.maketrans("xXzZ", "0000")
    out = []
    for lines, (s, e) in zip(per, spans):
        if len(lines) != e - s + 1:
            raise RuntimeError(f"replay produced {len(lines)} rows for a trace of {e - s} cycles")
        vals = [[int(x.translate(unknown), 2) for x in ln.split()] for ln in lines[1:]]
        out.append([[v[c] for v in vals] for c in range(len(cands))])
    return out


def first_divergence(xs: list[int], ys: list[int]) -> int | None:
    for i, (x, y) in enumerate(zip(xs, ys)):
        if x != y:
            return i
    return None


def random_divergence(a: Cand, b: Cand, trials: int, length: int, seed: int, work: Path,
                      p_one: dict[str, float] | None = None) -> list[int]:
    """Simulation-clustering baseline: random stimulus from reset, `trials` runs of `length` cycles.
    Returns, per trial, the first cycle (1-based) where the observable outputs differ, or 0."""
    fam = a.family
    p_one = p_one or fam.p_one
    stim = []
    for s in fam.inputs:
        if s.name == "rst":
            continue
        if s.name in p_one:
            stim.append(f"        {s.name} = (($random(tb_seed) & 32'hffff) < {int(p_one[s.name] * 65536)});")
        else:
            stim.append(f"        {s.name} = $random(tb_seed);")
    zero = " ".join(f"{s.name} = 0;" for s in fam.inputs if s.name != "rst")
    tb = "\n".join([
        "module tb;",
        *_decls(fam, [a, b]),
        "  integer tb_seed, tb_t, tb_c, tb_first;",
        "  initial begin",
        f"    tb_seed = {seed};",
        f"    for (tb_t = 0; tb_t < {trials}; tb_t = tb_t + 1) begin",
        f"      rst = 1; {zero} #1; clk = 1; #1; clk = 0;",
        "      rst = 0; tb_first = 0;",
        f"      for (tb_c = 1; tb_c <= {length} && tb_first == 0; tb_c = tb_c + 1) begin",
        *stim,
        "        #1;",
        f"        if ({_packed(fam, 0)} !== {_packed(fam, 1)}) tb_first = tb_c;",
        "        clk = 1; #1; clk = 0;",
        "      end",
        '      $display("D %0d", tb_first);',
        "    end",
        "    $finish;",
        "  end",
        "endmodule",
    ]) + "\n"
    return [int(x) for x in _build_and_run(fam, [a, b], tb, work)]


def _nonzero(tr: Trace) -> int:
    return sum(1 for row in tr for v in row.values() if v)


def minimize(a: Cand, b: Cand, trace: Trace, work: Path) -> Trace:
    """Greedy counterexample shrinking: truncate after the first divergence and zero out inputs,
    keeping only changes that preserve a divergence no later than before. Makes questions short."""
    fam = a.family

    def divs(variants: list[Trace]) -> list[int | None]:
        outs = replay([a, b], variants, work)
        return [first_divergence(o[0], o[1]) for o in outs]

    d = divs([trace])[0]
    if d is None:
        raise RuntimeError(f"formal trace does not diverge in simulation: {a.module} vs {b.module}")
    cur = trace[: d + 1]
    if fam.canon:
        v = fam.canon(cur)
        dv = divs([v])[0]
        if dv is not None:
            cur = v[: dv + 1]
    while True:
        variants = []
        for c, row in enumerate(cur):
            for k, v in row.items():
                if v:
                    nv = [dict(r) for r in cur]
                    nv[c][k] = 0
                    variants.append(fam.canon(nv) if fam.canon else nv)
        if not variants:
            break
        best, best_cost = None, (len(cur) - 1, _nonzero(cur))
        for v, dv in zip(variants, divs(variants)):
            if dv is None:
                continue
            cost = (dv, _nonzero(v[: dv + 1]))
            if cost < best_cost:
                best, best_cost = v[: dv + 1], cost
        if best is None:
            break
        cur = best
    return cur
