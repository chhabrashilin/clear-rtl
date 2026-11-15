"""E13 pooled statistics: per-intent outcomes for every method, pooled over the ambiguous specifications, with
95% confidence intervals from a cluster bootstrap over specifications (intents within one specification are not
independent). Writes results/e13_stats.json and prints a markdown table.

Per intent, a method scores 1 if it ends with a design proved equivalent to the intent. A method that abstains when
no candidate is equivalent to the intent scores 1 on the "correct outcome" metric and 0 on "correct design". The
"wrong design" rate counts deliveries of a design that is not the intent; baselines always deliver one (consensus
defers only when the two families share no class)."""
import json
import random
import statistics as st
from pathlib import Path

RES = Path(__file__).resolve().parent.parent / "results"


def per_intent(e13: dict) -> dict[str, dict[str, list[dict]]]:
    """method -> spec -> list of {design, outcome, wrong} per distinct intent."""
    out: dict[str, dict[str, list[dict]]] = {}
    for name, d in e13["specs"].items():
        if not d["ambiguous"]:
            continue
        samples = [s for s in d["items"] if s["tag"] == "sample"]
        cls = dict(zip(d["valid_ids"], d["class_of_valid"]))
        kinds = sorted(set(d["intent_kind"]))
        truth = {}
        for j, k in enumerate(d["intent_kind"]):
            truth.setdefault(k, d["intent_class"][j])
        # single sample: expected value over the samples
        rows = []
        for k in kinds:
            p = sum(1 for s in samples if truth[k] is not None and cls.get(s["id"]) == truth[k]) / len(samples)
            rows.append({"design": p, "outcome": p, "wrong": 1 - p})
        out.setdefault("single sample", {})[name] = rows
        from collections import Counter
        c = Counter(cls[s["id"]] for s in samples if s["id"] in cls)
        top = max(c.values()) if c else 0
        win = [x for x, v in c.items() if v == top]
        out.setdefault("majority vote", {})[name] = [
            {"design": sum(truth[k] == w for w in win) / len(win), "outcome": sum(truth[k] == w for w in win) / len(win),
             "wrong": 1 - sum(truth[k] == w for w in win) / len(win)} for k in kinds]
        fams = {s["family"] for s in samples}
        fam_of, n_of = {}, Counter()
        for s in samples:
            if s["id"] in cls:
                fam_of.setdefault(cls[s["id"]], set()).add(s["family"])
                n_of[cls[s["id"]]] += 1
        agreed = [x for x, f in fam_of.items() if f == fams]
        if agreed:
            t = max(n_of[x] for x in agreed)
            cons = [x for x in agreed if n_of[x] == t]
            rows = [{"design": sum(truth[k] == w for w in cons) / len(cons),
                     "outcome": sum(truth[k] == w for w in cons) / len(cons),
                     "wrong": 1 - sum(truth[k] == w for w in cons) / len(cons)} for k in kinds]
        else:
            rows = [{"design": 0.0, "outcome": 0.0, "wrong": 0.0} for _ in kinds]  # deferred: no design delivered
        out.setdefault("cross-family consensus", {})[name] = rows
        for view, v in d["views"].items():
            out.setdefault(f"CLEAR-RTL [{view}]", {})[name] = [
                {"design": float(r["outcome"] == "correct"),
                 "outcome": float(r["outcome"] in ("correct", "correct_abstain")),
                 "wrong": float(r["outcome"] == "wrong"), "questions": r["questions"]} for r in v["runs"]]
    return out


def pooled(rows_by_spec: dict[str, list[dict]], key: str, specs: list[str]) -> float:
    rows = [r for s in specs for r in rows_by_spec[s]]
    return sum(r[key] for r in rows) / len(rows)


def boot(rows_by_spec, key, other=None, n=10000, seed=1) -> tuple[float, float]:
    rng = random.Random(seed)
    specs = sorted(rows_by_spec)
    vals = []
    for _ in range(n):
        pick = [rng.choice(specs) for _ in specs]
        a = pooled(rows_by_spec, key, pick)
        vals.append(a - pooled(other, key, pick) if other else a)
    vals.sort()
    return vals[int(0.025 * n)], vals[int(0.975 * n)]


def main() -> None:
    e13 = json.loads((RES / "e13.json").read_text())
    pm = per_intent(e13)
    specs = sorted(next(iter(pm.values())))
    res = {"specs": specs, "intents": sum(len(pm["single sample"][s]) for s in specs), "methods": {}}
    pm = {m: rows for m, rows in pm.items() if set(rows) == set(specs)}  # views computed for every spec only
    for m, rows in pm.items():
        r = {k: pooled(rows, k, specs) for k in ("design", "outcome", "wrong")}
        r.update({f"{k}_ci": boot(rows, k) for k in ("design", "outcome", "wrong")})
        if "questions" in next(iter(rows.values()))[0]:
            r["questions_mean"] = st.mean(x["questions"] for s in specs for x in rows[s])
        res["methods"][m] = r
    base = pm["cross-family consensus"]
    for m in pm:
        if m.startswith("CLEAR-RTL"):
            res["methods"][m]["outcome_minus_consensus_ci"] = boot(pm[m], "outcome", base)
            res["methods"][m]["wrong_minus_consensus_ci"] = boot(pm[m], "wrong", base)
    (RES / "e13_stats.json").write_text(json.dumps(res, indent=1))
    print(f"{res['intents']} intents over {len(specs)} ambiguous specifications")
    print("| method | correct design | correct outcome (incl. abstention) | wrong design delivered | questions |")
    print("|---|---|---|---|---|")
    for m, r in res["methods"].items():
        f = lambda k: f"{100 * r[k]:.0f}% [{100 * r[k + '_ci'][0]:.0f}, {100 * r[k + '_ci'][1]:.0f}]"  # noqa: E731
        q = f"{r['questions_mean']:.1f}" if "questions_mean" in r else "0"
        print(f"| {m} | {f('design')} | {f('outcome')} | {f('wrong')} | {q} |")


if __name__ == "__main__":
    main()
