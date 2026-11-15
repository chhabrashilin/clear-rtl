"""E14 (gap G18): do the pilot's equivalence proofs survive arbitrary power-up contents?

The default formal model starts every register at zero. That is sound for witnesses (all-zero is one possible
power-up state) but not for proofs: two readings that differ only when non-reset state (a memory) starts non-zero
would be merged. This experiment re-proves merges with every register unconstrained at power-up; the forced reset in
the first cycle then sets every register that has a reset, and only genuinely non-reset state stays arbitrary.

  - positive control: a register that is never reset or written, observed directly, versus constant 0. Zero-init
    proves them equal; the power-up model must not.
  - E1: the pilot FIFO's merges under the valid-masked observer (forced reset added; it is a no-op for the cores).
  - E12: OpenTitan prim_fifo_sync merges (OutputZeroIfEmpty under the valid-masked observers), depths 4 and 8.
  - E13: every intent-to-class mapping and up to 40 sample merges per specification, from the final E13 run.
Writes results/e14.json."""
import dataclasses
import json
import random
from pathlib import Path

from clear.families import Cand, Family, Sig, fifo, interpretations, otfifo
from clear.formal import compare, prove_any_powerup
from experiments.e13_specs import BY_NAME

RES = Path(__file__).resolve().parent.parent / "results"
WORK = Path.home() / "clear-work" / "e14"
CTRL = """module pu_core #(parameter MODE = 0) (input clk, input rst, input wr, input [3:0] din, output [3:0] q);
  reg [3:0] store;           // storage: written by wr, never reset (like a FIFO memory)
  reg written = 1'b0;        // defined power-up value, set by the first write, never cleared (not even by reset)
  always @(posedge clk) if (wr) store <= din;
  always @(posedge clk) if (wr) written <= 1'b1;
  // MODE 1 exposes storage before the first write; MODE 0 shows 0 until then
  assign q = written ? store : (MODE ? store : 4'd0);
endmodule
"""


def check(a: Cand, b: Cand, tag: str) -> dict:
    z = compare(a, b, WORK / tag / "zero", max_steps=30, pdr_timeout=120)
    p = prove_any_powerup(a, b, WORK / tag / "any", 300)
    return {"pair": tag, "zero_init": z["verdict"], "any_powerup": p["status"]}


def main() -> None:
    rows = []
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "pu_core.v").write_text(CTRL)
    ctl = Family(name="pu", spec="control", core_file=WORK / "pu_core.v", core_module="pu_core",
                 inputs=[Sig("rst"), Sig("wr"), Sig("din", 4)], outputs=[Sig("q", 4)], fixed={},
                 axes={"MODE": "store"}, p_one={"wr": 0.3}, reset_init=True)
    rows.append({"group": "control", **check(Cand(ctl, (("MODE", 0),)), Cand(ctl, (("MODE", 1),)), "control")})
    # E1: pilot FIFO, valid-masked merges.
    f = dataclasses.replace(fifo(4), reset_init=True)
    cs = interpretations(f, "valid", [{"IMPL": 1}])
    for i in range(len(cs)):
        for j in range(i + 1, len(cs)):
            z = compare(cs[i], cs[j], WORK / f"e1_{i}_{j}" / "zero", max_steps=30, pdr_timeout=120)
            if z["verdict"] == "equivalent":
                p = prove_any_powerup(cs[i], cs[j], WORK / f"e1_{i}_{j}" / "any", 300)
                rows.append({"group": "E1 FIFO valid", "pair": f"{cs[i].describe()} | {cs[j].describe()}",
                             "zero_init": "equivalent", "any_powerup": p["status"]})
    # E12: OpenTitan merges.
    for depth in (4, 8):
        for obs in ("valid", "valid_nodepth"):
            cs = interpretations(otfifo(depth), obs)
            for i, j in ((0, 1), (2, 3)):
                rows.append({"group": f"E12 OpenTitan d{depth} {obs}",
                             **check(cs[i], cs[j], f"e12_{depth}_{obs}_{i}{j}")})
    # E13: intent mappings and sample merges from the final run (skipped with --no-e13).
    import sys
    e13 = {"specs": {}} if "--no-e13" in sys.argv else json.loads((RES / "e13.json").read_text())
    rng = random.Random(3)
    for name, d in e13["specs"].items():
        spec = BY_NAME[name]
        core = Path.home() / "clear-work" / "e13" / name / "core.v"
        fam = Family(name=f"e13{name}", spec=spec.text, core_file=core, core_module=f"e13_{name}_core",
                     inputs=spec.inputs, outputs=spec.outputs, fixed={}, axes={}, p_one=spec.p_one,
                     masks={"obs": spec.mask} if spec.mask else {}, data_inputs=spec.data_inputs, reset_init=True)
        obs = "obs" if spec.mask else "raw"
        cls = d["class_of_valid"]
        rep = {}
        for i, c in enumerate(cls):
            rep.setdefault(c, i)
        merges = [(i, rep[c]) for i, c in enumerate(cls) if rep[c] != i]
        rng.shuffle(merges)
        for i, r in merges[:40]:
            p = prove_any_powerup(Cand(fam, (("SEL", i),), obs), Cand(fam, (("SEL", r),), obs),
                                  WORK / f"e13_{name}_{i}_{r}", 300)
            rows.append({"group": f"E13 {name} merge", "pair": f"{d['valid_ids'][i]} | {d['valid_ids'][r]}",
                         "zero_init": "equivalent", "any_powerup": p["status"]})
        for j, c in enumerate(d["intent_class"]):
            if c is None:
                continue
            p = prove_any_powerup(Cand(fam, (("SEL", 1000 + j),), obs), Cand(fam, (("SEL", rep[c]),), obs),
                                  WORK / f"e13_{name}_i{j}", 300)
            rows.append({"group": f"E13 {name} intent", "pair": f"{d['intents'][j]} | class {c}",
                         "zero_init": "equivalent", "any_powerup": p["status"]})
        print(name, sum(1 for r in rows if r["group"].startswith(f"E13 {name}")), "checks", flush=True)
    summary = {}
    for r in rows:
        g = r["group"].split(" merge")[0].split(" intent")[0] if r["group"].startswith("E13") else r["group"]
        s = summary.setdefault(g, {"zero_init_equivalent": 0, "survive": 0, "refuted": 0, "unknown": 0})
        if r["zero_init"] == "equivalent":
            s["zero_init_equivalent"] += 1
            s["survive" if r["any_powerup"] == "proved" else "refuted" if r["any_powerup"] == "cex" else "unknown"] += 1
    name = "e14_partial.json" if "--no-e13" in sys.argv else "e14.json"
    (RES / name).write_text(json.dumps({"rows": rows, "summary": summary}, indent=1))
    for g, s in summary.items():
        print(g, s, flush=True)
    print("control:", rows[0], flush=True)


if __name__ == "__main__":
    main()
