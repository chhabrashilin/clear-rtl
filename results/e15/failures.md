# E15 failures to annotate

## Prob034_dff8/haiku_0 (fail)

Hints: Hint: Output 'q' has 1 mismatches. First mismatch occurred at time 5.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  d   (8 bits)
 - output q   (8 bits)

The module should include 8 D flip-flops. All DFFs should be triggered by
the positive edge of clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input [7:0] d,
  output reg [7:0] q
);

  initial
    q = 8'h0;

  always @(posedge clk)
    q <= d;

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  [7:0] d,
    output reg [7:0] q
);

    always @(posedge clk) begin
        q <= d;
    end

endmodule
```

## Prob034_dff8/haiku_1 (fail)

Hints: Hint: Output 'q' has 1 mismatches. First mismatch occurred at time 5.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  d   (8 bits)
 - output q   (8 bits)

The module should include 8 D flip-flops. All DFFs should be triggered by
the positive edge of clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input [7:0] d,
  output reg [7:0] q
);

  initial
    q = 8'h0;

  always @(posedge clk)
    q <= d;

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  [7:0] d,
    output reg [7:0] q
);

    always @(posedge clk) begin
        q <= d;
    end

endmodule
```

## Prob034_dff8/sonnet_0 (fail)

Hints: Hint: Output 'q' has 1 mismatches. First mismatch occurred at time 5.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  d   (8 bits)
 - output q   (8 bits)

The module should include 8 D flip-flops. All DFFs should be triggered by
the positive edge of clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input [7:0] d,
  output reg [7:0] q
);

  initial
    q = 8'h0;

  always @(posedge clk)
    q <= d;

endmodule
```

Sample:

```verilog
module TopModule (
    input        clk,
    input  [7:0] d,
    output [7:0] q
);

    reg [7:0] q_reg;

    always @(posedge clk) begin
        q_reg <= d;
    end

    assign q = q_reg;

endmodule
```

## Prob053_m2014_q4d/haiku_0 (fail)

Hints: Hint: Output 'out' has 1 mismatches. First mismatch occurred at time 5.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  in
 - output out

The module should implement the following circuit: A D flip-flop takes as
input the output of a two-input XOR. The flip-flop is positive edge
triggered by clk, but there is no reset. The XOR takes as input 'in'
along with the output 'out' of the flip-flop.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input in,
  output logic out
);

  initial
    out = 0;

  always@(posedge clk) begin
    out <= in ^ out;
  end

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  in,
    output reg out
);

    always @(posedge clk) begin
        out <= in ^ out;
    end

endmodule
```

## Prob053_m2014_q4d/haiku_1 (fail)

Hints: Hint: Output 'out' has 1 mismatches. First mismatch occurred at time 5.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  in
 - output out

The module should implement the following circuit: A D flip-flop takes as
input the output of a two-input XOR. The flip-flop is positive edge
triggered by clk, but there is no reset. The XOR takes as input 'in'
along with the output 'out' of the flip-flop.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input in,
  output logic out
);

  initial
    out = 0;

  always@(posedge clk) begin
    out <= in ^ out;
  end

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  in,
    output reg out
);

    always @(posedge clk) begin
        out <= in ^ out;
    end

endmodule
```

## Prob053_m2014_q4d/sonnet_0 (fail)

Hints: Hint: Output 'out' has 1 mismatches. First mismatch occurred at time 5.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  in
 - output out

The module should implement the following circuit: A D flip-flop takes as
input the output of a two-input XOR. The flip-flop is positive edge
triggered by clk, but there is no reset. The XOR takes as input 'in'
along with the output 'out' of the flip-flop.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input in,
  output logic out
);

  initial
    out = 0;

  always@(posedge clk) begin
    out <= in ^ out;
  end

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  in,
    output out
);

    reg q;

    always @(posedge clk) begin
        q <= in ^ q;
    end

    assign out = q;

endmodule
```

## Prob066_edgecapture/haiku_1 (fail)

Hints: Hint: Output 'out' has 91 mismatches. First mismatch occurred at time 140.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  reset
 - input  in    (32 bits)
 - output out   (32 bits)

The module should examine each bit in the 32-bit input vector, and
capture when the input signal changes from 1 in one clock cycle to 0 the
next. "Capture" means that the output will remain 1 until the register is
reset (active high synchronous reset). Assume all sequential logic is
triggered on the positive edge of the clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input reset,
  input [31:0] in,
  output reg [31:0] out
);

  reg [31:0] d_last;

  always @(posedge clk) begin
    d_last <= in;
    if (reset)
      out <= '0;
    else
      out <= out | (~in & d_last);
  end

endmodule
```

Sample:

```verilog
module TopModule (
    input clk,
    input reset,
    input [31:0] in,
    output reg [31:0] out
);

    reg [31:0] in_prev;

    always @(posedge clk) begin
        if (reset) begin
            out     <= 32'b0;
            in_prev <= 32'b0;
        end else begin
            in_prev <= in;
            out     <= out | (in_prev & ~in);
        end
    end

endmodule
```

## Prob098_circuit7/haiku_1 (fail)

Hints: Hint: Output 'q' has 58 mismatches. First mismatch occurred at time 20.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  a
 - output q

This is a sequential circuit. Read the simulation waveforms to determine
what the circuit does, then implement it.

  time  clk a   q
  0ns   0   x   x
  5ns   1   0   x
  10ns  0   0   x
  15ns  1   0   1
  20ns  0   0   1
  25ns  1   0   1
  30ns  0   0   1
  35ns  1   1   1
  40ns  0   1   1
  45ns  1   1   0
  50ns  0   1   0
  55ns  1   1   0
  60ns  0   1   0
  65ns  1   1   0
  70ns  0   1   0
  75ns  1   1   0
  80ns  0   1   0
  85ns  1   1   0
  90ns  0   1   0

Assume all sequential logic is triggered on the positive edge of the
clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input a,
  output reg q
);

  always @(posedge clk)
    q <= ~a;

endmodule
```

Sample:

```verilog
module TopModule (
    input  wire clk,
    input  wire a,
    output reg  q
);

    reg r;

    always @(posedge clk) begin
        r <= ~a;
        q <= r;
    end

endmodule
```

## Prob098_circuit7/sonnet_0 (fail)

Hints: Hint: Output 'q' has 58 mismatches. First mismatch occurred at time 20.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  a
 - output q

This is a sequential circuit. Read the simulation waveforms to determine
what the circuit does, then implement it.

  time  clk a   q
  0ns   0   x   x
  5ns   1   0   x
  10ns  0   0   x
  15ns  1   0   1
  20ns  0   0   1
  25ns  1   0   1
  30ns  0   0   1
  35ns  1   1   1
  40ns  0   1   1
  45ns  1   1   0
  50ns  0   1   0
  55ns  1   1   0
  60ns  0   1   0
  65ns  1   1   0
  70ns  0   1   0
  75ns  1   1   0
  80ns  0   1   0
  85ns  1   1   0
  90ns  0   1   0

Assume all sequential logic is triggered on the positive edge of the
clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input a,
  output reg q
);

  always @(posedge clk)
    q <= ~a;

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  a,
    output q
);
    reg a_d;
    reg q_r;

    assign q = q_r;

    always @(posedge clk) begin
        a_d <= a;
        q_r <= ~a_d;
    end
endmodule
```

## Prob104_mt2015_muxdff/haiku_0 (fail)

Hints: Hint: Output 'Q' has 1 mismatches. First mismatch occurred at time 5.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  L
 - input  q_in
 - input  r_in
 - output Q

Consider this Verilog module "full_module":

  module full_module (
      input [2:0] r,
      input L,
      input clk,
      output reg [2:0] q);

    always @(posedge clk) begin
      if (L) begin
        q <= r;
      end else begin
        q <= {q[1] ^ q[2], q[0], q[2]};
      end
    end

  endmodule

Note that q[2:0] is three bits wide, representing three flip-flops that can be
loaded from r when L is asserted. You want to factor full_module into a hierarchical
design, flipflop and 2:1 multiplexer are in a submodule "TopModule", and that submodule
will be instantiated three times in full_module code. Create the submodule called "TopModule".
You do not have to provide the revised full_module.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input L,
  input q_in,
  input r_in,
  output reg Q
);

  initial Q=0;
  always @(posedge clk)
    Q <= L ? r_in : q_in;

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  L,
    input  q_in,
    input  r_in,
    output reg Q
);

    always @(posedge clk) begin
        if (L)
            Q <= r_in;
        else
            Q <= q_in;
    end

endmodule
```

## Prob104_mt2015_muxdff/haiku_1 (fail)

Hints: Hint: Output 'Q' has 1 mismatches. First mismatch occurred at time 5.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  L
 - input  q_in
 - input  r_in
 - output Q

Consider this Verilog module "full_module":

  module full_module (
      input [2:0] r,
      input L,
      input clk,
      output reg [2:0] q);

    always @(posedge clk) begin
      if (L) begin
        q <= r;
      end else begin
        q <= {q[1] ^ q[2], q[0], q[2]};
      end
    end

  endmodule

