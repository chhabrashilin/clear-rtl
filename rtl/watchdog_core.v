// Watchdog whose underspecified behavior is selected by parameters.
// Spec given to the agent: "Assert timeout if kick has not been asserted for N cycles."
module watchdog_core #(
  parameter N = 8,
  parameter OFF_BY_ONE = 0,     // W1: "for N cycles" read as N idle cycles (0) or N+1 (1)
  parameter PULSE = 0           // W2: timeout is sticky until kick (0) or a one-cycle pulse that rearms (1)
) (
  input clk,
  input rst,
  input kick,
  output timeout
);
  localparam LIMIT = OFF_BY_ONE ? N + 1 : N;
  localparam CW = $clog2(N + 2) + 1;
  reg [CW-1:0] count;

  assign timeout = (count == LIMIT);

  always @(posedge clk) begin
    if (rst || kick) count <= 0;
    else if (count == LIMIT) count <= PULSE ? 0 : count;
    else count <= count + 1'b1;
  end
endmodule
