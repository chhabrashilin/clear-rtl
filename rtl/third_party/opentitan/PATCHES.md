# OpenTitan sources used by E12

Upstream: https://github.com/lowRISC/opentitan, commit `b84154c71810e853c0b37c00e96bb830804dd9f4`, files `hw/ip/prim/rtl/prim_fifo_sync.sv` and `prim_fifo_sync_cnt.sv` (Apache-2.0).

Two mechanical patches for the Yosys 0.69 front end, both semantics-preserving:

1. `prim_util_pkg::vbits(x)` is inlined as `((x) == 1 ? 1 : $clog2(x))`, which is the body of `vbits`.
2. `logic [Depth-1:0][Width-1:0] storage;` is declared as `logic [Width-1:0] storage [0:Depth-1];`; every access is a single-element read or write, so both index the same entries.

Configuration fixed for the experiment: `Secure = 0` (`err_o` is then constant 0), `clr_i = 0`.
