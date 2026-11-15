# Questions generated from OpenTitan prim_fifo_sync parameters

Readings are the IP's own parameters; A is Pass=0, OutputZeroIfEmpty=0, B sets one parameter. OpenTitan's defaults are Pass=1, OutputZeroIfEmpty=1.

## depth 4: PASS

Spec: "Generic synchronous fifo for use in a variety of devices. (OpenTitan prim_fifo_sync, valid/ready interface)"

Scenario from reset (1 cycles); the readings first disagree at cycle 1.

| cycle | wvalid | wdata | rready | A: conventional | B: PASS |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | wready=0 rvalid=0 rdata=1 full=0 depth=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## depth 4: OUTPUT_ZERO_IF_EMPTY

Spec: "Generic synchronous fifo for use in a variety of devices. (OpenTitan prim_fifo_sync, valid/ready interface)"

Scenario from reset (3 cycles); the readings first disagree at cycle 3.

| cycle | rst | wvalid | wdata | rready | A: conventional | B: OUTPUT_ZERO_IF_EMPTY |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 |
| 2 | 0 | 1 | 1 | 0 | wready=1 rvalid=0 rdata=0 full=0 depth=0 | wready=1 rvalid=0 rdata=0 full=0 depth=0 |
| 3 | 1 | 0 | 0 | 0 | wready=0 rvalid=0 rdata=1 full=0 depth=0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## depth 8: PASS

Spec: "Generic synchronous fifo for use in a variety of devices. (OpenTitan prim_fifo_sync, valid/ready interface)"

Scenario from reset (1 cycles); the readings first disagree at cycle 1.

| cycle | wvalid | wdata | rready | A: conventional | B: PASS |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | wready=0 rvalid=0 rdata=1 full=0 depth=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## depth 8: OUTPUT_ZERO_IF_EMPTY

Spec: "Generic synchronous fifo for use in a variety of devices. (OpenTitan prim_fifo_sync, valid/ready interface)"

Scenario from reset (3 cycles); the readings first disagree at cycle 3.

| cycle | rst | wvalid | wdata | rready | A: conventional | B: OUTPUT_ZERO_IF_EMPTY |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 |
| 2 | 0 | 1 | 1 | 0 | wready=1 rvalid=0 rdata=0 full=0 depth=0 | wready=1 rvalid=0 rdata=0 full=0 depth=0 |
| 3 | 1 | 0 | 0 | 0 | wready=0 rvalid=0 rdata=1 full=0 depth=0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## depth 4: PASS, rdata observed only with rvalid (OutputZeroIfEmpty=1 in both)

Spec: "Generic synchronous fifo for use in a variety of devices. (OpenTitan prim_fifo_sync, valid/ready interface)"

Scenario from reset (2 cycles); the readings first disagree at cycle 2.

| cycle | wvalid | wdata | rready | A: Pass=0 | B: Pass=1 (OpenTitan default) |
|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 |
| 2 | 1 | 1 | 0 | wready=1 rvalid=0 rdata=0 full=0 depth=0 | wready=1 rvalid=1 rdata=1 full=0 depth=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## depth 4: the identifying question (all four configurations)

Spec: "Generic synchronous fifo for use in a variety of devices. (OpenTitan prim_fifo_sync, valid/ready interface)"

Scenario from reset (3 cycles); the readings first disagree at cycle 2.

| cycle | rst | wvalid | wdata | rready | conventional | OUTPUT_ZERO_IF_EMPTY | PASS | PASS+OUTPUT_ZERO_IF_EMPTY |
|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 |
| 2 | 0 | 1 | 1 | 0 | wready=1 rvalid=0 rdata=0 full=0 depth=0 | wready=1 rvalid=0 rdata=0 full=0 depth=0 | wready=1 rvalid=1 rdata=1 full=0 depth=0 | wready=1 rvalid=1 rdata=1 full=0 depth=0 | **<- differs**
| 3 | 1 | 0 | 0 | 0 | wready=0 rvalid=0 rdata=1 full=0 depth=0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | wready=0 rvalid=0 rdata=1 full=0 depth=0 | wready=0 rvalid=0 rdata=0 full=0 depth=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)
