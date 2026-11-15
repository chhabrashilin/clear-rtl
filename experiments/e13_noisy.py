"""E13 with wrong answers: identification over LLM-generated hypothesis spaces when the engineer answers wrongly
with probability eps (a wrong answer picks another shown option uniformly). Uses the answer tables stored by
experiments/e13_triage.py, so no solver or simulator runs here. Policies: elimination (the E3 loop) and the Bayesian
policy of Section 2.5 (eps_model = max(eps, 0.05), stop at posterior 0.95, budget 4*ceil(log2 k) + 2).

Per (spec, view, intent) the session is repeated 50 times. Outcomes: correct (the intent's class), wrong (another
class: a wrong design delivered), abstain ("none of these"), unresolved (Bayesian budget exhausted; no design
delivered). Uncovered intents (no class equals the intent) can only be correct by abstaining.
Writes results/e13_noisy.json."""
import json
import math
import random
import statistics as st
from pathlib import Path

from clear.noisy import bayes, hard

RES = Path(__file__).resolve().parent.parent / "results"
TRIALS = 50


def main() -> None:
    e13 = json.loads((RES / "e13.json").read_text())
    out = {}
    for name, d in e13["specs"].items():
        if not d["ambiguous"]:
            continue
        for view, t in d.get("answer_tables", {}).items():
            k, table, lengths = t["k"], t["table"], t["lengths"]
            if k < 2 or not table:
                continue
            for eps in (0.0, 0.1, 0.2):
                for pol in ("elimination", "bayes"):
                    rng = random.Random(2026)
                    res = {"correct": 0, "wrong": 0, "abstain": 0, "unresolved": 0, "questions": []}
                    for j, truth in enumerate(t["truth"]):
                        col = k + j
                        for _ in range(TRIALS):
                            if pol == "elimination":
                                r = hard(table, lengths, k, col, eps, rng)
                            else:
                                r = bayes(table, lengths, k, col, eps, max(eps, 0.05), 0.05,
                                          4 * math.ceil(math.log2(k)) + 2, rng)
                            res["questions"].append(r["questions"])
                            if r["status"] == "identified":
                                res["correct" if r["class"] == truth else "wrong"] += 1
                            elif r["status"] == "abstain":
                                res["correct" if truth is None else "abstain"] += 1
                            else:
                                res["unresolved"] += 1
                    nn = TRIALS * len(t["truth"])
                    agg = out.setdefault(view, {}).setdefault(f"{pol}@{eps}", {"n": 0, "correct": 0, "wrong": 0,
                                                                               "abstain": 0, "unresolved": 0,
                                                                               "q": []})
                    agg["n"] += nn
                    for key in ("correct", "wrong", "abstain", "unresolved"):
                        agg[key] += res[key]
                    agg["q"] += res["questions"]
    summary = {v: {p: {"correct": a["correct"] / a["n"], "wrong": a["wrong"] / a["n"],
                       "abstain": a["abstain"] / a["n"], "unresolved": a["unresolved"] / a["n"],
                       "questions_mean": st.mean(a["q"]), "sessions": a["n"]} for p, a in pols.items()}
               for v, pols in out.items()}
    (RES / "e13_noisy.json").write_text(json.dumps(summary, indent=1))
    for v, pols in summary.items():
        print(v)
        for p, a in pols.items():
            print(f"   {p:18s} correct {a['correct']:.2f} wrong {a['wrong']:.2f} abstain {a['abstain']:.2f} "
                  f"unresolved {a['unresolved']:.2f} q {a['questions_mean']:.1f} (n={a['sessions']})")


if __name__ == "__main__":
    main()
