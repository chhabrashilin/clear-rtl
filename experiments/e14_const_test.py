"""Does a structurally trivial miter (two identical readings) get proved, or reported undecided?"""
import subprocess
from pathlib import Path

from clear.families import Cand, Family, Sig
from clear.formal import compare

W = Path.home() / "clear-work" / "e14c"
W.mkdir(parents=True, exist_ok=True)
(W / "c.v").write_text("""module c_core #(parameter MODE = 0) (input clk, input rst, input a, input b, input c, output y);
  assign y = MODE ? ((a & b) | (b & c) | (a & c)) : ((a & b) | (a & c) | (b & c));
endmodule
module r_core #(parameter MODE = 0) (input clk, input rst, input d, output reg [3:0] q);
  always @(posedge clk) if (rst) q <= 0; else q <= MODE ? q + {3'b0, d} : q + {3'b0, d};
endmodule
""")
for name, ins, outs in (("c_core", [Sig("rst"), Sig("a"), Sig("b"), Sig("c")], [Sig("y")]),
                        ("r_core", [Sig("rst"), Sig("d")], [Sig("q", 4)])):
    for ri in (False, True):
        f = Family(name=name + str(ri), spec="t", core_file=W / "c.v", core_module=name, inputs=ins, outputs=outs,
                   fixed={}, axes={"MODE": "x"}, p_one={}, reset_init=ri)
        r = compare(Cand(f, (("MODE", 0),)), Cand(f, (("MODE", 1),)), W / f"{name}{ri}")
        st = subprocess.run(["yosys-abc", "-c", "read_aiger miter.aig; print_stats"], cwd=W / f"{name}{ri}",
                            capture_output=True, text=True).stdout.strip().splitlines()[-1]
        print(name, "reset_init" if ri else "", r["verdict"], r["pdr"]["status"], st.split(":")[-1])
