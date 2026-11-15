"""E5 baseline: does ABC's own sequential-equivalence machinery prove the two FIFO encodings equivalent without
CLEAR-RTL's invariant templates? Runs on the plain miter (outputs only, no invariant):
  - `dprove`: ABC's sequential equivalence flow (signal correspondence, induction, and further engines);
  - `scorr` followed by `pdr`: van Eijk-style inductive signal correspondence, then PDR on what is left;
  - `ind -F k` for k = 2, 5, 10 (plain k-induction, the E1 baseline, here on ABC).
Writes results/e5_baselines.json."""
import json
import subprocess
import time
from pathlib import Path

from clear.families import Cand, fifo, interpretations
from clear.formal import export_aig

RES = Path(__file__).resolve().parent.parent / "results"
WORK = Path.home() / "clear-work" / "e5b"
LIMIT = 900


def abc(work: Path, cmd: str) -> dict:
    t0 = time.perf_counter()
    try:
        r = subprocess.run(["yosys-abc", "-c", f"read_aiger miter.aig; {cmd}"], cwd=work, capture_output=True,
                           text=True, timeout=LIMIT)
        log = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        log = "TIMEOUT"
    low = log.lower()
    if "networks are equivalent" in low or "property proved" in low or "unsat" in low.split("result")[-1][:40]:
        v = "proved"
    elif "networks are not equivalent" in low or "asserted" in low or "was asserted" in low:
        v = "refuted"
    elif log == "TIMEOUT":
        v = "timeout"
    else:
        v = "undecided"
    return {"verdict": v, "secs": time.perf_counter() - t0, "tail": log.strip().splitlines()[-3:]}


out = []
for D in (4, 16, 64, 256, 1024):
    fam = fifo(D)
    a, b = interpretations(fam)[0], Cand(fam, (("IMPL", 1),))
    w = WORK / f"d{D}"
    w.mkdir(parents=True, exist_ok=True)
    row = {"depth": D, "export_s": export_aig(a, b, w)}
    row["dprove"] = abc(w, f"dprove -T {LIMIT - 60}")
    row["scorr_pdr"] = abc(w, f"scorr; print_stats; pdr -T {LIMIT - 60}")
    for k in (2, 5, 10):
        row[f"ind{k}"] = abc(w, f"ind -F {k}")
    out.append(row)
    print(D, {k: (v["verdict"], round(v["secs"], 1)) for k, v in row.items() if isinstance(v, dict)}, flush=True)
    (RES / "e5_baselines.json").write_text(json.dumps(out, indent=1))
