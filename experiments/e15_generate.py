"""E15 (Study A pilot) generation: samples for the 71 sequential problems of VerilogEval v2 spec-to-RTL
(NVlabs/verilog-eval, commit c498220d, MIT license). Each problem's prompt is used verbatim, with VerilogEval's system
message; Claude Haiku (2 samples) and Claude Sonnet (1 sample), headless and isolated as in E13.
Run on Windows after copying the dataset folder to results/e15/dataset (see experiments/e15_eval.py)."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from experiments.e13_generate import SANDBOX, extract  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent / "results" / "e15"
DATA = ROOT / "dataset"
SYSTEM = "You are a Verilog RTL designer that only writes code using correct Verilog syntax."
SUFFIX = ("\n\nEnclose your code with ```verilog and ```. Implement only the module TopModule described above and "
          "respond with the code only.")
PLAN = [("haiku", 0), ("haiku", 1), ("sonnet", 0)]


def claude(model: str, prompt: str) -> dict:
    SANDBOX.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    r = subprocess.run(["claude", "-p", prompt, "--model", model, "--system-prompt", SYSTEM, "--tools", "",
                        "--strict-mcp-config", "--output-format", "json"], cwd=SANDBOX, capture_output=True,
                       text=True, encoding="utf-8", timeout=900)
    j = json.loads(r.stdout)
    usage = j.get("modelUsage", {})
    main_id = max(usage, key=lambda k: usage[k].get("outputTokens", 0)) if usage else model
    return {"text": j.get("result", ""), "secs": time.time() - t0, "model_id": main_id, "error": j.get("is_error")}


def job(args) -> str:
    prob, model, k = args
    out = ROOT / "gen" / prob / f"{model}_{k}.json"
    if out.exists():
        return f"cached {prob} {model} {k}"
    prompt = (DATA / f"{prob}_prompt.txt").read_text(encoding="utf-8") + SUFFIX
    try:
        r = claude(model, prompt)
    except Exception as e:
        return f"FAILED {prob} {model} {k}: {e}"
    if r.get("error") or not r.get("text"):
        return f"FAILED {prob} {model} {k}: {r.get('error')}"
    r.update({"problem": prob, "model": model, "k": k, "code": extract(r["text"])})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(r, indent=1), encoding="utf-8")
    return f"{prob} {model} {k}: {len(r['code'])} chars, {r['secs']:.0f} s"


def main() -> None:
    probs = json.loads((ROOT / "problems.json").read_text())
    jobs = [(p, m, k) for p in probs for m, k in PLAN]
    with ThreadPoolExecutor(6) as ex:
        for msg in ex.map(job, jobs):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