Note that q[2:0] is three bits wide, representing three flip-flops that can be
loaded from r when L is asserted. You want to factor full_module into a hierarchical
design, flipflop and 2:1 multiplexer are in a submodule "TopModule", and that submodule
will be instantiated three times in full_module code. Create the submodule called "TopModule".
You do not have to provide the revised full_module.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input L,
  input q_in,
  input r_in,
  output reg Q
);

  initial Q=0;
  always @(posedge clk)
    Q <= L ? r_in : q_in;

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  L,
    input  q_in,
    input  r_in,
    output reg Q
);

    wire mux_out;

    // 2:1 multiplexer: select r_in when L is asserted, otherwise q_in
    assign mux_out = L ? r_in : q_in;

    // D flip-flop
    always @(posedge clk) begin
        Q <= mux_out;
    end

endmodule
```

## Prob104_mt2015_muxdff/sonnet_0 (fail)

Hints: Hint: Output 'Q' has 1 mismatches. First mismatch occurred at time 5.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  L
 - input  q_in
 - input  r_in
 - output Q

Consider this Verilog module "full_module":

  module full_module (
      input [2:0] r,
      input L,
      input clk,
      output reg [2:0] q);

    always @(posedge clk) begin
      if (L) begin
        q <= r;
      end else begin
        q <= {q[1] ^ q[2], q[0], q[2]};
      end
    end

  endmodule

Note that q[2:0] is three bits wide, representing three flip-flops that can be
loaded from r when L is asserted. You want to factor full_module into a hierarchical
design, flipflop and 2:1 multiplexer are in a submodule "TopModule", and that submodule
will be instantiated three times in full_module code. Create the submodule called "TopModule".
You do not have to provide the revised full_module.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input L,
  input q_in,
  input r_in,
  output reg Q
);

  initial Q=0;
  always @(posedge clk)
    Q <= L ? r_in : q_in;

endmodule
```

Sample:

```verilog
module TopModule (
    input clk,
    input L,
    input q_in,
    input r_in,
    output reg Q
);

  always @(posedge clk) begin
    Q <= L ? r_in : q_in;
  end

endmodule
```

## Prob117_circuit9/haiku_0 (fail)

Hints: Hint: Output 'q' has 244 mismatches. First mismatch occurred at time 10.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  a
 - output q (3 bits)

The module implements a sequential circuit. Read the simulation waveforms
to determine what the circuit does, then implement it.

  time  clk a   q
  0ns   0   1   x
  5ns   1   1   4
  10ns  0   1   4
  15ns  1   1   4
  20ns  0   1   4
  25ns  1   1   4
  30ns  0   1   4
  35ns  1   1   4
  40ns  0   1   4
  45ns  1   0   4
  50ns  0   0   4
  55ns  1   0   5
  60ns  0   0   5
  65ns  1   0   6
  70ns  0   0   6
  75ns  1   0   0
  80ns  0   0   0
  85ns  1   0   1
  90ns  0   0   1
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input a,
  output reg [2:0] q
);

  always @(posedge clk)
    if (a)
      q <= 4;
    else if (q == 6)
      q <= 0;
    else
      q <= q + 1'b1;

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  a,
    output reg [2:0] q
);

    always @(posedge clk) begin
        if (!a) begin
            if (q == 3'd6)
                q <= 3'd0;
            else
                q <= q + 3'd1;
        end
    end

endmodule
```

## Prob127_lemmings1/sonnet_0 (fail)

Hints: Hint: Output 'walk_left' has 83 mismatches. First mismatch occurred at time 120.; Hint: Output 'walk_right' has 83 mismatches. First mismatch occurred at time 120.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  areset
 - input  bump_left
 - input  bump_right
 - output walk_left
 - output walk_right

The module should implement a simple game called Lemmings which involves
critters with fairly simple brains. So simple that we are going to model
it using a finite state machine. In the Lemmings' 2D world, Lemmings can
be in one of two states: walking left (walk_left is 1) or walking right
(walk_right is 1). It will switch directions if it hits an obstacle. In
particular, if a Lemming is bumped on the left (by receiving a 1 on
bump_left), it will walk right. If it's bumped on the right (by receiving
a 1 on bump_right), it will walk left. If it's bumped on both sides at
the same time, it will still switch directions.

The module should implement a Moore state machine with two states, two
inputs, and one output (internal to the module) that models this
behaviour. areset is positive edge triggered asynchronous resetting the
Lemming machine to walk left. Assume all sequential logic is triggered on
the positive edge of the clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input areset,
  input bump_left,
  input bump_right,
  output walk_left,
  output walk_right
);

  parameter WL=0, WR=1;
  reg state;
  reg next;

  always_comb begin
    case (state)
      WL: next = bump_left ? WR : WL;
      WR: next = bump_right ? WL: WR;
    endcase
  end

  always @(posedge clk, posedge areset) begin
    if (areset) state <= WL;
      else state <= next;
  end

  assign walk_left = (state==WL);
  assign walk_right = (state==WR);

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  areset,
    input  bump_left,
    input  bump_right,
    output walk_left,
    output walk_right
);

    localparam LEFT  = 1'b0;
    localparam RIGHT = 1'b1;

    reg state, next_state;

    always @(*) begin
        case (state)
            LEFT:    next_state = (bump_left || bump_right) ? RIGHT : LEFT;
            RIGHT:   next_state = (bump_left || bump_right) ? LEFT : RIGHT;
            default: next_state = LEFT;
        endcase
    end

    always @(posedge clk or posedge areset) begin
        if (areset)
            state <= LEFT;
        else
            state <= next_state;
    end

    assign walk_left  = (state == LEFT);
    assign walk_right = (state == RIGHT);

endmodule
```

## Prob137_fsm_serial/haiku_1 (fail)

Hints: Hint: Output 'done' has 72 mismatches. First mismatch occurred at time 100.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  reset
 - input  in
 - output done

In many (older) serial communications protocols, each data byte is sent
along with a start bit and a stop bit, to help the receiver delimit bytes
from the stream of bits. One common scheme is to use one start bit (0), 8
data bits, and 1 stop bit (1). The line is also at logic 1 when nothing
is being transmitted (idle).

Implement a finite state machine that will identify when bytes have been
correctly received when given a stream of bits. It needs to identify the
start bit, wait for all 8 data bits, then verify that the stop bit was
correct. If the stop bit does not appear when expected, the FSM must wait
until it finds a stop bit before attempting to receive the next byte.
Include a active-high synchronous reset. Note that the serial protocol
sends the least significant bit first.

Assume all sequential logic is triggered on the positive edge of the
clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input in,
  input reset,
  output done
);

  parameter B0=0, B1=1, B2=2, B3=3, B4=4, B5=5, B6=6, B7=7, START=8, STOP=9, DONE=10, ERR=11;
  reg [3:0] state;
  reg [3:0] next;

  always_comb begin
    case (state)
      START: next = in ? START : B0;  // start bit is 0
      B0: next = B1;
      B1: next = B2;
      B2: next = B3;
      B3: next = B4;
      B4: next = B5;
      B5: next = B6;
      B6: next = B7;
      B7: next = STOP;
      STOP: next = in ? DONE : ERR;  // stop bit is 1. Idle state is 1.
      DONE: next = in ? START : B0;
      ERR: next = in ? START : ERR;
    endcase
  end

  always @(posedge clk) begin
    if (reset) state <= START;
      else state <= next;
  end

  assign done = (state==DONE);

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  reset,
    input  in,
    output done
);

    localparam IDLE = 2'd0;
    localparam DATA = 2'd1;
    localparam STOP = 2'd2;
    localparam WAIT = 2'd3;

    reg [1:0] state, next;
    reg [2:0] cnt;

    // State and counter registers (synchronous, active-high reset)
    always @(posedge clk) begin
        if (reset) begin
            state <= IDLE;
            cnt   <= 3'd0;
        end else begin
            state <= next;
            case (state)
                IDLE:    cnt <= 3'd0;
                DATA:    cnt <= cnt + 3'd1;
                default: cnt <= cnt;
            endcase
        end
    end

    // Next-state logic
    always @(*) begin
        next = state;
        case (state)
            IDLE: if (!in) next = DATA;                    // start bit (0) detected
            DATA: if (cnt == 3'd7) next = STOP;            // all 8 data bits received
            STOP: next = in ? IDLE : WAIT;                 // stop bit valid or error
            WAIT: if (in) next = IDLE;                     // resync: wait for stop bit (1)
            default: next = IDLE;
        endcase
    end

    // Byte received correctly when stop bit is high in the STOP state
    assign done = (state == STOP) && in;

endmodule
```

## Prob137_fsm_serial/sonnet_0 (fail)

Hints: Hint: Output 'done' has 72 mismatches. First mismatch occurred at time 100.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  reset
 - input  in
 - output done

In many (older) serial communications protocols, each data byte is sent
along with a start bit and a stop bit, to help the receiver delimit bytes
from the stream of bits. One common scheme is to use one start bit (0), 8
data bits, and 1 stop bit (1). The line is also at logic 1 when nothing
is being transmitted (idle).

Implement a finite state machine that will identify when bytes have been
correctly received when given a stream of bits. It needs to identify the
start bit, wait for all 8 data bits, then verify that the stop bit was
correct. If the stop bit does not appear when expected, the FSM must wait
until it finds a stop bit before attempting to receive the next byte.
Include a active-high synchronous reset. Note that the serial protocol
sends the least significant bit first.

Assume all sequential logic is triggered on the positive edge of the
clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input in,
  input reset,
  output done
);

  parameter B0=0, B1=1, B2=2, B3=3, B4=4, B5=5, B6=6, B7=7, START=8, STOP=9, DONE=10, ERR=11;
  reg [3:0] state;
  reg [3:0] next;

  always_comb begin
    case (state)
      START: next = in ? START : B0;  // start bit is 0
      B0: next = B1;
      B1: next = B2;
      B2: next = B3;
      B3: next = B4;
      B4: next = B5;
      B5: next = B6;
      B6: next = B7;
      B7: next = STOP;
      STOP: next = in ? DONE : ERR;  // stop bit is 1. Idle state is 1.
      DONE: next = in ? START : B0;
      ERR: next = in ? START : ERR;
    endcase
  end

  always @(posedge clk) begin
    if (reset) state <= START;
      else state <= next;
  end

  assign done = (state==DONE);

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  reset,
    input  in,
    output done
);

    localparam IDLE  = 2'd0;
    localparam DATA  = 2'd1;
    localparam STOP  = 2'd2;
    localparam WAIT  = 2'd3;

    reg [1:0] state, next_state;
    reg [3:0] cnt;

    always @(posedge clk) begin
        if (reset) begin
            state <= IDLE;
            cnt   <= 4'd0;
        end else begin
            state <= next_state;
            if (state == DATA)
                cnt <= cnt + 4'd1;
            else
                cnt <= 4'd0;
        end
    end

    always @(*) begin
        next_state = state;
        case (state)
            IDLE: begin
                if (!in)
                    next_state = DATA;
            end
            DATA: begin
                if (cnt == 4'd7)
                    next_state = STOP;
            end
            STOP: begin
                if (in)
                    next_state = IDLE;
                else
                    next_state = WAIT;
            end
            WAIT: begin
                if (in)
                    next_state = IDLE;
            end
            default: next_state = IDLE;
        endcase
    end

    assign done = (state == STOP) && in;

endmodule
```

## Prob139_2013_q2bfsm/sonnet_0 (fail)

Hints: Hint: Output 'f' has 4 mismatches. First mismatch occurred at time 20.; Hint: Output 'g' has 26 mismatches. First mismatch occurred at time 60.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  resetn
 - input  x
 - input  y
 - output f
 - output g

Consider a finite state machine that is used to control some type of
motor. The FSM has inputs x and y, which come from the motor, and
produces outputs f and g, which control the motor. There is also a clock
input called clk and a reset input (synchronous, active low) called
resetn. The FSM has to work as follows. As long as the reset input is
asserted, the FSM stays in a beginning state, called state A. When the
reset signal is de-asserted, then after the next clock edge the FSM has
to set the output f to 1 for one clock cycle. Then, the FSM has to
monitor the x input. When x has produced the values 1, 0, 1 in three
successive clock cycles, then g should be set to 1 on the following clock
cycle. While maintaining g = 1 the FSM has to monitor the y input. If y
has the value 1 within at most two clock cycles, then the FSM should
maintain g = 1 permanently (that is, until reset). But if y does not
become 1 within two clock cycles, then the FSM should set g = 0
permanently (until reset). Assume all sequential logic is triggered on
the positive edge of the clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input resetn,
  input x,
  input y,
  output f,
  output g
);

  parameter A=0, B=1, S0=2, S1=3, S10=4, G1=5, G2=6, P0=7, P1=8;
  reg [3:0] state, next;

  always @(posedge clk) begin
    if (~resetn) state <= A;
    else state <= next;
  end

  always_comb begin
    case (state)
      A: next = B;
      B: next = S0;
      S0: next = x ? S1 : S0;
      S1: next = x ? S1 : S10;
      S10: next = x? G1 : S0;
      G1: next = y ? P1 : G2;
      G2: next = y ? P1 : P0;
      P0: next = P0;
      P1: next = P1;
      default: next = 'x;
    endcase
  end

  assign f = (state == B);
  assign g = (state == G1) || (state == G2) || (state == P1);

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  resetn,
    input  x,
    input  y,
    output f,
    output g
);

    localparam A  = 4'd0,  // reset state
               B  = 4'd1,  // f = 1
               C  = 4'd2,  // wait for x = 1
               D  = 4'd3,  // saw 1, wait for x = 0
               E  = 4'd4,  // saw 1,0, wait for x = 1
               F1 = 4'd5,  // g = 1, first y check
               H  = 4'd6,  // g = 1, second y check
               G1 = 4'd7,  // g = 1 permanently
               I  = 4'd8;  // g = 0 permanently

    reg [3:0] state, next;

    always @(*) begin
        case (state)
            A:  next = resetn ? B : A;
            B:  next = C;
            C:  next = x ? D : C;
            D:  next = x ? D : E;
            E:  next = x ? F1 : C;
            F1: next = y ? G1 : H;
            H:  next = y ? G1 : I;
            G1: next = G1;
            I:  next = I;
            default: next = A;
        endcase
    end

    always @(posedge clk) begin
        if (!resetn)
            state <= A;
        else
            state <= next;
    end

    assign f = (state == B);
    assign g = (state == F1) || (state == H) || (state == G1);

