"""Fast end-to-end check of compare, minimize, replay and render on two FIFO pairs."""
from pathlib import Path

from clear.families import fifo, interpretations
from clear.formal import compare
from clear.query import render
from clear.sim import minimize, random_divergence, replay

W = Path.home() / "clear-work" / "smoke"
fam = fifo(4)
c = interpretations(fam, "raw", [{"IMPL": 1}])
base, full_rw, impl = c[0], c[4], c[8]
print([x.module for x in (base, full_rw, impl)])
r = compare(base, full_rw, W / "a")
print(r["verdict"], r["pdr"], r.get("bmc"), "trace len", len(r.get("trace", [])))
m = minimize(base, full_rw, r["trace"], W / "m")
print("minimized", len(m), m)
outs = replay([base, full_rw], [m], W / "r")[0]
print(render(fam, m, [("A " + base.describe(), outs[0]), ("B " + full_rw.describe(), outs[1])]))
r2 = compare(base, impl, W / "b")
print("impl variant:", r2["verdict"], r2["pdr"])
f = random_divergence(base, full_rw, 200, 100, 7, W / "s")
print("random sim detect rate", sum(1 for x in f if x) / len(f))
