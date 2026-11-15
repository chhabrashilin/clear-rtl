// Synchronous FIFO whose underspecified corner cases are selected by parameters.
// Spec given to the agent: "The buffer must support simultaneous read and write
// operations and must indicate when it is full." Each parameter is one reading.
module fifo_core #(
  parameter DEPTH = 4,          // power of two, at least 2
  parameter W = 4,
  parameter FULL_RW = 0,        // A1: when full, a simultaneous read and write also accepts the write
  parameter EMPTY_BYPASS = 0,   // A2: when empty, a simultaneous read and write passes wr_data straight out
  parameter IDLE_ZERO = 0,      // A3: rd_data is driven to zero in cycles without a completed read
  parameter IMPL = 0,           // 0: occupancy counter, 1: pointers with a wrap bit (intended to be equivalent)
  parameter CAP_MINUS_ONE = 0,  // out-of-hypothesis intent: full is raised one entry early
  parameter DBG = 0             // 1: drive the dbg_* ports (live state only) for invariant checking
) (
  input clk,
  input rst,
  input wr_en,
  input [W-1:0] wr_data,
  input rd_en,
  output reg [W-1:0] rd_data,
  output reg rd_valid,
  output full,
  output empty,
  // Verification view of the state, used only by relational-invariant checks (DBG=1). Each port shows
  // state that the selected implementation actually uses; state it does not use reads as zero, so an
  // invariant cannot lean on dead registers.
  output [$clog2(DEPTH):0] dbg_count,
  output [$clog2(DEPTH):0] dbg_wp,
  output [$clog2(DEPTH):0] dbg_rp,
  output [DEPTH*W-1:0] dbg_mem
);
  localparam AW = $clog2(DEPTH);
  reg [W-1:0] mem [0:DEPTH-1];
  reg [AW:0] wp, rp, count;

  genvar gi;
  generate
    if (DBG != 0) begin : g_dbg
      for (gi = 0; gi < DEPTH; gi = gi + 1) begin : g_m
        assign dbg_mem[gi*W +: W] = mem[gi];
      end
      // IMPL 0 uses the counter and the low pointer bits; IMPL 1 uses both full pointers.
      assign dbg_count = (IMPL == 0) ? count : {(AW+1){1'b0}};
      assign dbg_wp = (IMPL == 0) ? {1'b0, wp[AW-1:0]} : wp;
      assign dbg_rp = (IMPL == 0) ? {1'b0, rp[AW-1:0]} : rp;
    end else begin : g_nodbg
      assign dbg_mem = {(DEPTH*W){1'b0}};
      assign dbg_count = {(AW+1){1'b0}};
      assign dbg_wp = {(AW+1){1'b0}};
      assign dbg_rp = {(AW+1){1'b0}};
    end
  endgenerate

  wire is_full, is_empty;
  generate
    if (IMPL == 0) begin : g_count
      assign is_full  = (count == (CAP_MINUS_ONE ? DEPTH - 1 : DEPTH));
      assign is_empty = (count == 0);
    end else begin : g_ptr
      assign is_full  = (wp[AW] != rp[AW]) && (wp[AW-1:0] == rp[AW-1:0]);
      assign is_empty = (wp == rp);
    end
  endgenerate
  assign full = is_full;
  assign empty = is_empty;

  wire bypass = (EMPTY_BYPASS != 0) && is_empty && wr_en && rd_en;
  wire rd_acc = rd_en && !is_empty;
  wire wr_acc = wr_en && !bypass && (!is_full || ((FULL_RW != 0) && rd_en));

  always @(posedge clk) begin
    if (rst) begin
      wp <= 0;
      rp <= 0;
      count <= 0;
      rd_valid <= 1'b0;
      rd_data <= 0;
    end else begin
      if (wr_acc) begin
        mem[wp[AW-1:0]] <= wr_data;
        wp <= wp + 1'b1;
      end
      if (rd_acc) rp <= rp + 1'b1;
      count <= count + {{AW{1'b0}}, wr_acc} - {{AW{1'b0}}, rd_acc};
      if (bypass) begin
        rd_valid <= 1'b1;
        rd_data <= wr_data;
      end else if (rd_acc) begin
        rd_valid <= 1'b1;
        rd_data <= mem[rp[AW-1:0]];
      end else begin
        rd_valid <= 1'b0;
        if (IDLE_ZERO != 0) rd_data <= 0;
      end
    end
  end
endmodule
