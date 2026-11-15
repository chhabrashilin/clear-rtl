// Reference readings (hidden intents) for the E13 specifications that are not covered by the pilot's own cores.
// Each parameter is one convention axis; every combination is one defensible reading of the specification.

// "Assert match when the input bit stream contains the sequence 1011."
module seqdet_ref #(parameter OVERLAP = 1, parameter MOORE = 0) (input clk, input rst, input din, output match);
  reg [2:0] h;  // last three bits, h[2] oldest
  wire hit = ({h, din} == 4'b1011);
  always @(posedge clk)
    if (rst) h <= 3'b000;
    else h <= (hit && OVERLAP == 0) ? 3'b000 : {h[1:0], din};
  reg hit_q;
  always @(posedge clk) if (rst) hit_q <= 1'b0; else hit_q <= hit;
  assign match = MOORE ? hit_q : hit;
endmodule

// "Collect 8 serial input bits into a byte. Assert valid when a complete byte is available on dout."
module s2p_ref #(parameter MSB_FIRST = 1, parameter REG_VALID = 1) (
  input clk, input rst, input din, input din_valid, output [7:0] dout, output valid);
  reg [7:0] sh;
  reg [2:0] cnt;
  wire [7:0] nsh = MSB_FIRST ? {sh[6:0], din} : {din, sh[7:1]};
  wire last = din_valid && (cnt == 3'd7);
  always @(posedge clk)
    if (rst) begin sh <= 8'd0; cnt <= 3'd0; end
    else if (din_valid) begin sh <= nsh; cnt <= cnt + 3'd1; end
  reg v_q;
  reg [7:0] d_q;
  always @(posedge clk)
    if (rst) begin v_q <= 1'b0; d_q <= 8'd0; end
    else begin v_q <= last; if (last) d_q <= nsh; end
  assign valid = REG_VALID ? v_q : last;
  assign dout = REG_VALID ? d_q : nsh;
endmodule

// "Generate a one-cycle pulse on rise whenever the input sig goes from 0 to 1."
module edge_ref #(parameter REGISTERED = 0, parameter RESET_EDGE = 1) (input clk, input rst, input sig, output rise);
  reg prev;
  always @(posedge clk) if (rst) prev <= (RESET_EDGE != 0) ? 1'b0 : 1'b1; else prev <= sig;
  wire r = sig & ~prev;
  reg r_q;
  always @(posedge clk) if (rst) r_q <= 1'b0; else r_q <= r;
  assign rise = REGISTERED ? r_q : r;
endmodule

// "A 4-bit counter counts up when en is high and is cleared when clr is high."
module counter_ref #(parameter SATURATE = 0, parameter IMMEDIATE_CLEAR = 0) (
  input clk, input rst, input en, input clr, output [3:0] count);
  reg [3:0] c;
  always @(posedge clk)
    if (rst || clr) c <= 4'd0;
    else if (en && !(SATURATE != 0 && c == 4'hf)) c <= c + 4'd1;
  assign count = (IMMEDIATE_CLEAR != 0 && clr) ? 4'd0 : c;
endmodule

// Controls: fully specified, one reading each.
module ctl_counter_ref (input clk, input rst, input en, output reg [3:0] count);
  always @(posedge clk) if (rst) count <= 4'd0; else if (en) count <= count + 4'd1;
endmodule

module ctl_reg_ref (input clk, input rst, input load, input [7:0] d, output reg [7:0] q);
  always @(posedge clk) if (rst) q <= 8'd0; else if (load) q <= d;
endmodule

module ctl_maj_ref (input clk, input rst, input a, input b, input c, output y);
  assign y = (a & b) | (a & c) | (b & c);
endmodule
