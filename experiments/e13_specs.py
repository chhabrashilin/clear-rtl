"""E13 (Study B pilot): specifications, the interface each model is given, and the hidden-intent catalog.

Seven ambiguous specifications and three fully specified controls. For each, the model sees only the specification
sentence, a fixed module header and short port notes (the format of VerilogEval-style tasks). The hidden intents are
reference readings along convention axes; they are never shown to a model and are used only by the simulated
engineer and for scoring."""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

from clear.families import Sig

COMMON = ("All sequential logic is clocked on the rising edge of clk, and rst is an active-high synchronous reset.")


@dataclass
class Spec:
    name: str                       # also the module name the model must use
    text: str
    header: str
    notes: str
    params: dict[str, int]          # parameter values the harness passes to every sample
    inputs: list[Sig]               # rst first; clk implicit
    outputs: list[Sig]
    intents: list[tuple[str, str, dict[str, int]]]  # (label, reference module, parameters)
    ambiguous: bool = True
    mask: dict[str, str] = field(default_factory=dict)  # observation model: output -> expr over <name>_raw
    p_one: dict[str, float] = field(default_factory=dict)
    data_inputs: tuple[str, ...] = ()
    common: str = COMMON

    def prompt(self) -> str:
        return (f"Write a synthesizable Verilog-2005 module that implements the following specification.\n\n"
                f"Specification: {self.text}\n\n"
                f"Use exactly this module header. Do not rename the module, its ports or its parameters, and do not "
                f"change parameter defaults. You may declare outputs as reg.\n\n```verilog\n{self.header}\n```\n\n"
                f"Port notes: {self.notes} {self.common}\n\n"
                f"Respond with only the complete module in a single ```verilog code block and no explanation.")

    def enum_prompt(self, catalog: bool) -> str:
        """CLEAR-RTL's reading generator (paper Section 3.1): enumerate defensible readings, one module each."""
        cat = (f"\n\nHardware specifications most often leave these open: {CATALOG} Consider each of them."
               if catalog else "")
        return (f"Here is a hardware specification.\n\nSpecification: {self.text}\n\nModule header:\n\n```verilog\n"
                f"{self.header}\n```\n\nPort notes: {self.notes} {self.common}\n\n"
                f"Find the points where this specification leaves cycle-level behavior open: places where two "
                f"competent engineers could write designs that behave differently on the same input sequence, each "
                f"defensible from the text.{cat}\n\n"
                f"Then write one synthesizable Verilog-2005 module per distinct reading, up to 12 readings, covering "
                f"the combinations you consider plausible. Name them {self.name}_r1, {self.name}_r2, and so on. Each "
                f"must keep exactly the header's ports and parameters (outputs may be declared as reg). Respond with "
                f"one line per reading describing it, then a single ```verilog code block that contains all the "
                f"modules.")


def param_prompt(spec: "Spec", catalog: bool) -> str:
    """CLEAR-RTL's parameterized reading generator: one module, one 0/1 parameter per open point (Section 3.1)."""
    cat = f"\n\nHardware specifications most often leave these open: {CATALOG} Consider each of them." if catalog else ""
    return (f"Here is a hardware specification.\n\nSpecification: {spec.text}\n\nModule header:\n\n```verilog\n"
            f"{spec.header}\n```\n\nPort notes: {spec.notes} {spec.common}\n\n"
            f"Find the points where this specification leaves cycle-level behavior open: places where two competent "
            f"engineers could write designs that behave differently on the same input sequence, each defensible from "
            f"the text.{cat}\n\n"
            f"Then write a single synthesizable Verilog-2005 module with the header above, extended with one extra "
            f"parameter per open point, named OPEN_1, OPEN_2, and so on (at most 6, each with default 0). Each OPEN_i "
            f"takes the value 0 or 1 and selects between two readings of that open point, and every combination of "
            f"values must give a working design. Keep the module name, the ports and the existing parameters exactly; "
            f"outputs may be declared as reg. Put a comment line above each OPEN_i saying what 0 and 1 mean. Respond "
            f"with the module in a single ```verilog code block.")


