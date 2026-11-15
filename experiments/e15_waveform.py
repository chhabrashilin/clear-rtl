"""E15: is a failing sample consistent with the waveform printed in its prompt?

VerilogEval's "read the simulation waveforms" problems specify behavior by a finite table. A table cannot pin down a
circuit outside the rows it shows, and it does not say whether an input listed at a clock-edge time changes just
before that edge or just after it. This script replays the table on a design under both conventions and reports
whether every non-X output in the table is reproduced. Used for the reference (sanity) and for failing samples.
Run in the WSL `eda` env (Icarus 12)."""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "results" / "e15"
DATA = ROOT / "dataset"
WORK = Path.home() / "clear-work" / "e15w"
IV12 = Path.home() / "micromamba" / "envs" / "iv12" / "bin"


def table(prompt: str):
    lines = [ln.strip() for ln in prompt.splitlines()]
    h = next(i for i, ln in enumerate(lines) if re.match(r"^time\s", ln))
    cols = lines[h].split()
    rows = []
    for ln in lines[h + 1:]:
        if not re.match(r"^\d+ns\s", ln):
            if rows:
                break
            continue
        v = ln.split()
        rows.append({c: x for c, x in zip(cols, v)})
    return cols, rows


def ports(prompt: str):
    ins, outs = {}, {}
    for m in re.finditer(r"-\s+(input|output)\s+(\w+)\s*(?:\((\d+) bits\))?", prompt):
        (ins if m.group(1) == "input" else outs)[m.group(2)] = int(m.group(3) or 1)
    return ins, outs


def check(prob: str, code: str, tag: str, convention: str) -> dict:
    prompt = (DATA / f"{prob}_prompt.txt").read_text()
    cols, rows = table(prompt)
    ins, outs = ports(prompt)
    w = WORK / prob / f"{tag}_{convention}"
    w.mkdir(parents=True, exist_ok=True)
    (w / "dut.sv").write_text(code)
    decl = [f"  reg {'[%d:0] ' % (n - 1) if n > 1 else ''}{p};" for p, n in ins.items()]
    decl += [f"  wire {'[%d:0] ' % (n - 1) if n > 1 else ''}{p};" for p, n in outs.items()]
    conn = ", ".join(f".{p}({p})" for p in list(ins) + list(outs))
    body, prev_t = [], 0
    for r in rows:
        t = int(r["time"][:-2])
        body.append(f"    #{t - prev_t};")
        prev_t = t
        assigns = [f"{p} = {_lit(r[p], ins[p])};" for p in ins if p in r and p != "clk"]
        clk = f"clk = {r['clk']};" if "clk" in r and "clk" in ins else ""
        # before: inputs change, then the clock moves; after: the clock moves first, inputs change after the edge
        body.append("    " + (" ".join(assigns) + " #0 " + clk if convention == "before" else clk + " #0 " + " ".join(assigns)))
        body.append("    #1;")
        prev_t += 1
        for p in outs:
            if p in r and "x" not in r[p].lower():
                body.append(f'    if ({p} !== {_lit(r[p], outs[p])}) $display("MISMATCH {r["time"]} {p}");')
    tb = ["module tbw;", *decl, f"  TopModule dut ({conn});", "  initial begin", *body, '    $display("DONE");',
          "    $finish;", "  end", "endmodule"]
    (w / "tb.sv").write_text("\n".join(tb) + "\n")
    c = subprocess.run([str(IV12 / "iverilog"), "-g2012", "-s", "tbw", "-o", "t.vvp", "dut.sv", "tb.sv"], cwd=w,
                       capture_output=True, text=True)
    if c.returncode:
        return {"status": "compile_error", "log": c.stderr[:200]}
    r = subprocess.run([str(IV12 / "vvp"), "-n", "t.vvp"], cwd=w, capture_output=True, text=True, timeout=30)
    mism = [ln for ln in r.stdout.splitlines() if ln.startswith("MISMATCH")]
    return {"status": "consistent" if not mism and "DONE" in r.stdout else "inconsistent", "mismatches": mism[:5]}


def _lit(v: str, width: int) -> str:
    v = v.lower()
    if re.fullmatch(r"[01]+", v) and width > 1 and len(v) == width:
        return f"{width}'b{v}"
    if re.fullmatch(r"[0-9a-f]+", v) and width > 1:
        return f"{width}'h{v}"
    if v == "x":
        return f"{width}'bx" if width > 1 else "1'bx"
    return v


def main() -> None:
    ev = json.loads((ROOT / "eval.json").read_text())
    probs = sorted({r["problem"] for r in ev.values()
                    if "simulation waveforms" in (DATA / f"{r['problem']}_prompt.txt").read_text()})
    out = {}
    for p in probs:
        ref = (DATA / f"{p}_ref.sv").read_text().replace("RefModule", "TopModule")
        res = {"ref": {c: check(p, ref, "ref", c) for c in ("before", "after")}}
        for key, r in ev.items():
            if r["problem"] == p and r["status"] != "pass":
                code = json.loads((ROOT / "gen" / p / (key.split("/")[1] + ".json")).read_text(encoding="utf-8"))["code"]
                res[key] = {c: check(p, code, key.split("/")[1], c) for c in ("before", "after")}
        out[p] = res
        print(p, {k: {c: v[c]["status"] for c in v} for k, v in res.items()}, flush=True)
    (ROOT / "waveform_check.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
