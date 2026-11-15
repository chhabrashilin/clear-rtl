"""E15 (Study A pilot) evaluation: score every sample with VerilogEval's own testbench (Icarus Verilog, exactly as the
benchmark does) and collect the failures for annotation. Run in the WSL `eda` env after experiments/e15_generate.py.
Writes results/e15/eval.json and results/e15/failures.md (prompt, reference, sample and testbench hints per failure)."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "results" / "e15"
DATA = ROOT / "dataset"
WORK = Path.home() / "clear-work" / "e15"
# VerilogEval v2 requires Icarus Verilog 12 (its README: "iverilog v13 is not supported"); tools/install_iv12.sh
IV12 = Path.home() / "micromamba" / "envs" / "iv12" / "bin"


def run(prob: str, code: str, work: Path) -> dict:
    work.mkdir(parents=True, exist_ok=True)
    (work / "dut.sv").write_text(code)
    # Same command, file order and timeout as VerilogEval's Makefile: sample, test, reference; 30 s.
    files = ["dut.sv", str(DATA / f"{prob}_test.sv"), str(DATA / f"{prob}_ref.sv")]
    c = subprocess.run([str(IV12 / "iverilog"), "-Wall", "-Winfloop", "-Wno-timescale", "-g2012", "-s", "tb", "-o",
                        "t.vvp", *files],
                       cwd=work, capture_output=True, text=True, timeout=120)
    if c.returncode:
        return {"status": "compile_error", "log": c.stderr.strip().splitlines()[:3]}
    try:
        r = subprocess.run([str(IV12 / "vvp"), "-n", "t.vvp"], cwd=work, capture_output=True, text=True, timeout=30)
        log = r.stdout
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    m = re.search(r"Mismatches: (\d+) in (\d+) samples", log)
    if not m:
        return {"status": "no_result", "log": log.strip().splitlines()[-3:]}
    hints = [ln for ln in log.splitlines() if ln.startswith("Hint: Output")]
    return {"status": "pass" if m.group(1) == "0" else "fail", "mismatches": int(m.group(1)),
            "samples": int(m.group(2)), "hints": hints}


def main() -> None:
    probs = json.loads((ROOT / "problems.json").read_text())
    res = {}
    for p in probs:
        for f in sorted((ROOT / "gen" / p).glob("*.json")):
            j = json.loads(f.read_text(encoding="utf-8"))
            r = run(p, j["code"], WORK / p / f.stem) if j["code"].strip() else {"status": "no_code"}
            res[f"{p}/{f.stem}"] = {"problem": p, "model": j["model"], "model_id": j.get("model_id"), **r}
    (ROOT / "eval.json").write_text(json.dumps(res, indent=1))
    from collections import Counter
    print(Counter(r["status"] for r in res.values()))
    print({m: Counter(r["status"] for r in res.values() if r["model"] == m) for m in ("haiku", "sonnet")})
    md = ["# E15 failures to annotate", ""]
    for key, r in res.items():
        if r["status"] in ("pass",):
            continue
        p = r["problem"]
        code = json.loads((ROOT / "gen" / p / (key.split("/")[1] + ".json")).read_text(encoding="utf-8"))["code"]
        md += [f"## {key} ({r['status']})", "", "Hints: " + "; ".join(r.get("hints", r.get("log", []))), "",
               "<details><summary>prompt</summary>", "", "```", (DATA / f"{p}_prompt.txt").read_text().strip(), "```",
               "", "</details>", "", "Reference:", "", "```verilog", (DATA / f"{p}_ref.sv").read_text().strip(), "```",
               "", "Sample:", "", "```verilog", code.strip(), "```", ""]
    (ROOT / "failures.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