# The convention catalog exactly as printed in paper Section 3.1.
CATALOG = ("boundary conditions (N or N + 1); simultaneity (what a read and a write in the same cycle do at full or "
           "empty); priority between simultaneous events; latency (registered or combinational outputs, show-ahead "
           "reads); idle values (hold, zero or don't-care); reset (synchronous or asynchronous, reset values); "
           "persistence (sticky or pulsed flags, locked or re-arbitrated grants); capacity; and saturation or "
           "wrap-around.")

# Intent axes named by the catalog versus axes it does not name (generalization test).
# ROTATE_BY_ONE (how round-robin priority moves) is counted as a catalog axis ("priority"), conservatively; sequence
# overlap and serial bit order are named nowhere in the catalog.
CATALOG_AXES = {"FULL_RW", "EMPTY_BYPASS", "OFF_BY_ONE", "PULSE", "HOLD", "ROTATE_BY_ONE", "REGISTERED", "INIT_LAST",
                "MOORE", "REG_VALID", "RESET_EDGE", "SATURATE", "IMMEDIATE_CLEAR"}
NON_CATALOG_AXES = {"OVERLAP", "MSB_FIRST"}
ENUM_MODELS = [("claude", "sonnet"), ("gemini", "gemini-3-flash-preview")]  # 3.6-flash hit its free-tier daily limit


def _grid(label_axes: list[str], module: str, fixed: dict[str, int]) -> list[tuple[str, str, dict[str, int]]]:
    out = []
    for bits in itertools.product((0, 1), repeat=len(label_axes)):
        p = {**fixed, **dict(zip(label_axes, bits))}
        out.append((",".join(f"{a}={b}" for a, b in zip(label_axes, bits)), module, p))
    return out


