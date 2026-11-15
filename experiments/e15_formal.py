"""E15: is each benchmark failure a behavioral difference at all?

For every failing sample, prove or refute equivalence with the reference under synchronous two-valued semantics
(PDR, then BMC), the same formal flow as the rest of the pilot. Both designs start from power-up with their own reset
forced in the first cycle (active-high `reset`/`areset` or active-low `resetn`; designs without a reset start from
the all-zero state), and outputs are hidden during that cycle. An "equivalent" verdict means the official testbench
failed the sample for a reason that is not a cycle-level behavioral difference from reset: an initial value, X
handling, or a race between the testbench's stimulus and the clock edge. Writes results/e15/formal.json."""
import json
import re
import subprocess
from pathlib import Path

from clear.families import Cand, Family, Sig
from clear.formal import compare

ROOT = Path(__file__).resolve().parent.parent / "results" / "e15"
DATA = ROOT / "dataset"
WORK = Path.home() / "clear-work" / "e15f"


def ports(ref: str, work: Path) -> list[tuple[str, str, int]]:
    work.mkdir(parents=True, exist_ok=True)
    (work / "ref.sv").write_text(ref)
    subprocess.run(["yosys", "-q", "-p", "read_verilog -sv ref.sv; hierarchy -top RefModule; proc; write_json p.json"],
                   cwd=work, capture_output=True, text=True, timeout=120)
    p = json.loads((work / "p.json").read_text())["modules"]["RefModule"]["ports"]
    return [(n, v["direction"], len(v["bits"])) for n, v in p.items()]


def main() -> None:
    ev = json.loads((ROOT / "eval.json").read_text())
    out = {}
    for key, r in ev.items():
        if r["status"] == "pass":
            continue
        prob, tag = key.split("/")
        w = WORK / prob / tag
        ref = (DATA / f"{prob}_ref.sv").read_text()
        code = json.loads((ROOT / "gen" / prob / f"{tag}.json").read_text(encoding="utf-8"))["code"]
        try:
            pts = ports(ref, w)
        except Exception:  # e.g. Yosys rejects a latch inferred in the reference's always_comb
            out[key] = {"problem": prob, "model": r["model"], "testbench": r["status"],
                        "formal": "reference not analyzable by Yosys", "bmc_witness_length": None, "reset": None}
            print(key, "reference not analyzable", flush=True)
            continue
        ins = [(n, wd) for n, d, wd in pts if d == "input" and n != "clk"]
        outs = [(n, wd) for n, d, wd in pts if d == "output"]
        rst = next((n for n, _ in ins if n in ("reset", "areset", "resetn", "aresetn")), None)
        active_low = bool(rst and rst.endswith("n"))
        decl = ", ".join(["input clk"] + [f"input {'[%d:0] ' % (x - 1) if x > 1 else ''}{n}" for n, x in ins] +
                         [f"output {'[%d:0] ' % (x - 1) if x > 1 else ''}{n}" for n, x in outs])
        body = ["  reg started = 1'b0;", "  always @(posedge clk) started <= 1'b1;"]
        if rst:
            body.append(f"  wire rst_f = {'started & ' + rst if active_low else rst + ' | !started'};")
        for n, x in outs:
            body.append(f"  wire {'[%d:0] ' % (x - 1) if x > 1 else ''}{n}_i;")
        conns = ", ".join([".clk(clk)"] + [f".{n}({'rst_f' if n == rst else n})" for n, _ in ins] +
                          [f".{n}({n}_i)" for n, _ in outs])
        body.append(f"  generate if (SEL == 0) begin : r ref_m u ({conns}); end else begin : s dut_m u ({conns}); end"
                    " endgenerate")
        body += [f"  assign {n} = started ? {n}_i : {x}'d0;" for n, x in outs]
        core = (re.sub(r"\bRefModule\b", "ref_m", ref) + "\n" + re.sub(r"\bTopModule\b", "dut_m", code) + "\n" +
                f"module e15_core #(parameter SEL = 0) ({decl});\n" + "\n".join(body) + "\nendmodule\n")
        (w / "core.v").write_text(core)
        fam = Family(name="e15", spec="", core_file=w / "core.v", core_module="e15_core",
                     inputs=[Sig(n, x) for n, x in ins], outputs=[Sig(n, x) for n, x in outs], fixed={},
                     axes={"SEL": "dut"}, p_one={})
        try:
            res = compare(Cand(fam, (("SEL", 0),)), Cand(fam, (("SEL", 1),)), w / "cmp", max_steps=40,
                          pdr_timeout=120)
            verdict = res["verdict"]
            first = len(res["trace"]) if res.get("trace") else None
        except Exception as e:
            verdict, first = f"error: {str(e)[:120]}", None
        out[key] = {"problem": prob, "model": r["model"], "testbench": r["status"], "formal": verdict,
                    "bmc_witness_length": first, "reset": rst}
        print(key, verdict, first, flush=True)
    (ROOT / "formal.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
