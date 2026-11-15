"""Second-engine confirmation for E5.

E5's PDR runs exported the strengthened product with Yosys's default memory mapping, which folds the rd_data
register into a registered read address that the invariant does not mention; "outputs equal AND I" is then not
one-step inductive and PDR must rediscover the missing relation (it stopped at depth 128). This script re-exports
with `memory -nordff` (the encoding the invariant names) and checks the same strengthened property with two
engines that share nothing with the Yosys SAT engine used by Houdini: ABC's PDR, and ABC's base case (bmc3) plus
one-step inductive case (ind). The folded-encoding run is kept in e5.json for comparison. A control pair
(conventional vs FULL_RW, depth 256) checks that the induction-based check rejects a non-equivalent pair.
Writes results/e5_confirm.json."""
import json
import subprocess
import time
from pathlib import Path

from clear.families import Cand, fifo, interpretations
from clear.product import check, fifo_templates, houdini

RES = Path(__file__).resolve().parent.parent / "results"
WORK = Path.home() / "clear-work"
e5 = json.loads((RES / "e5.json").read_text())
kept = list(e5["invariant"])


def abc(work: Path, cmd: str) -> dict:
    t0 = time.perf_counter()
    try:
        r = subprocess.run(["yosys-abc", "-c", f"read_aiger miter.aig; {cmd}"], cwd=work, capture_output=True,
                           text=True, timeout=3600)
        log = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        log = "TIMEOUT"
    return {"secs": time.perf_counter() - t0, "tail": log.strip().splitlines()[-2:]}


out = {"nordff": [], "control": None}
for D in (4, 8, 16, 32, 64, 128, 256, 512, 1024):
    fam = fifo(D)
    a, b = interpretations(fam)[0], Cand(fam, (("IMPL", 1),))
    ex = dict(fifo_templates(fam))
    inv = " && ".join(f"({ex[n]})" for n in kept)
    w = WORK / "e5c" / f"d{D}"
    t0 = time.perf_counter()
    r = check(a, b, w, inv=inv, pdr_timeout=900)
    row = {"depth": D, "pdr": r["verdict"], "pdr_total_s": time.perf_counter() - t0, "export_s": r["export_s"],
           "pdr_s": r["pdr"]["secs"], "abc_base": abc(w, "bmc3 -F 1"), "abc_ind": abc(w, "ind -F 1 -v")}
    out["nordff"].append(row)
    print({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items()}) for k, v in row.items()}, flush=True)
    (RES / "e5_confirm.json").write_text(json.dumps(out, indent=1))

fam = fifo(256)
a = interpretations(fam)[0]
b = Cand(fam, tuple((k, int(k == "FULL_RW")) for k in fam.axes))
tm = fifo_templates(fam)
h = houdini(a, b, tm, WORK / "e5c" / "ctl_sat256", start=[n in kept or n.startswith("out ") for n, _ in tm],
            timeout=3600)
ex = dict(tm)
w = WORK / "e5c" / "ctl256"
c = check(a, b, w, inv=" && ".join(f"({ex[n]})" for n in kept), pdr_timeout=900)
out["control"] = {"depth": 256, "sat_houdini_proves": h["proves_equivalence"], "sat_dropped": h["dropped"],
                  "sat_secs": h["secs"], "pdr": c["verdict"], "pdr_s": c["pdr"]["secs"], "abc_ind": abc(w, "ind -F 1 -v")}
print(out["control"], flush=True)
(RES / "e5_confirm.json").write_text(json.dumps(out, indent=1))