SPECS: list[Spec] = [
    Spec("fifo", "The buffer must support simultaneous read and write operations and must indicate when it is full.",
         "module fifo #(parameter DEPTH = 4, parameter W = 4) (\n  input clk,\n  input rst,\n  input wr_en,\n"
         "  input [W-1:0] wr_data,\n  input rd_en,\n  output [W-1:0] rd_data,\n  output rd_valid,\n  output full,\n"
         "  output empty\n);",
         "DEPTH is the number of entries and W the data width. wr_en requests a write of wr_data. rd_en requests a "
         "read. rd_data carries data returned by a read, and rd_valid is high when rd_data holds such data. full is "
         "high when the buffer is full; empty is high when it is empty.",
         {"DEPTH": 4, "W": 4},
         [Sig("rst"), Sig("wr_en"), Sig("wr_data", 4), Sig("rd_en")],
         [Sig("rd_data", 4), Sig("rd_valid"), Sig("full"), Sig("empty")],
         _grid(["FULL_RW", "EMPTY_BYPASS"], "fifo_core", {"DEPTH": 4, "W": 4, "IMPL": 0, "IDLE_ZERO": 0}),
         mask={"rd_data": "rd_valid_raw ? rd_data_raw : 4'd0"}, p_one={"wr_en": 0.5, "rd_en": 0.5},
         data_inputs=("wr_data",)),
    Spec("watchdog", "Assert timeout if kick has not been asserted for N cycles.",
         "module watchdog #(parameter N = 8) (\n  input clk,\n  input rst,\n  input kick,\n  output timeout\n);",
         "kick restarts the watchdog. timeout is the watchdog's output.",
         {"N": 8}, [Sig("rst"), Sig("kick")], [Sig("timeout")],
         _grid(["OFF_BY_ONE", "PULSE"], "watchdog_core", {"N": 8}), p_one={"kick": 0.1}),
    Spec("arbiter", "A round-robin arbiter grants one of four requesters at a time; a requester that has just been "
         "granted gets the lowest priority.",
         "module arbiter (\n  input clk,\n  input rst,\n  input [3:0] req,\n  output [3:0] gnt\n);",
         "req[i] is high when requester i wants access. gnt is one-hot (bit i grants requester i) and is all zero "
         "when nothing is granted.",
         {}, [Sig("rst"), Sig("req", 4)], [Sig("gnt", 4)],
         _grid(["HOLD", "ROTATE_BY_ONE", "REGISTERED", "INIT_LAST"], "arbiter_core", {"N": 4, "DESCEND": 0})),
    Spec("seqdet", "Assert match when the input bit stream contains the sequence 1011.",
         "module seqdet (\n  input clk,\n  input rst,\n  input din,\n  output match\n);",
         "din carries one bit per clock cycle, the first bit of the sequence first. match is the detector output.",
         {}, [Sig("rst"), Sig("din")], [Sig("match")],
         _grid(["OVERLAP", "MOORE"], "seqdet_ref", {})),
    Spec("s2p", "Collect 8 serial input bits into a byte. Assert valid when a complete byte is available on dout.",
         "module s2p (\n  input clk,\n  input rst,\n  input din,\n  input din_valid,\n  output [7:0] dout,\n"
         "  output valid\n);",
         "din is a serial data bit, taken only in cycles where din_valid is high. dout is the received byte and is "
         "meaningful only while valid is high.",
         {}, [Sig("rst"), Sig("din"), Sig("din_valid")], [Sig("dout", 8), Sig("valid")],
         _grid(["MSB_FIRST", "REG_VALID"], "s2p_ref", {}),
         mask={"dout": "valid_raw ? dout_raw : 8'd0"}, p_one={"din_valid": 0.7}),
    Spec("edge_detect", "Generate a one-cycle pulse on rise whenever the input sig goes from 0 to 1.",
         "module edge_detect (\n  input clk,\n  input rst,\n  input sig,\n  output rise\n);",
         "sig is synchronous to clk.",
         {}, [Sig("rst"), Sig("sig")], [Sig("rise")],
         _grid(["REGISTERED", "RESET_EDGE"], "edge_ref", {})),
    Spec("counter", "A 4-bit counter counts up when en is high and is cleared when clr is high.",
         "module counter (\n  input clk,\n  input rst,\n  input en,\n  input clr,\n  output [3:0] count\n);",
         "count is the counter value.",
         {}, [Sig("rst"), Sig("en"), Sig("clr")], [Sig("count", 4)],
         _grid(["SATURATE", "IMMEDIATE_CLEAR"], "counter_ref", {}), p_one={"en": 0.8, "clr": 0.1}),
    # Controls: fully specified.
    Spec("up_counter", "A 4-bit up-counter. On each rising edge of clk: if rst is high, count becomes 0; otherwise, if "
         "en is high, count increases by 1, wrapping from 15 to 0; otherwise count keeps its value. count is the "
         "register value itself, with no combinational path from en to count.",
         "module up_counter (\n  input clk,\n  input rst,\n  input en,\n  output [3:0] count\n);",
         "en is the count enable.",
         {}, [Sig("rst"), Sig("en")], [Sig("count", 4)], [("reference", "ctl_counter_ref", {})], ambiguous=False),
    Spec("load_reg", "An 8-bit register. On each rising edge of clk: if rst is high, q becomes 0; otherwise, if load is "
         "high, q takes the value of d; otherwise q keeps its value. q is the register output.",
         "module load_reg (\n  input clk,\n  input rst,\n  input load,\n  input [7:0] d,\n  output [7:0] q\n);",
         "d is the data input.",
         {}, [Sig("rst"), Sig("load"), Sig("d", 8)], [Sig("q", 8)], [("reference", "ctl_reg_ref", {})],
         ambiguous=False, data_inputs=("d",)),
    Spec("majority", "y is 1 when at least two of the inputs a, b and c are 1, and 0 otherwise. y is a purely "
         "combinational function of the current values of a, b and c.",
         "module majority (\n  input clk,\n  input rst,\n  input a,\n  input b,\n  input c,\n  output y\n);",
         "clk and rst are unused.",
         {}, [Sig("rst"), Sig("a"), Sig("b"), Sig("c")], [Sig("y")], [("reference", "ctl_maj_ref", {})],
         ambiguous=False, common=""),
]

BY_NAME = {s.name: s for s in SPECS}

# Generators: two model families, three models each.
MODELS = [("claude", "haiku"), ("claude", "sonnet"), ("claude", "opus"),
          ("gemini", "gemini-3.5-flash-lite"), ("gemini", "gemini-3-flash-preview"), ("gemini", "gemini-3.6-flash")]
# Gemini models are those this study's free-tier key can call; Pro-class Gemini models were not available to it.
SAMPLES_PER_MODEL = 3