endmodule
```

## Prob142_lemmings2/haiku_1 (fail)

Hints: Hint: Output 'walk_left' has 20 mismatches. First mismatch occurred at time 110.; Hint: Output 'walk_right' has 14 mismatches. First mismatch occurred at time 160.; Hint: Output 'aaah' has no mismatches.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  areset
 - input  bump_left
 - input  bump_right
 - input  ground
 - output walk_left
 - output walk_right
 - output aaah

The game Lemmings involves critters with fairly simple brains. So simple
that we are going to model it using a finite state machine. In the
Lemmings' 2D world, Lemmings can be in one of two states: walking left
(walk_left is 1) or walking right (walk_right is 1). It will switch
directions if it hits an obstacle. In particular, if a Lemming is bumped
on the left (by receiving a 1 on bump_left), it will walk right. If it's
bumped on the right (by receiving a 1 on bump_right), it will walk left.
If it's bumped on both sides at the same time, it will still switch
directions.

In addition to walking left and right and changing direction when bumped,
when ground=0, the Lemming will fall and say "aaah!". When the ground
reappears (ground=1), the Lemming will resume walking in the same
direction as before the fall. Being bumped while falling does not affect
the walking direction, and being bumped in the same cycle as ground
disappears (but not yet falling), or when the ground reappears while
still falling, also does not affect the walking direction.

Implement a Moore state machine that models this behaviour. areset is
positive edge triggered asynchronous reseting the Lemming machine to walk
left. Assume all sequential logic is triggered on the positive edge of
the clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input areset,
  input bump_left,
  input bump_right,
  input ground,
  output walk_left,
  output walk_right,
  output aaah
);

  parameter WL=0, WR=1, FALLL=2, FALLR=3;
  reg [1:0] state;
  reg [1:0] next;

  always_comb begin
    case (state)
      WL: next = ground ? (bump_left ? WR : WL) : FALLL;
      WR: next = ground ? (bump_right ? WL: WR) : FALLR;
      FALLL: next = ground ? WL : FALLL;
      FALLR: next = ground ? WR : FALLR;
    endcase
  end

  always @(posedge clk, posedge areset) begin
    if (areset) state <= WL;
      else state <= next;
  end

  assign walk_left = (state==WL);
  assign walk_right = (state==WR);
  assign aaah = (state == FALLL) || (state == FALLR);

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  areset,
    input  bump_left,
    input  bump_right,
    input  ground,
    output walk_left,
    output walk_right,
    output aaah
);

    localparam WALK_LEFT  = 2'd0;
    localparam WALK_RIGHT = 2'd1;
    localparam FALL_LEFT  = 2'd2;
    localparam FALL_RIGHT = 2'd3;

    reg [1:0] state, next_state;

    // State register with positive-edge asynchronous reset to walk left
    always @(posedge clk or posedge areset) begin
        if (areset)
            state <= WALK_LEFT;
        else
            state <= next_state;
    end

    // Next-state logic
    always @(*) begin
        case (state)
            WALK_LEFT: begin
                if (!ground)
                    next_state = FALL_LEFT;
                else if (bump_left)
                    next_state = WALK_RIGHT;
                else
                    next_state = WALK_LEFT;
            end
            WALK_RIGHT: begin
                if (!ground)
                    next_state = FALL_RIGHT;
                else if (bump_right)
                    next_state = WALK_LEFT;
                else
                    next_state = WALK_RIGHT;
            end
            FALL_LEFT: begin
                if (ground)
                    next_state = WALK_LEFT;
                else
                    next_state = FALL_LEFT;
            end
            FALL_RIGHT: begin
                if (ground)
                    next_state = WALK_RIGHT;
                else
                    next_state = FALL_RIGHT;
            end
            default: next_state = WALK_LEFT;
        endcase
    end

    // Moore outputs depend only on current state
    assign walk_left  = (state == WALK_LEFT)  || (state == FALL_LEFT);
    assign walk_right = (state == WALK_RIGHT) || (state == FALL_RIGHT);
    assign aaah       = (state == FALL_LEFT)  || (state == FALL_RIGHT);

endmodule
```

