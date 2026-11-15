# Questions generated from LLM-written readings (E13)

Each question separates the two largest behavioral classes among the plain samples.

## fifo

Spec: "The buffer must support simultaneous read and write operations and must indicate when it is full."

Scenario from reset (9 cycles); the readings first disagree at cycle 9.

| cycle | wr_en | wr_data | rd_en | class 0 (6 of the plain samples) | class 1 (9 of the plain samples) |
|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2 | 0 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 3 | 0 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 4 | 1 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 5 | 1 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 6 | 1 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 7 | 1 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 8 | 1 | 0 | 1 | rd_data=0 rd_valid=0 full=1 empty=0 | rd_data=0 rd_valid=0 full=1 empty=0 |
| 9 | 0 | 0 | 0 | rd_data=0 rd_valid=1 full=1 empty=0 | rd_data=0 rd_valid=1 full=0 empty=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## arbiter

Spec: "A round-robin arbiter grants one of four requesters at a time; a requester that has just been granted gets the lowest priority."

Scenario from reset (1 cycles); the readings first disagree at cycle 1.

| cycle | req | class 0 (7 of the plain samples) | class 1 (8 of the plain samples) |
|---|---|---|---|
| 1 | 10 | gnt=0 | gnt=2 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## seqdet

Spec: "Assert match when the input bit stream contains the sequence 1011."

Scenario from reset (4 cycles); the readings first disagree at cycle 4.

| cycle | din | class 0 (13 of the plain samples) | class 1 (5 of the plain samples) |
|---|---|---|---|
| 1 | 1 | match=0 | match=0 |
| 2 | 0 | match=0 | match=0 |
| 3 | 1 | match=0 | match=0 |
| 4 | 1 | match=0 | match=1 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## edge_detect

Spec: "Generate a one-cycle pulse on rise whenever the input sig goes from 0 to 1."

Scenario from reset (1 cycles); the readings first disagree at cycle 1.

| cycle | sig | class 0 (6 of the plain samples) | class 1 (9 of the plain samples) |
|---|---|---|---|
| 1 | 1 | rise=0 | rise=1 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)
