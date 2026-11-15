"""Design families: an ambiguous spec, its interface, and a space of candidate readings."""
from __future__ import annotations

import functools
import itertools
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Sig:
    name: str
    width: int = 1


@dataclass
class Family:
    name: str
    spec: str
    core_file: Path
    core_module: str
    inputs: list[Sig]                  # rst first; clk is implicit
    outputs: list[Sig]
    fixed: dict[str, int]              # parameters shared by every candidate
    axes: dict[str, str]               # ambiguity axis -> what setting it to 1 means
    p_one: dict[str, float]            # random stimulus: P(bit = 1) for 1-bit control inputs
    masks: dict[str, dict[str, str]] = field(default_factory=dict)  # obs model -> output -> expr
    canon: object = None               # optional trace canonicalizer used to make questions readable
    debug: list[Sig] = field(default_factory=list)  # verification view of the state (core param DBG=1)
    data_inputs: tuple[str, ...] = ()  # inputs that carry data rather than control (ignored by witness lifting)
    # True when some reading's reset state is not all-zero. Formal checks start from the all-zero state,
    # so the wrapper then forces a reset in the first cycle and hides outputs during it; formal.bmc
    # drops that cycle from witnesses, which keeps formal traces aligned with simulation from reset.
    reset_init: bool = False

    def obs_models(self) -> list[str]:
        return ["raw", *self.masks]


@dataclass(frozen=True)
class Cand:
    family: Family
    params: tuple[tuple[str, int], ...]
    obs: str = "raw"

    @property
    def p(self) -> dict[str, int]:
        return dict(self.params)

    @property
    def tag(self) -> str:
        return "".join("".join(w[0] for w in k.split("_")) + str(v) for k, v in self.params) or "base"

    @property
    def module(self) -> str:
        return f"{self.family.name}_{self.tag}_{self.obs}"

    def describe(self) -> str:
        on = [k for k, v in self.params if v]
        return "+".join(on) if on else "conventional"

    @property
    def dbg_module(self) -> str:
        return self.module + "_dbg"

    def wrapper(self, debug: bool = False) -> str:
        """Module that instantiates the core with this reading's parameters and observation model.
        With debug=True it also exports the core's verification view (dbg_* ports) for invariant checks."""
        f = self.family
        ports = ["input clk"]
        ports += [f"input {_w(s)}{s.name}" for s in f.inputs]
        ports += [f"output {_w(s)}{s.name}" for s in f.outputs]
        allp = {**f.fixed, **self.p}
        if debug:
            ports += [f"output {_w(s)}{s.name}" for s in f.debug]
            allp["DBG"] = 1
        pstr = ", ".join(f".{k}({v})" for k, v in allp.items())
        mask = f.masks.get(self.obs, {})
        if self.obs.startswith("only_"):  # projection: observe one output, tie the rest to zero
            keep = self.obs[len("only_"):]
            mask = {s.name: f"{s.width}'d0" for s in f.outputs if s.name != keep}
        lines = [f"module {self.dbg_module if debug else self.module} ({', '.join(ports)});"]
        for s in f.outputs:
            lines.append(f"  wire {_w(s)}{s.name}_raw;")
        conns = [".clk(clk)"] + [f".{s.name}({s.name})" for s in f.inputs]
        if f.reset_init:
            lines += ["  reg started = 1'b0;", "  always @(posedge clk) started <= 1'b1;"]
            # During the forced reset cycle every other input is 0, as in the replay's reset row; a reading whose reset
            # behavior depends on an input value during reset would otherwise yield witnesses replay cannot reproduce.
            gated = []
            for c, s in zip(conns[1:], f.inputs):
                if s.name == "rst":
                    gated.append(".rst(rst | !started)")
                else:
                    gated.append(f".{s.name}(started ? {s.name} : {s.width}'d0)")
            conns = [conns[0]] + gated
        conns += [f".{s.name}({s.name}_raw)" for s in f.outputs]
        if debug:
            conns += [f".{s.name}({s.name})" for s in f.debug]
        lines.append(f"  {f.core_module} #({pstr}) u ({', '.join(conns)});")
        for s in f.outputs:
            expr = mask.get(s.name, s.name + "_raw")
            if f.reset_init:
                expr = f"started ? ({expr}) : {s.width}'d0"
            if self.obs == "delay1":
                # Latency-insensitive comparison with a fixed skew: this reading's outputs one cycle late (E16).
                lines.append(f"  reg {_w(s)}{s.name}_dly = {s.width}'d0;")
                lines.append(f"  always @(posedge clk) {s.name}_dly <= {expr};")
                expr = f"{s.name}_dly"
            lines.append(f"  assign {s.name} = {expr};")
        lines.append("endmodule")
        return "\n".join(lines) + "\n"


def _w(s: Sig) -> str:
    return f"[{s.width - 1}:0] " if s.width > 1 else ""


# ---------------------------------------------------------------------------
# FIFO: "The buffer must support simultaneous read and write operations and
# must indicate when it is full."

def _fifo_canon(trace: list[dict[str, int]], W: int) -> list[dict[str, int]]:
    """Number written items 1, 2, 3, ... so a question can say which item comes out."""
    out, k = [], 0
    for row in trace:
        r = dict(row)
        if r.get("wr_en"):
            k += 1
            r["wr_data"] = k % (1 << W) or 1
        else:
            r["wr_data"] = 0
        out.append(r)
    return out


