"""E15 summary: combine VerilogEval's own verdicts (eval.json), the formal comparison with the reference
(formal.json), the waveform-consistency check (waveform_check.json) and the labels (annotations.json).
Writes results/e15/summary.json and prints the tables used in the paper."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "results" / "e15"


def main() -> None:
    ev = json.loads((ROOT / "eval.json").read_text())
    fo = json.loads((ROOT / "formal.json").read_text())
    ann = json.loads((ROOT / "annotations.json").read_text())["labels"]
    fails = [k for k, r in ev.items() if r["status"] != "pass"]
    missing = [k for k in fails if k not in ann]
    assert not missing, f"unlabeled failures: {missing}"
    by_model = {}
    for m in ("haiku", "sonnet"):
        keys = [k for k, r in ev.items() if r["model"] == m]
        f = [k for k in keys if ev[k]["status"] != "pass"]
        lab = Counter(ann[k][0] for k in f)
        by_model[m] = {"samples": len(keys), "pass": len(keys) - len(f), "fail": len(f), **lab,
                       "pass_rate": (len(keys) - len(f)) / len(keys),
                       "pass_rate_if_not_errors": (len(keys) - lab["error"]) / len(keys)}
    cats = Counter((ann[k][0], ann[k][1].replace(" (weak)", "")) for k in fails)
    probs = {}
    for k in fails:
        probs.setdefault(ev[k]["problem"], Counter())[ann[k][0]] += 1
    formal = Counter((ann[k][0], fo.get(k, {}).get("formal")) for k in fails)
    out = {"problems": len({r["problem"] for r in ev.values()}), "samples": len(ev), "failures": len(fails),
           "labels": dict(Counter(ann[k][0] for k in fails)), "by_model": by_model,
           "categories": {f"{a}: {b}" if b else a: n for (a, b), n in cats.items()},
           "failing_problems": len(probs),
           "problems_by_worst_label": dict(Counter(
               "error" if c["error"] else "benchmark_defect" if c["benchmark_defect"] else "defensible"
               for c in probs.values())),
           "label_vs_formal": {f"{a} / {b}": n for (a, b), n in formal.items()}}
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
