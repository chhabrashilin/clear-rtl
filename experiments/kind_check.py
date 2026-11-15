"""Does plain k-induction (Yosys sat -tempinduct) prove the two FIFO implementations equivalent?
Used to justify PDR as the proof engine. Writes results/kind.json."""
import json
import subprocess
import time
from pathlib import Path

from clear.families import Cand, fifo, interpretations

RES = Path(__file__).resolve().parent.parent / "results"
work = Path.home() / "clear-work" / "kind"
work.mkdir(parents=True, exist_ok=True)
fam = fifo(4)
a, b = interpretations(fam)[0], Cand(fam, (("IMPL", 1),))
(work / "cands.v").write_text(a.wrapper() + b.wrapper())
max_steps, limit = 20, 300
(work / "kind.ys").write_text("\n".join([
    f"read_verilog -sv {fam.core_file}", "read_verilog -sv cands.v", "hierarchy -check", "proc", "flatten",
    "memory", "opt -fast -nodffe -nosdff", "dffunmap",
    f"miter -equiv -flatten {a.module} {b.module} miter", "hierarchy -top miter", "flatten",
    "opt -fast -nodffe -nosdff",
    f"sat -tempinduct -prove trigger 0 -set-init-zero -maxsteps {max_steps}",
]) + "\n")
t0 = time.perf_counter()
try:
    r = subprocess.run(["yosys", "-q", "-l", "kind.log", "kind.ys"], cwd=work, capture_output=True, text=True,
                       timeout=limit)
    log = (work / "kind.log").read_text()
    if "Induction step proven" in log or "SUCCESS" in log:
        status = "proved"
    elif "model found for base case" in log:
        status = "counterexample"
    else:
        status = f"not proved within {max_steps} steps"
except subprocess.TimeoutExpired:
    status = f"timeout after {limit} s"
out = {"pair": [a.module, b.module], "max_steps": max_steps, "status": status, "secs": time.perf_counter() - t0}
(RES / "kind.json").write_text(json.dumps(out, indent=1))
print(out)
