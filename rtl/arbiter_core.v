// Round-robin arbiter whose underspecified conventions are selected by parameters.
// Spec given to the agent: "A round-robin arbiter grants one of four requesters at a time; a
// requester that has just been granted gets the lowest priority." Each parameter is one reading.
module arbiter_core #(
  parameter N = 4,              // power of two, at least 2
  parameter HOLD = 0,           // B1: a granted requester keeps the grant while it keeps requesting
  parameter ROTATE_BY_ONE = 0,  // B2: priority moves one position per decision (not to the one after the grantee)
  parameter REGISTERED = 0,     // B3: the grant appears one cycle after the request (not in the same cycle)
  parameter INIT_LAST = 0,      // B4: after reset requester 0 counts as just granted (not as top priority)
  parameter DESCEND = 0         // out-of-hypothesis intent: search downward from the priority pointer
) (
  input clk,
  input rst,
  input [N-1:0] req,
  output [N-1:0] gnt
);
  localparam PW = $clog2(N);
  reg [PW-1:0] ptr;             // requester with the highest priority
  reg [N-1:0] last;             // decision made in the previous cycle
  reg [N-1:0] pick;
  reg [PW-1:0] pick_idx, idx;
  reg found;
  integer i;

  always @* begin
    pick = {N{1'b0}};
    pick_idx = {PW{1'b0}};
    found = 1'b0;
    for (i = 0; i < N; i = i + 1) begin
      idx = (DESCEND != 0) ? ptr - i : ptr + i;   // truncation to PW bits wraps around
      if (!found && req[idx]) begin
        pick[idx] = 1'b1;
        pick_idx = idx;
        found = 1'b1;
      end
    end
  end

  wire keep = (HOLD != 0) && |(last & req);
  wire [N-1:0] decide = keep ? last : pick;
  wire fresh = !keep && found;    // a new arbitration decision this cycle
  assign gnt = (REGISTERED != 0) ? last : decide;

  always @(posedge clk) begin
    if (rst) begin
      ptr <= (INIT_LAST != 0) ? 1 : 0;
      last <= {N{1'b0}};
    end else begin
      last <= decide;
      if (fresh) ptr <= (ROTATE_BY_ONE != 0) ? ptr + 1'b1 : pick_idx + 1'b1;
    end
  end
endmodule