## Prob146_fsm_serialdata/haiku_0 (fail)

Hints: Hint: Output 'out_byte' has no mismatches.; Hint: Output 'done' has 72 mismatches. First mismatch occurred at time 100.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  in
 - input  reset
 - output out_byte (8 bits)
 - output done

In many (older) serial communications protocols, each data byte is sent
along with a start bit and a stop bit, to help the receiver delimit bytes
from the stream of bits. One common scheme is to use one start bit (0), 8
data bits, and 1 stop bit (1). The line is also at logic 1 when nothing
is being transmitted (idle). Design a finite state machine that will
identify when bytes have been correctly received when given a stream of
bits. It needs to identify the start bit, wait for all 8 data bits, then
verify that the stop bit was correct. The module will also output the
correctly-received data byte. `out_byte` needs to be valid when `done` is
1, and is don't-care otherwise. If the stop bit does not appear when
expected, the FSM must wait until it finds a stop bit before attempting
to receive the next byte. Include a active-high synchronous reset. Note
that the serial protocol sends the least significant bit first. It should
assert done each time it finds a stop bit. Assume all sequential logic is
triggered on the positive edge of the clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input in,
  input reset,
  output [7:0] out_byte,
  output done
);

  parameter B0=0, B1=1, B2=2, B3=3, B4=4, B5=5, B6=6, B7=7, START=8, STOP=9, DONE=10, ERR=11;
  reg [3:0] state;
  reg [3:0] next;

  reg [9:0] byte_r;

  always_comb begin
    case (state)
      START: next = in ? START : B0;  // start bit is 0
      B0: next = B1;
      B1: next = B2;
      B2: next = B3;
      B3: next = B4;
      B4: next = B5;
      B5: next = B6;
      B6: next = B7;
      B7: next = STOP;
      STOP: next = in ? DONE : ERR;  // stop bit is 1. Idle state is 1.
      DONE: next = in ? START : B0;
      ERR: next = in ? START : ERR;
    endcase
  end

  always @(posedge clk) begin
    if (reset) state <= START;
      else state <= next;
  end

  always @(posedge clk) begin
    byte_r <= {in, byte_r[9:1]};
  end

  assign done = (state==DONE);
  assign out_byte = done ? byte_r[8:1] : 8'hx;

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  in,
    input  reset,
    output reg [7:0] out_byte,
    output done
);

    localparam IDLE = 2'd0, DATA = 2'd1, STOP = 2'd2, WAIT = 2'd3;

    reg [1:0] state, next_state;
    reg [2:0] bit_cnt;
    reg [7:0] shift_reg;

    assign done = (state == STOP) && in;

    // Next-state logic
    always @(*) begin
        next_state = state;
        case (state)
            IDLE: if (!in) next_state = DATA;
            DATA: if (bit_cnt == 3'd7) next_state = STOP;
            STOP: next_state = in ? IDLE : WAIT;
            WAIT: if (in) next_state = IDLE;
            default: next_state = IDLE;
        endcase
    end

    // State and datapath registers
    always @(posedge clk) begin
        if (reset) begin
            state     <= IDLE;
            bit_cnt   <= 3'd0;
            shift_reg <= 8'd0;
            out_byte  <= 8'd0;
        end else begin
            state <= next_state;
            case (state)
                IDLE: bit_cnt <= 3'd0;
                DATA: begin
                    // LSB first: shift right, new bit enters at MSB
                    shift_reg <= {in, shift_reg[7:1]};
                    bit_cnt   <= bit_cnt + 3'd1;
                end
                STOP: if (in) out_byte <= shift_reg;
                default: ;
            endcase
        end
    end

endmodule
```

## Prob146_fsm_serialdata/sonnet_0 (fail)

Hints: Hint: Output 'out_byte' has no mismatches.; Hint: Output 'done' has 72 mismatches. First mismatch occurred at time 100.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  in
 - input  reset
 - output out_byte (8 bits)
 - output done

In many (older) serial communications protocols, each data byte is sent
along with a start bit and a stop bit, to help the receiver delimit bytes
from the stream of bits. One common scheme is to use one start bit (0), 8
data bits, and 1 stop bit (1). The line is also at logic 1 when nothing
is being transmitted (idle). Design a finite state machine that will
identify when bytes have been correctly received when given a stream of
bits. It needs to identify the start bit, wait for all 8 data bits, then
verify that the stop bit was correct. The module will also output the
correctly-received data byte. `out_byte` needs to be valid when `done` is
1, and is don't-care otherwise. If the stop bit does not appear when
expected, the FSM must wait until it finds a stop bit before attempting
to receive the next byte. Include a active-high synchronous reset. Note
that the serial protocol sends the least significant bit first. It should
assert done each time it finds a stop bit. Assume all sequential logic is
triggered on the positive edge of the clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input in,
  input reset,
  output [7:0] out_byte,
  output done
);

  parameter B0=0, B1=1, B2=2, B3=3, B4=4, B5=5, B6=6, B7=7, START=8, STOP=9, DONE=10, ERR=11;
  reg [3:0] state;
  reg [3:0] next;

  reg [9:0] byte_r;

  always_comb begin
    case (state)
      START: next = in ? START : B0;  // start bit is 0
      B0: next = B1;
      B1: next = B2;
      B2: next = B3;
      B3: next = B4;
      B4: next = B5;
      B5: next = B6;
      B6: next = B7;
      B7: next = STOP;
      STOP: next = in ? DONE : ERR;  // stop bit is 1. Idle state is 1.
      DONE: next = in ? START : B0;
      ERR: next = in ? START : ERR;
    endcase
  end

  always @(posedge clk) begin
    if (reset) state <= START;
      else state <= next;
  end

  always @(posedge clk) begin
    byte_r <= {in, byte_r[9:1]};
  end

  assign done = (state==DONE);
  assign out_byte = done ? byte_r[8:1] : 8'hx;

endmodule
```

Sample:

```verilog
module TopModule (
    input        clk,
    input        in,
    input        reset,
    output [7:0] out_byte,
    output       done
);

    localparam IDLE  = 2'd0;
    localparam DATA  = 2'd1;
    localparam STOP  = 2'd2;
    localparam WAIT  = 2'd3;

    reg [1:0] state;
    reg [3:0] cnt;
    reg [7:0] shift;
    reg [7:0] data_reg;

    assign done     = (state == STOP) && in;
    assign out_byte = data_reg;

    always @(posedge clk) begin
        if (reset) begin
            state    <= IDLE;
            cnt      <= 4'd0;
            shift    <= 8'd0;
            data_reg <= 8'd0;
        end else begin
            case (state)
                IDLE: begin
                    if (!in) begin
                        state <= DATA;
                        cnt   <= 4'd0;
                    end
                end
                DATA: begin
                    shift <= {in, shift[7:1]};
                    if (cnt == 4'd7) begin
                        state <= STOP;
                        cnt   <= 4'd0;
                    end else begin
                        cnt <= cnt + 4'd1;
                    end
                end
                STOP: begin
                    if (in) begin
                        data_reg <= shift;
                        state    <= IDLE;
                    end else begin
                        state <= WAIT;
                    end
                end
                WAIT: begin
                    if (in)
                        state <= IDLE;
                end
                default: state <= IDLE;
            endcase
        end
    end

endmodule
```

## Prob147_circuit10/haiku_0 (fail)

Hints: Hint: Output 'q' has 8 mismatches. First mismatch occurred at time 60.; Hint: Output 'state' has no mismatches.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  a
 - input  b
 - output q
 - output state

The module should implement a sequential circuit. The circuit consists of
combinational logic and one bit of memory (i.e., one flip-flop). The
output of the flip-flop has been made observable through the output
state. Assume all sequential logic is triggered on the positive edge of
the clock.

Read the simulation waveforms to determine what the circuit does, then
implement it.

  time   clk a   b   state q
  0ns    0   1   x   x     x
  5ns    1   1   x   x     x
  10ns   0   0   0   x     x
  15ns   1   0   0   0     0
  20ns   0   0   0   0     0
  25ns   1   0   0   0     0
  30ns   0   0   0   0     0
  35ns   1   0   0   0     0
  40ns   0   0   0   0     0
  45ns   1   0   1   0     1
  50ns   0   0   1   0     1
  55ns   1   1   0   0     1
  60ns   0   1   0   0     1
  65ns   1   1   1   0     0
  70ns   0   1   1   0     0
  75ns   1   0   0   1     1
  80ns   0   0   0   1     1
  85ns   1   1   1   0     0
  90ns   0   1   1   0     0
  95ns   1   1   1   1     1
  100ns  0   1   1   1     1
  105ns  1   1   1   1     1
  110ns  0   1   1   1     1
  115ns  1   1   0   1     0
  120ns  0   1   0   1     0
  125ns  1   0   1   1     0
  130ns  0   0   1   1     0
  135ns  1   0   0   1     1
  140ns  0   0   0   1     1
  145ns  1   0   0   0     0
  150ns  0   0   0   0     0
  155ns  1   0   0   0     0
  160ns  0   0   0   0     0
  165ns  1   0   0   0     0
  170ns  0   0   0   0     0
  175ns  1   0   0   0     0
  180ns  0   0   0   0     0
  185ns  1   0   0   0     0
  190ns  0   0   0   0     0
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input a,
  input b,
  output q,
  output state
);

  reg c;
  always @(posedge clk)
    c <= a&b | a&c | b&c;

  assign q = a^b^c;
  assign state = c;

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  a,
    input  b,
    output q,
    output reg state
);

    // Next state is the majority of (a, b, state)
    always @(posedge clk) begin
        state <= (a & b) | (a & state) | (b & state);
    end

    // Combinational output depends on the current state
    assign q = state ? ~(a ^ b) : (b & ~a);

