"""ABC induction on the E5 miters, both encodings.

ABC's `-F` counts timeframes, so the inductive step of 1-induction is `ind -F 2` (`ind -F 1` checks zero transitions
and can only return UNDECIDED; e5_confirm.py used it by mistake). The base case is `bmc3 -F 2`. This script reruns both
on the AIGs already written by e5 (default Yosys memory mapping, rd_data folded into a registered read address) and by
e5_confirm (memory -nordff, the encoding the invariant names), plus the FULL_RW control miters. It adds keys to
results/e5_confirm.json and does not touch the PDR numbers."""
import json
import re
import subprocess
import time
from pathlib import Path

RES = Path(__file__).resolve().parent.parent / "results"
WORK = Path.home() / "clear-work"
DEPTHS = (4, 8, 16, 32, 64, 128, 256, 512, 1024)


def abc(aig: Path, cmd: str, timeout: int = 3600) -> dict:
    if not aig.exists():
        return {"verdict": "missing"}
    t0 = time.perf_counter()
    try:
        r = subprocess.run(["yosys-abc", "-c", f"read_aiger {aig.name}; print_stats; {cmd}"], cwd=aig.parent,
                           capture_output=True, text=True, timeout=timeout)
        log = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        log = "TIMEOUT"
    secs = time.perf_counter() - t0
    if "Networks are equivalent" in log:
        v = "inductive"
    elif "UNDECIDED" in log:
        v = "not_inductive"
    elif "No output asserted" in log:
        v = "base_holds"
    elif "asserted" in log.lower() or "was asserted" in log:
        v = "base_fails"
    elif log == "TIMEOUT":
        v = "timeout"
    else:
        v = "other"
    m = re.search(r"lat\s*=\s*(\d+).*?and\s*=\s*(\d+)", log)
    return {"verdict": v, "secs": secs, "latches": int(m.group(1)) if m else None,
            "ands": int(m.group(2)) if m else None, "tail": log.strip().splitlines()[-1:]}


def both(aig: Path) -> dict:
    return {"base": abc(aig, "bmc3 -F 2"), "step": abc(aig, "ind -F 2")}


conf = json.loads((RES / "e5_confirm.json").read_text())
conf["abc_note"] = "ind -F 2 is the inductive step of 1-induction; bmc3 -F 2 the base case."
conf["abc"] = {"nordff": [], "folded": [], "controls": []}
for D in DEPTHS:
    for enc, path in (("nordff", WORK / "e5c" / f"d{D}" / "miter.aig"), ("folded", WORK / "e5" / f"pdr{D}" / "miter.aig")):
        row = {"depth": D, **both(path)}
        conf["abc"][enc].append(row)
        print(enc, D, row["base"]["verdict"], row["step"]["verdict"], f"{row['step'].get('secs', 0):.2f}s",
              row["step"].get("latches"), flush=True)
        (RES / "e5_confirm.json").write_text(json.dumps(conf, indent=1))
for name, path in (("full_rw_d4_folded", WORK / "e5" / "ctl4"), ("full_rw_d64_folded", WORK / "e5" / "ctl64"),
                   ("full_rw_d1024_folded", WORK / "e5" / "ctl1024"), ("full_rw_d256_nordff", WORK / "e5c" / "ctl256")):
    row = {"name": name, **both(path / "miter.aig")}
    conf["abc"]["controls"].append(row)
    print(name, row["base"]["verdict"], row["step"]["verdict"], flush=True)
    (RES / "e5_confirm.json").write_text(json.dumps(conf, indent=1))
