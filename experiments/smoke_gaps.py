"""Quick end-to-end check of the gap-closing machinery (contracts, invariants, Houdini, lifting, arbiter)."""
import time
from pathlib import Path

from clear.families import Cand, arbiter, fifo, interpretations
from clear.formal import compare
from clear.lift import lift
from clear.product import check, fifo_contracts, fifo_templates, houdini

W = Path.home() / "clear-work" / "smoke_gaps"


def axis(fam, name):
    return Cand(fam, tuple((k, int(k == name)) for k in fam.axes))


f = fifo(4)
base = interpretations(f)[0]
C = fifo_contracts()
t = time.perf_counter()
print("FULL_RW no contract:", check(base, axis(f, "FULL_RW"), W / "c0")["verdict"])
print("FULL_RW no_write_when_full:", check(base, axis(f, "FULL_RW"), W / "c1", env=C["no_write_when_full"])["verdict"])
print("EMPTY_BYPASS no_read_when_empty:", check(base, axis(f, "EMPTY_BYPASS"), W / "c2", env=C["no_read_when_empty"])["verdict"])
print("EMPTY_BYPASS no_write_when_full:", check(base, axis(f, "EMPTY_BYPASS"), W / "c3", env=C["no_write_when_full"])["verdict"])
impl = Cand(f, (("IMPL", 1),))
inv = "(A.dbg_count == (B.dbg_wp - B.dbg_rp)) && (A.dbg_wp[1:0] == B.dbg_wp[1:0]) && (A.dbg_rp[1:0] == B.dbg_rp[1:0]) && (A.dbg_mem == B.dbg_mem)"
print("IMPL with invariant:", check(base, impl, W / "i1", inv=inv)["verdict"])
print("IMPL with wrong invariant:", check(base, impl, W / "i2", inv="A.dbg_count == (B.dbg_wp - B.dbg_rp + 1'b1)")["verdict"])
h = houdini(base, impl, fifo_templates(f), W / "h")
print("Houdini:", h["proves_equivalence"], h["iterations"], f"{h['secs']:.1f}s", h["kept"])
a4 = arbiter(4)
ab = interpretations(a4)[0]
for k in a4.axes:
    r = compare(ab, axis(a4, k), W / f"arb_{k}")
    print("arbiter", k, r["verdict"], len(r.get("trace", [])))
L = lift(fifo, lambda fam: (interpretations(fam)[0], axis(fam, "FULL_RW")), (4, 8), [32, 64], W / "lift")
print("lift:", L["status"], L.get("template"), L["targets"])
print(f"total {time.perf_counter() - t:.1f}s")