endmodule
```

## Prob147_circuit10/haiku_1 (fail)

Hints: Hint: Output 'q' has 8 mismatches. First mismatch occurred at time 60.; Hint: Output 'state' has no mismatches.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  a
 - input  b
 - output q
 - output state

The module should implement a sequential circuit. The circuit consists of
combinational logic and one bit of memory (i.e., one flip-flop). The
output of the flip-flop has been made observable through the output
state. Assume all sequential logic is triggered on the positive edge of
the clock.

Read the simulation waveforms to determine what the circuit does, then
implement it.

  time   clk a   b   state q
  0ns    0   1   x   x     x
  5ns    1   1   x   x     x
  10ns   0   0   0   x     x
  15ns   1   0   0   0     0
  20ns   0   0   0   0     0
  25ns   1   0   0   0     0
  30ns   0   0   0   0     0
  35ns   1   0   0   0     0
  40ns   0   0   0   0     0
  45ns   1   0   1   0     1
  50ns   0   0   1   0     1
  55ns   1   1   0   0     1
  60ns   0   1   0   0     1
  65ns   1   1   1   0     0
  70ns   0   1   1   0     0
  75ns   1   0   0   1     1
  80ns   0   0   0   1     1
  85ns   1   1   1   0     0
  90ns   0   1   1   0     0
  95ns   1   1   1   1     1
  100ns  0   1   1   1     1
  105ns  1   1   1   1     1
  110ns  0   1   1   1     1
  115ns  1   1   0   1     0
  120ns  0   1   0   1     0
  125ns  1   0   1   1     0
  130ns  0   0   1   1     0
  135ns  1   0   0   1     1
  140ns  0   0   0   1     1
  145ns  1   0   0   0     0
  150ns  0   0   0   0     0
  155ns  1   0   0   0     0
  160ns  0   0   0   0     0
  165ns  1   0   0   0     0
  170ns  0   0   0   0     0
  175ns  1   0   0   0     0
  180ns  0   0   0   0     0
  185ns  1   0   0   0     0
  190ns  0   0   0   0     0
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input a,
  input b,
  output q,
  output state
);

  reg c;
  always @(posedge clk)
    c <= a&b | a&c | b&c;

  assign q = a^b^c;
  assign state = c;

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  a,
    input  b,
    output q,
    output state
);

    reg state_reg;

    // Flip-flop: next state is the majority of (a, b, state),
    // i.e., the carry-out of a full adder.
    always @(posedge clk) begin
        state_reg <= (a & b) | (a & state_reg) | (b & state_reg);
    end

    assign state = state_reg;

    // Combinational output depends on the state and the current inputs.
    assign q = state_reg ? ~(a ^ b) : (~a & b);

endmodule
```

## Prob149_ece241_2013_q4/haiku_0 (fail)

Hints: Hint: Output 'fr2' has no mismatches.; Hint: Output 'fr1' has no mismatches.; Hint: Output 'fr0' has no mismatches.; Hint: Output 'dfr' has 1171 mismatches. First mismatch occurred at time 30.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  reset
 - input  s (3 bits)
 - output fr2
 - output fr1
 - output fr0
 - output dfr

A large reservior of water serves several users. In order to keep the
level of water succificently high, three sensors are placed vertically at
5-inch intervals. When the water level is above the highest sensor s[2],
the input flow rate should be zero. When the level is below the lowest
sensor s[0], the flow rate should be at maximum (both Nominal flow valve
and Supplemental flow valve opened). The flow rate when the level is
between the upper and lower sensors is determined by two factors: the
water level and the level previous to the last sensor change. Each water
level has a nominal flow rate associated with it as show in the table
below. If the sensor change indicates that the previous level was lower
than the current level, the flow rate should be increased by opening the
Supplemental flow valve (controlled by dfr).

  Water Level           | Sensors Asserted | Nominal Flow Rate Inputs to be Asserted
  Above s[2]            | s[0], s[1], s[2] | None
  Between s[2] and s[1] | s[0], s[1]       | fr0
  Between s[1] and s[0] | s[0]             | fr0, fr1
  Below s[0]            | None             | fr0, fr1, fr2