def fifo(depth: int = 4, width: int = 4) -> Family:
    aw = max(1, (depth - 1).bit_length())
    return Family(
        name=f"fifo{depth}",
        spec="The buffer must support simultaneous read and write operations and must indicate when it is full.",
        core_file=REPO / "rtl" / "fifo_core.v",
        core_module="fifo_core",
        inputs=[Sig("rst"), Sig("wr_en"), Sig("wr_data", width), Sig("rd_en")],
        outputs=[Sig("rd_data", width), Sig("rd_valid"), Sig("full"), Sig("empty")],
        fixed={"DEPTH": depth, "W": width},
        axes={
            "FULL_RW": "when full, a simultaneous read and write also accepts the write",
            "EMPTY_BYPASS": "when empty, a simultaneous read and write passes wr_data straight to rd_data",
            "IDLE_ZERO": "rd_data is zero in cycles without a completed read (instead of holding)",
        },
        p_one={"wr_en": 0.5, "rd_en": 0.5},
        masks={"valid": {"rd_data": f"rd_valid_raw ? rd_data_raw : {width}'d0"}},
        canon=functools.partial(_fifo_canon, W=width),
        debug=[Sig("dbg_count", aw + 1), Sig("dbg_wp", aw + 1), Sig("dbg_rp", aw + 1), Sig("dbg_mem", depth * width)],
        data_inputs=("wr_data",),
    )


# ---------------------------------------------------------------------------
# OpenTitan prim_fifo_sync (production IP, E12). Readings are the IP's own configuration parameters; the core is
# generated from the upstream RTL by experiments/ot_import.py.

def _ot_canon(trace: list[dict[str, int]], W: int) -> list[dict[str, int]]:
    out, k = [], 0
    for row in trace:
        r = dict(row)
        if r.get("wvalid"):
            k += 1
            r["wdata"] = k % (1 << W) or 1
        else:
            r["wdata"] = 0
        out.append(r)
    return out


def otfifo(depth: int = 4) -> Family:
    width, dw = 4, depth.bit_length()  # = $clog2(depth + 1) for powers of two
    return Family(
        name=f"otfifo{depth}",
        spec="Generic synchronous fifo for use in a variety of devices. (OpenTitan prim_fifo_sync, valid/ready "
             "interface)",
        core_file=REPO / "rtl" / "ot_fifo_core.v",
        core_module="ot_fifo_core",
        inputs=[Sig("rst"), Sig("wvalid"), Sig("wdata", width), Sig("rready")],
        outputs=[Sig("wready"), Sig("rvalid"), Sig("rdata", width), Sig("full"), Sig("depth", dw)],
        fixed={"DEPTH": depth, "W": width, "DW": dw},
        axes={
            "PASS": "allow requests to pass through empty FIFO (OpenTitan parameter Pass)",
            "OUTPUT_ZERO_IF_EMPTY": "always output 0 when FIFO is empty (OpenTitan parameter OutputZeroIfEmpty)",
        },
        p_one={"wvalid": 0.5, "rready": 0.5},
        masks={"valid": {"rdata": f"rvalid_raw ? rdata_raw : {width}'d0"},
               "valid_nodepth": {"rdata": f"rvalid_raw ? rdata_raw : {width}'d0", "depth": f"{dw}'d0"}},
        canon=functools.partial(_ot_canon, W=width),
        data_inputs=("wdata",),
        reset_init=True,  # under_rst resets to 1
    )


# ---------------------------------------------------------------------------
# Arbiter: "A round-robin arbiter grants one of four requesters at a time; a requester that has
# just been granted gets the lowest priority."

def arbiter(n: int = 4) -> Family:
    return Family(
        name=f"arb{n}",
        spec=f"A round-robin arbiter grants one of {n} requesters at a time; a requester that has just been "
             "granted gets the lowest priority.",
        core_file=REPO / "rtl" / "arbiter_core.v",
        core_module="arbiter_core",
        inputs=[Sig("rst"), Sig("req", n)],
        outputs=[Sig("gnt", n)],
        fixed={"N": n},
        axes={
            "HOLD": "a granted requester keeps the grant while it keeps requesting",
            "ROTATE_BY_ONE": "priority moves one position per decision, not to the requester after the grantee",
            "REGISTERED": "the grant appears one cycle after the request",
            "INIT_LAST": "after reset, requester 0 counts as just granted instead of having top priority",
        },
        p_one={},
        reset_init=True,  # INIT_LAST resets the priority pointer to 1
    )


# ---------------------------------------------------------------------------
# Watchdog: "Assert timeout if kick has not been asserted for N cycles."

def watchdog(n: int = 8, p_kick: float = 0.5) -> Family:
    return Family(
        name=f"wdt{n}",
        spec=f"Assert timeout if kick has not been asserted for {n} cycles.",
        core_file=REPO / "rtl" / "watchdog_core.v",
        core_module="watchdog_core",
        inputs=[Sig("rst"), Sig("kick")],
        outputs=[Sig("timeout")],
        fixed={"N": n},
        axes={
            "OFF_BY_ONE": "timeout after N+1 idle cycles instead of N",
            "PULSE": "timeout is a one-cycle pulse that rearms (instead of sticky until kick)",
        },
        p_one={"kick": p_kick},
    )


def interpretations(fam: Family, obs: str = "raw", extra: list[dict[str, int]] = ()) -> list[Cand]:
    """Every combination of the family's ambiguity axes, plus any extra implementation variants."""
    names = list(fam.axes)
    cands = [Cand(fam, tuple(zip(names, bits)), obs) for bits in itertools.product((0, 1), repeat=len(names))]
    for e in extra:
        cands.append(Cand(fam, tuple(sorted(e.items())), obs))
    return cands
