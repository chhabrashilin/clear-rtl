"""E16 (gap G10, fixed-latency part): which ambiguities are only a fixed delay?

An observer that cares about what happens but not about a fixed latency sees two readings as the same behavior when
one reading's outputs equal the other's delayed by d cycles. With d = 1 this is checkable with the existing product
machine: the `delay1` observation model puts one register stage on a reading's outputs. We check, for every
combination of the arbiter's other axes, whether the combinational-grant reading delayed by one cycle equals the
registered-grant reading, without a contract and under "no reset after start". Contrast: the watchdog's OFF_BY_ONE
axis looks like a one-cycle shift but is a boundary difference (kick clears both readings at once), so it must not
pass the same check. Writes results/e16.json."""
import itertools
import json
from pathlib import Path

from clear.families import Cand, arbiter, watchdog
from clear.product import Env, check

RES = Path(__file__).resolve().parent.parent / "results"
WORK = Path.home() / "clear-work" / "e16"
NO_RESET = Env("no_reset_after_start", "!rst", "not i['rst']")


def main() -> None:
    rows = []
    fam = arbiter(4)
    for hold, rot, init in itertools.product((0, 1), repeat=3):
        base = (("HOLD", hold), ("ROTATE_BY_ONE", rot), ("INIT_LAST", init))
        comb = Cand(fam, base + (("REGISTERED", 0),), "delay1")
        reg = Cand(fam, base + (("REGISTERED", 1),), "raw")
        tag = f"arb_h{hold}r{rot}i{init}"
        free = check(comb, reg, WORK / tag / "free", max_steps=20)
        legal = check(comb, reg, WORK / tag / "noreset", env=NO_RESET, max_steps=20)
        rows.append({"design": "arbiter", "others": dict(base), "no_contract": free["verdict"],
                     "witness_no_contract": len(free["trace"]) if free.get("trace") else None,
                     "no_reset_after_start": legal["verdict"]})
        print(rows[-1], flush=True)
    w = watchdog(8)
    for pulse in (0, 1):
        early = Cand(w, (("OFF_BY_ONE", 0), ("PULSE", pulse)), "delay1")
        late = Cand(w, (("OFF_BY_ONE", 1), ("PULSE", pulse)), "raw")
        free = check(early, late, WORK / f"wdt_p{pulse}" / "free", max_steps=30)
        legal = check(early, late, WORK / f"wdt_p{pulse}" / "noreset", env=NO_RESET, max_steps=30)
        rows.append({"design": "watchdog", "others": {"PULSE": pulse}, "no_contract": free["verdict"],
                     "witness_no_contract": len(free["trace"]) if free.get("trace") else None,
                     "no_reset_after_start": legal["verdict"],
                     "witness_no_reset": len(legal["trace"]) if legal.get("trace") else None})
        print(rows[-1], flush=True)
    arb = [r for r in rows if r["design"] == "arbiter"]
    summary = {"arbiter_pairs": len(arb),
               "equivalent_no_contract": sum(r["no_contract"] == "equivalent" for r in arb),
               "equivalent_no_reset_after_start": sum(r["no_reset_after_start"] == "equivalent" for r in arb),
               "watchdog_contrast": [r["no_reset_after_start"] for r in rows if r["design"] == "watchdog"]}
    (RES / "e16.json").write_text(json.dumps({"rows": rows, "summary": summary}, indent=1))
    print(summary, flush=True)


if __name__ == "__main__":
    main()