Also include an active-high synchronous reset that resets the state
machine to a state equivalent to if the water level had been low for a
long time (no sensors asserted, and all four outputs asserted).
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input reset,
  input [2:0] s,
  output reg fr2,
  output reg fr1,
  output reg fr0,
  output reg dfr
);

  parameter A2=0, B1=1, B2=2, C1=3, C2=4, D1=5;
  reg [2:0] state, next;

  always @(posedge clk) begin
    if (reset) state <= A2;
    else state <= next;
  end

  always@(*) begin
    case (state)
      A2: next = s[0] ? B1 : A2;
      B1: next = s[1] ? C1 : (s[0] ? B1 : A2);
      B2: next = s[1] ? C1 : (s[0] ? B2 : A2);
      C1: next = s[2] ? D1 : (s[1] ? C1 : B2);
      C2: next = s[2] ? D1 : (s[1] ? C2 : B2);
      D1: next = s[2] ? D1 : C2;
      default: next = 'x;
    endcase
  end
  reg [3:0] fr;
  assign {fr2, fr1, fr0, dfr} = fr;
  always_comb begin
    case (state)
      A2: fr = 4'b1111;
      B1: fr = 4'b0110;
      B2: fr = 4'b0111;
      C1: fr = 4'b0010;
      C2: fr = 4'b0011;
      D1: fr = 4'b0000;
      default: fr = 'x;
    endcase
  end

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  reset,
    input  [2:0] s,
    output fr2,
    output fr1,
    output fr0,
    output dfr
);

    // Water level code: number of sensors asserted (0 = below s[0], 3 = above s[2])
    reg  [1:0] lvl;
    // Supplemental-valve flag: set when the level last rose, cleared when it last fell
    reg        rose;

    wire [1:0] new_lvl = {1'b0, s[0]} + {1'b0, s[1]} + {1'b0, s[2]};

    always @(posedge clk) begin
        if (reset) begin
            lvl  <= 2'd0;   // as if the level had been low for a long time
            rose <= 1'b1;
        end else begin
            lvl <= new_lvl;
            if (new_lvl > lvl)
                rose <= 1'b1;   // level increased -> open supplemental valve
            else if (new_lvl < lvl)
                rose <= 1'b0;   // level decreased
            // no sensor change: hold rose
        end
    end

    // Nominal flow valves
    assign fr0 = (lvl != 2'd3);   // any level below the highest sensor
    assign fr1 = (lvl < 2'd2);    // below the middle sensor
    assign fr2 = (lvl == 2'd0);   // below the lowest sensor

    // Supplemental flow valve
    assign dfr = (lvl == 2'd0) | (rose & (lvl != 2'd3));

endmodule
```

## Prob149_ece241_2013_q4/haiku_1 (fail)

Hints: Hint: Output 'fr2' has 312 mismatches. First mismatch occurred at time 10.; Hint: Output 'fr1' has 288 mismatches. First mismatch occurred at time 120.; Hint: Output 'fr0' has 273 mismatches. First mismatch occurred at time 130.; Hint: Output 'dfr' has 1446 mismatches. First mismatch occurred at time 30.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  reset
 - input  s (3 bits)
 - output fr2
 - output fr1
 - output fr0
 - output dfr

A large reservior of water serves several users. In order to keep the
level of water succificently high, three sensors are placed vertically at
5-inch intervals. When the water level is above the highest sensor s[2],
the input flow rate should be zero. When the level is below the lowest
sensor s[0], the flow rate should be at maximum (both Nominal flow valve
and Supplemental flow valve opened). The flow rate when the level is
between the upper and lower sensors is determined by two factors: the
water level and the level previous to the last sensor change. Each water
level has a nominal flow rate associated with it as show in the table
below. If the sensor change indicates that the previous level was lower
than the current level, the flow rate should be increased by opening the
Supplemental flow valve (controlled by dfr).

  Water Level           | Sensors Asserted | Nominal Flow Rate Inputs to be Asserted
  Above s[2]            | s[0], s[1], s[2] | None
  Between s[2] and s[1] | s[0], s[1]       | fr0
  Between s[1] and s[0] | s[0]             | fr0, fr1
  Below s[0]            | None             | fr0, fr1, fr2

Also include an active-high synchronous reset that resets the state
machine to a state equivalent to if the water level had been low for a
long time (no sensors asserted, and all four outputs asserted).
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input reset,
  input [2:0] s,
  output reg fr2,
  output reg fr1,
  output reg fr0,
  output reg dfr
);

  parameter A2=0, B1=1, B2=2, C1=3, C2=4, D1=5;
  reg [2:0] state, next;

  always @(posedge clk) begin
    if (reset) state <= A2;
    else state <= next;
  end

  always@(*) begin
    case (state)
      A2: next = s[0] ? B1 : A2;
      B1: next = s[1] ? C1 : (s[0] ? B1 : A2);
      B2: next = s[1] ? C1 : (s[0] ? B2 : A2);
      C1: next = s[2] ? D1 : (s[1] ? C1 : B2);
      C2: next = s[2] ? D1 : (s[1] ? C2 : B2);
      D1: next = s[2] ? D1 : C2;
      default: next = 'x;
    endcase
  end
  reg [3:0] fr;
  assign {fr2, fr1, fr0, dfr} = fr;
  always_comb begin
    case (state)
      A2: fr = 4'b1111;
      B1: fr = 4'b0110;
      B2: fr = 4'b0111;
      C1: fr = 4'b0010;
      C2: fr = 4'b0011;
      D1: fr = 4'b0000;
      default: fr = 'x;
    endcase
  end

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  reset,
    input  [2:0] s,
    output fr2,
    output fr1,
    output fr0,
    output dfr
);

    // State: previously observed sensor pattern and the supplemental-valve state
    reg [2:0] s_prev;
    reg       dfr_r;

    // Water level (0..3) = number of asserted sensors (thermometer code)
    wire [1:0] lvl_now  = {1'b0, s[0]}      + {1'b0, s[1]}      + {1'b0, s[2]};
    wire [1:0] lvl_prev = {1'b0, s_prev[0]} + {1'b0, s_prev[1]} + {1'b0, s_prev[2]};

    // A sensor change occurred; if the level rose, open the supplemental valve
    wire changed   = (s != s_prev);
    wire rising    = (lvl_now > lvl_prev);
    wire dfr_next  = changed ? rising : dfr_r;

    // Nominal flow valves based on the current water level
    assign fr0 = ~s[2];   // levels 0,1,2 -> open
    assign fr1 = ~s[1];   // levels 0,1   -> open
    assign fr2 = ~s[0];   // level 0      -> open

    // Supplemental flow valve
    assign dfr = dfr_next;

    always @(posedge clk) begin
        if (reset) begin
            // Equivalent to a long-time low water level: no sensors asserted,
            // supplemental valve asserted
            s_prev <= 3'b000;
            dfr_r  <= 1'b1;
        end else begin
            s_prev <= s;
            dfr_r  <= dfr_next;
        end
    end

endmodule
```

## Prob149_ece241_2013_q4/sonnet_0 (fail)

Hints: Hint: Output 'fr2' has no mismatches.; Hint: Output 'fr1' has no mismatches.; Hint: Output 'fr0' has no mismatches.; Hint: Output 'dfr' has 1171 mismatches. First mismatch occurred at time 30.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  reset
 - input  s (3 bits)
 - output fr2
 - output fr1
 - output fr0
 - output dfr

A large reservior of water serves several users. In order to keep the
level of water succificently high, three sensors are placed vertically at
5-inch intervals. When the water level is above the highest sensor s[2],
the input flow rate should be zero. When the level is below the lowest
sensor s[0], the flow rate should be at maximum (both Nominal flow valve
and Supplemental flow valve opened). The flow rate when the level is
between the upper and lower sensors is determined by two factors: the
water level and the level previous to the last sensor change. Each water
level has a nominal flow rate associated with it as show in the table
below. If the sensor change indicates that the previous level was lower
than the current level, the flow rate should be increased by opening the
Supplemental flow valve (controlled by dfr).

  Water Level           | Sensors Asserted | Nominal Flow Rate Inputs to be Asserted
  Above s[2]            | s[0], s[1], s[2] | None
  Between s[2] and s[1] | s[0], s[1]       | fr0
  Between s[1] and s[0] | s[0]             | fr0, fr1
  Below s[0]            | None             | fr0, fr1, fr2

Also include an active-high synchronous reset that resets the state
machine to a state equivalent to if the water level had been low for a
long time (no sensors asserted, and all four outputs asserted).
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input reset,
  input [2:0] s,
  output reg fr2,
  output reg fr1,
  output reg fr0,
  output reg dfr
);

  parameter A2=0, B1=1, B2=2, C1=3, C2=4, D1=5;
  reg [2:0] state, next;

  always @(posedge clk) begin
    if (reset) state <= A2;
    else state <= next;
  end

  always@(*) begin
    case (state)
      A2: next = s[0] ? B1 : A2;
      B1: next = s[1] ? C1 : (s[0] ? B1 : A2);
      B2: next = s[1] ? C1 : (s[0] ? B2 : A2);
      C1: next = s[2] ? D1 : (s[1] ? C1 : B2);
      C2: next = s[2] ? D1 : (s[1] ? C2 : B2);
      D1: next = s[2] ? D1 : C2;
      default: next = 'x;
    endcase
  end
  reg [3:0] fr;
  assign {fr2, fr1, fr0, dfr} = fr;
  always_comb begin
    case (state)
      A2: fr = 4'b1111;
      B1: fr = 4'b0110;
      B2: fr = 4'b0111;
      C1: fr = 4'b0010;
      C2: fr = 4'b0011;
      D1: fr = 4'b0000;
      default: fr = 'x;
    endcase
  end

endmodule
```

Sample:

```verilog
module TopModule (
    input clk,
    input reset,
    input [2:0] s,
    output fr2,
    output fr1,
    output fr0,
    output dfr
);

    reg [1:0] level;
    reg       dfr_reg;
    reg [1:0] new_level;

    always @(*) begin
        case (s)
            3'b000: new_level = 2'd0;
            3'b001: new_level = 2'd1;
            3'b011: new_level = 2'd2;
            3'b111: new_level = 2'd3;
            default: new_level = level;
        endcase
    end

    always @(posedge clk) begin
        if (reset) begin
            level   <= 2'd0;
            dfr_reg <= 1'b1;
        end else begin
            level <= new_level;
            if (new_level > level)
                dfr_reg <= 1'b1;
            else if (new_level < level)
                dfr_reg <= 1'b0;
        end
    end

    assign fr2 = (level == 2'd0);
    assign fr1 = (level <= 2'd1);
    assign fr0 = (level <= 2'd2);
    assign dfr = (level == 2'd0) ? 1'b1 :
                 (level == 2'd3) ? 1'b0 : dfr_reg;

endmodule
```

## Prob151_review2015_fsm/haiku_0 (fail)

Hints: Hint: Output 'shift_ena' has 128 mismatches. First mismatch occurred at time 90.; Hint: Output 'counting' has 224 mismatches. First mismatch occurred at time 130.; Hint: Output 'done' has 160 mismatches. First mismatch occurred at time 12060.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  reset
 - input  data
 - input  done_counting
 - input  ack
 - output shift_ena
 - output counting
 - output done

The module should implement a timer that:

  (1) is started when a particular pattern (1101) is detected,
  (2) shifts in 4 more bits to determine the duration to delay,
  (3) waits for the counters to finish counting, and
  (4) notifies the user and waits for the user to acknowledge the timer.

In this problem, implement just the finite-state machine that controls
the timer. The data path (counters and some comparators) are not included
here.

The serial data is available on the data input pin. When the pattern 1101
is received, the state machine must then assert output shift_ena for
exactly 4 clock cycles. After that, the state machine asserts its
counting output to indicate it is waiting for the counters, and waits
until input done_counting is high.At that point, the state machine must
assert done to notify the user the timer has timed out, and waits until
input ack is 1 before being reset to look for the next occurrence of the
start sequence (1101). The state machine should have a active high
synchronous reset, setting the state to where it begins searching for the
input sequence 1101. Assume all sequential logic is triggered on the
positive edge of the clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input reset,
  input data,
  output reg shift_ena,
  output reg counting,
  input done_counting,
  output reg done,
  input ack
);

  typedef enum logic[3:0] {
    S, S1, S11, S110, B0, B1, B2, B3, Count, Wait
  } States;

  States state, next;

  always_comb begin
    case (state)
      S: next = States'(data ? S1: S);
      S1: next = States'(data ? S11: S);
      S11: next = States'(data ? S11 : S110);
      S110: next = States'(data ? B0 : S);
      B0: next = B1;
      B1: next = B2;
      B2: next = B3;
      B3: next = Count;
      Count: next = States'(done_counting ? Wait : Count);
      Wait: next = States'(ack ? S : Wait);
      default: next = States'(4'bx);
    endcase
  end

  always @(posedge clk) begin
    if (reset) state <= S;
    else state <= next;
  end

  always_comb begin
    shift_ena = 0; counting = 0; done = 0;
    if (state == B0 || state == B1 || state == B2 || state == B3)
      shift_ena = 1;
    if (state == Count)
      counting = 1;
    if (state == Wait)
      done = 1;

    if (|state === 1'bx) begin
      {shift_ena, counting, done} = 'x;
    end

  end

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  reset,
    input  data,
    input  done_counting,
    input  ack,
    output shift_ena,
    output counting,
    output done
);

    // State encoding
    localparam [3:0] S_IDLE   = 4'd0,   // searching, no prefix matched
                     S_1      = 4'd1,   // matched "1"
                     S_11     = 4'd2,   // matched "11"
                     S_110    = 4'd3,   // matched "110"
                     S_1101   = 4'd4,   // matched "1101" (start pattern found)
                     S_SHIFT0 = 4'd5,   // shift_ena cycle 1 of 4
                     S_SHIFT1 = 4'd6,   // shift_ena cycle 2 of 4
                     S_SHIFT2 = 4'd7,   // shift_ena cycle 3 of 4
                     S_SHIFT3 = 4'd8,   // shift_ena cycle 4 of 4
                     S_COUNT  = 4'd9,   // waiting for counters
                     S_DONE   = 4'd10;  // notify user, wait for ack

    reg [3:0] state, next_state;

    // State register with synchronous active-high reset
    always @(posedge clk) begin
        if (reset)
            state <= S_IDLE;
        else
            state <= next_state;
    end

    // Next-state logic
    always @(*) begin
        next_state = state;
        case (state)
            S_IDLE:   next_state = data ? S_1   : S_IDLE;
            S_1:      next_state = data ? S_11  : S_IDLE;
            S_11:     next_state = data ? S_11  : S_110;
            S_110:    next_state = data ? S_1101 : S_IDLE;
            S_1101:   next_state = S_SHIFT0;
            S_SHIFT0: next_state = S_SHIFT1;
            S_SHIFT1: next_state = S_SHIFT2;
            S_SHIFT2: next_state = S_SHIFT3;
            S_SHIFT3: next_state = S_COUNT;
            S_COUNT:  next_state = done_counting ? S_DONE : S_COUNT;
            S_DONE:   next_state = ack ? S_IDLE : S_DONE;
            default:  next_state = S_IDLE;
        endcase
    end

    // Output logic
    assign shift_ena = (state == S_SHIFT0) || (state == S_SHIFT1) ||
                       (state == S_SHIFT2) || (state == S_SHIFT3);
    assign counting  = (state == S_COUNT);
    assign done      = (state == S_DONE);

endmodule
```

## Prob155_lemmings4/haiku_0 (fail)

Hints: Hint: Output 'walk_left' has 12 mismatches. First mismatch occurred at time 580.; Hint: Output 'walk_right' has 32 mismatches. First mismatch occurred at time 600.; Hint: Output 'aaah' has 10 mismatches. First mismatch occurred at time 690.; Hint: Output 'digging' has 22 mismatches. First mismatch occurred at time 620.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  areset
 - input  bump_left
 - input  bump_right
 - input  ground
 - input  dig
 - output walk_left
 - output walk_right
 - output aaah
 - output digging

The game Lemmings involves critters with fairly simple brains. So simple
that we are going to model it using a finite state machine. In the
Lemmings' 2D world, Lemmings can be in one of two states: walking left
(walk_left is 1) or walking right (walk_right is 1). It will switch
directions if it hits an obstacle. In particular, if a Lemming is bumped
on the left (by receiving a 1 on bump_left), it will walk right. If it's
bumped on the right (by receiving a 1 on bump_right), it will walk left.
If it's bumped on both sides at the same time, it will still switch
directions.

In addition to walking left and right and changing direction when bumped,
when ground=0, the Lemming will fall and say ""aaah!"". When the ground
reappears (ground=1), the Lemming will resume walking in the same
direction as before the fall. Being bumped while falling does not affect
the walking direction, and being bumped in the same cycle as ground
disappears (but not yet falling), or when the ground reappears while
still falling, also does not affect the walking direction.

In addition to walking and falling, Lemmings can sometimes be told to do
useful things, like dig (it starts digging when dig=1). A Lemming can dig
if it is currently walking on ground (ground=1 and not falling), and will
continue digging until it reaches the other side (ground=0). At that
point, since there is no ground, it will fall (aaah!), then continue
walking in its original direction once it hits ground again. As with
falling, being bumped while digging has no effect, and being told to dig
when falling or when there is no ground is ignored. (In other words, a
walking Lemming can fall, dig, or switch directions. If more than one of
these conditions are satisfied, fall has higher precedence than dig,
which has higher precedence than switching directions.)

Although Lemmings can walk, fall, and dig, Lemmings aren't invulnerable.
If a Lemming falls for too long then hits the ground, it can splatter. In
particular, if a Lemming falls for more than 20 clock cycles then hits
the ground, it will splatter and cease walking, falling, or digging (all
4 outputs become 0), forever (Or until the FSM gets reset). There is no
upper limit on how far a Lemming can fall before hitting the ground.
Lemmings only splatter when hitting the ground; they do not splatter in
mid-air.

Implement a Moore state machine that models this behaviour. areset is
positive edge triggered asynchronous reseting the Lemming machine to walk
left.

Assume all sequential logic is triggered on the positive edge of the
clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input areset,
  input bump_left,
  input bump_right,
  input ground,
  input dig,
  output walk_left,
  output walk_right,
  output aaah,
  output digging
);

  parameter WL=0, WR=1, FALLL=2, FALLR=3, DIGL=4, DIGR=5, DEAD=6;
  reg [2:0] state;
  reg [2:0] next;

  reg [4:0] fall_counter;

  always_comb begin
    case (state)
      WL: if (!ground) next = FALLL;
        else if (dig) next = DIGL;
        else if (bump_left) next = WR;
        else next = WL;
      WR:
        if (!ground) next = FALLR;
        else if (dig) next = DIGR;
        else if (bump_right) next = WL;
        else next = WR;
      FALLL: next = ground ? (fall_counter >= 20 ? DEAD : WL) : FALLL;
      FALLR: next = ground ? (fall_counter >= 20 ? DEAD : WR) : FALLR;
      DIGL: next = ground ? DIGL : FALLL;
      DIGR: next = ground ? DIGR : FALLR;
      DEAD: next = DEAD;
    endcase
  end

  always @(posedge clk, posedge areset) begin
    if (areset) state <= WL;
      else state <= next;
  end

  always @(posedge clk) begin
    if (state == FALLL || state == FALLR) begin
      if (fall_counter < 20)
        fall_counter <= fall_counter + 1'b1;
    end
    else
      fall_counter <= 0;
  end

  assign walk_left = (state==WL);
  assign walk_right = (state==WR);
  assign aaah = (state == FALLL) || (state == FALLR);
  assign digging = (state == DIGL) || (state == DIGR);

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  areset,
    input  bump_left,
    input  bump_right,
    input  ground,
    input  dig,
    output walk_left,
    output walk_right,
    output aaah,
    output digging
);

    localparam [2:0] WL = 3'd0,  // walking left
                     WR = 3'd1,  // walking right
                     FL = 3'd2,  // falling, will resume walking left
                     FR = 3'd3,  // falling, will resume walking right
                     DL = 3'd4,  // digging, direction left
                     DR = 3'd5,  // digging, direction right
                     SP = 3'd6;  // splattered (terminal until reset)

    reg [2:0] state, next_state;
    reg [4:0] fall_cnt;  // counts cycles spent falling (saturates at 31)

    // State register with asynchronous positive-edge reset
    always @(posedge clk or posedge areset) begin
        if (areset) begin
            state    <= WL;
            fall_cnt <= 5'd0;
        end else begin
            state <= next_state;
            if (state == FL || state == FR) begin
                if (!ground && fall_cnt != 5'd31)
                    fall_cnt <= fall_cnt + 5'd1;
            end else begin
                fall_cnt <= 5'd0;
            end
        end
    end

    // Next-state logic
    always @(*) begin
        next_state = state;
        case (state)
            WL: begin
                if (!ground)          next_state = FL;  // fall has highest priority
                else if (dig)         next_state = DL;  // dig next
                else if (bump_left)   next_state = WR;  // bumped left (or both) -> walk right
                else                  next_state = WL;
            end
            WR: begin
                if (!ground)          next_state = FR;
                else if (dig)         next_state = DR;
                else if (bump_right)  next_state = WL;  // bumped right (or both) -> walk left
                else                  next_state = WR;
            end
            DL: begin
                if (!ground) next_state = FL;           // hole reached: fall, keep direction
                else         next_state = DL;           // bumps and dig are ignored
            end
            DR: begin
                if (!ground) next_state = FR;
                else         next_state = DR;
            end
            FL: begin
                if (ground) begin
                    if (fall_cnt > 5'd20) next_state = SP;  // long fall -> splatter
                    else                  next_state = WL;  // resume walking left
                end else begin
                    next_state = FL;                        // bumps ignored while falling
                end
            end
            FR: begin
                if (ground) begin
                    if (fall_cnt > 5'd20) next_state = SP;
                    else                  next_state = WR;
                end else begin
                    next_state = FR;
                end
            end
            SP: next_state = SP;                            // stays splattered until reset
            default: next_state = WL;
        endcase
    end

    // Moore outputs depend only on state
    assign walk_left  = (state == WL);
    assign walk_right = (state == WR);
    assign aaah       = (state == FL) || (state == FR);
    assign digging    = (state == DL) || (state == DR);

endmodule
```

## Prob155_lemmings4/haiku_1 (fail)

Hints: Hint: Output 'walk_left' has 12 mismatches. First mismatch occurred at time 580.; Hint: Output 'walk_right' has 32 mismatches. First mismatch occurred at time 600.; Hint: Output 'aaah' has 10 mismatches. First mismatch occurred at time 690.; Hint: Output 'digging' has 22 mismatches. First mismatch occurred at time 620.

<details><summary>prompt</summary>

```
I would like you to implement a module named TopModule with the following
interface. All input and output ports are one bit unless otherwise
specified.

 - input  clk
 - input  areset
 - input  bump_left
 - input  bump_right
 - input  ground
 - input  dig
 - output walk_left
 - output walk_right
 - output aaah
 - output digging

The game Lemmings involves critters with fairly simple brains. So simple
that we are going to model it using a finite state machine. In the
Lemmings' 2D world, Lemmings can be in one of two states: walking left
(walk_left is 1) or walking right (walk_right is 1). It will switch
directions if it hits an obstacle. In particular, if a Lemming is bumped
on the left (by receiving a 1 on bump_left), it will walk right. If it's
bumped on the right (by receiving a 1 on bump_right), it will walk left.
If it's bumped on both sides at the same time, it will still switch
directions.

In addition to walking left and right and changing direction when bumped,
when ground=0, the Lemming will fall and say ""aaah!"". When the ground
reappears (ground=1), the Lemming will resume walking in the same
direction as before the fall. Being bumped while falling does not affect
the walking direction, and being bumped in the same cycle as ground
disappears (but not yet falling), or when the ground reappears while
still falling, also does not affect the walking direction.

In addition to walking and falling, Lemmings can sometimes be told to do
useful things, like dig (it starts digging when dig=1). A Lemming can dig
if it is currently walking on ground (ground=1 and not falling), and will
continue digging until it reaches the other side (ground=0). At that
point, since there is no ground, it will fall (aaah!), then continue
walking in its original direction once it hits ground again. As with
falling, being bumped while digging has no effect, and being told to dig
when falling or when there is no ground is ignored. (In other words, a
walking Lemming can fall, dig, or switch directions. If more than one of
these conditions are satisfied, fall has higher precedence than dig,
which has higher precedence than switching directions.)

Although Lemmings can walk, fall, and dig, Lemmings aren't invulnerable.
If a Lemming falls for too long then hits the ground, it can splatter. In
particular, if a Lemming falls for more than 20 clock cycles then hits
the ground, it will splatter and cease walking, falling, or digging (all
4 outputs become 0), forever (Or until the FSM gets reset). There is no
upper limit on how far a Lemming can fall before hitting the ground.
Lemmings only splatter when hitting the ground; they do not splatter in
mid-air.

Implement a Moore state machine that models this behaviour. areset is
positive edge triggered asynchronous reseting the Lemming machine to walk
left.

Assume all sequential logic is triggered on the positive edge of the
clock.
```

</details>

Reference:

```verilog
module RefModule (
  input clk,
  input areset,
  input bump_left,
  input bump_right,
  input ground,
  input dig,
  output walk_left,
  output walk_right,
  output aaah,
  output digging
);

  parameter WL=0, WR=1, FALLL=2, FALLR=3, DIGL=4, DIGR=5, DEAD=6;
  reg [2:0] state;
  reg [2:0] next;

  reg [4:0] fall_counter;

  always_comb begin
    case (state)
      WL: if (!ground) next = FALLL;
        else if (dig) next = DIGL;
        else if (bump_left) next = WR;
        else next = WL;
      WR:
        if (!ground) next = FALLR;
        else if (dig) next = DIGR;
        else if (bump_right) next = WL;
        else next = WR;
      FALLL: next = ground ? (fall_counter >= 20 ? DEAD : WL) : FALLL;
      FALLR: next = ground ? (fall_counter >= 20 ? DEAD : WR) : FALLR;
      DIGL: next = ground ? DIGL : FALLL;
      DIGR: next = ground ? DIGR : FALLR;
      DEAD: next = DEAD;
    endcase
  end

  always @(posedge clk, posedge areset) begin
    if (areset) state <= WL;
      else state <= next;
  end

  always @(posedge clk) begin
    if (state == FALLL || state == FALLR) begin
      if (fall_counter < 20)
        fall_counter <= fall_counter + 1'b1;
    end
    else
      fall_counter <= 0;
  end

  assign walk_left = (state==WL);
  assign walk_right = (state==WR);
  assign aaah = (state == FALLL) || (state == FALLR);
  assign digging = (state == DIGL) || (state == DIGR);

endmodule
```

Sample:

```verilog
module TopModule (
    input  clk,
    input  areset,
    input  bump_left,
    input  bump_right,
    input  ground,
    input  dig,
    output walk_left,
    output walk_right,
    output aaah,
    output digging
);

    localparam [2:0] LEFT    = 3'd0,
                     RIGHT   = 3'd1,
                     FALL_L  = 3'd2,
                     FALL_R  = 3'd3,
                     DIG_L   = 3'd4,
                     DIG_R   = 3'd5,
                     SPLAT   = 3'd6;

    reg [2:0] state, next_state;
    reg [4:0] fall_cnt;

    // State register (asynchronous reset to walking left)
    always @(posedge clk or posedge areset) begin
        if (areset)
            state <= LEFT;
        else
            state <= next_state;
    end

    // Fall-duration counter: counts cycles spent in a falling state, saturates at 31
    always @(posedge clk or posedge areset) begin
        if (areset)
            fall_cnt <= 5'd0;
        else if (state == FALL_L || state == FALL_R) begin
            if (fall_cnt != 5'd31)
                fall_cnt <= fall_cnt + 5'd1;
        end
        else
            fall_cnt <= 5'd0;
    end

    // Next-state logic
    always @(*) begin
        next_state = state;
        case (state)
            LEFT: begin
                if (!ground)
                    next_state = FALL_L;
                else if (dig)
                    next_state = DIG_L;
                else if (bump_left)
                    next_state = RIGHT;
                else
                    next_state = LEFT;
            end

            RIGHT: begin
                if (!ground)
                    next_state = FALL_R;
                else if (dig)
                    next_state = DIG_R;
                else if (bump_right)
                    next_state = LEFT;
                else
                    next_state = RIGHT;
            end

            FALL_L: begin
                if (!ground)
                    next_state = FALL_L;
                else if (fall_cnt > 5'd20)
                    next_state = SPLAT;
                else
                    next_state = LEFT;
            end

            FALL_R: begin
                if (!ground)
                    next_state = FALL_R;
                else if (fall_cnt > 5'd20)
                    next_state = SPLAT;
                else
                    next_state = RIGHT;
            end

            DIG_L: begin
                if (!ground)
                    next_state = FALL_L;
                else
                    next_state = DIG_L;
            end

            DIG_R: begin
                if (!ground)
                    next_state = FALL_R;
                else
                    next_state = DIG_R;
            end

            SPLAT: next_state = SPLAT;

            default: next_state = LEFT;
        endcase
    end

    // Moore outputs
    assign walk_left  = (state == LEFT);
    assign walk_right = (state == RIGHT);
    assign aaah       = (state == FALL_L) || (state == FALL_R);
    assign digging    = (state == DIG_L)  || (state == DIG_R);

endmodule
```
