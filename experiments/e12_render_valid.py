"""Render the PASS question under the valid-masked observer (E12), for the paper."""
from pathlib import Path

from clear.families import Cand, otfifo
from clear.formal import compare
from clear.query import render
from clear.sim import minimize, replay

WORK = Path.home() / "clear-work" / "e12v"
fam = otfifo(4)
a = Cand(fam, (("PASS", 0), ("OUTPUT_ZERO_IF_EMPTY", 1)), "valid")
b = Cand(fam, (("PASS", 1), ("OUTPUT_ZERO_IF_EMPTY", 1)), "valid")
r = compare(a, b, WORK)
t = minimize(a, b, r["trace"], WORK / "min")
o = replay([a, b], [t], WORK / "r")[0]
md = render(fam, t, [("A: Pass=0", o[0]), ("B: Pass=1 (OpenTitan default)", o[1])])
print(md)
p = Path(__file__).resolve().parent.parent / "results" / "questions_opentitan.md"
p.write_text(p.read_text() + "\n## depth 4: PASS, rdata observed only with rvalid (OutputZeroIfEmpty=1 in both)\n\n" + md + "\n")
