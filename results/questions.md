# Clarification questions generated from formal counterexamples

## fifo4/raw: IDLE_ZERO

BMC trace 4 cycles, minimized to 4.

Spec: "The buffer must support simultaneous read and write operations and must indicate when it is full."

Scenario from reset (4 cycles); the readings first disagree at cycle 4.

| cycle | wr_en | wr_data | rd_en | A: conventional | B: IDLE_ZERO |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 0 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2 | 0 | 0 | 1 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 3 | 0 | 0 | 0 | rd_data=1 rd_valid=1 full=0 empty=1 | rd_data=1 rd_valid=1 full=0 empty=1 |
| 4 | 0 | 0 | 0 | rd_data=1 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 | **<- differs**

Which behavior is intended? (or: none of these)

## fifo4/raw: EMPTY_BYPASS

BMC trace 2 cycles, minimized to 2.

Spec: "The buffer must support simultaneous read and write operations and must indicate when it is full."

Scenario from reset (2 cycles); the readings first disagree at cycle 2.

| cycle | wr_en | wr_data | rd_en | A: conventional | B: EMPTY_BYPASS |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2 | 0 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=1 rd_valid=1 full=0 empty=1 | **<- differs**

Which behavior is intended? (or: none of these)

## fifo4/raw: FULL_RW

BMC trace 6 cycles, minimized to 6.

Spec: "The buffer must support simultaneous read and write operations and must indicate when it is full."

Scenario from reset (6 cycles); the readings first disagree at cycle 6.

| cycle | wr_en | wr_data | rd_en | A: conventional | B: FULL_RW |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 0 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2 | 1 | 2 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 3 | 1 | 3 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 4 | 1 | 4 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 5 | 1 | 5 | 1 | rd_data=0 rd_valid=0 full=1 empty=0 | rd_data=0 rd_valid=0 full=1 empty=0 |
| 6 | 0 | 0 | 0 | rd_data=1 rd_valid=1 full=0 empty=0 | rd_data=1 rd_valid=1 full=1 empty=0 | **<- differs**

Which behavior is intended? (or: none of these)

## fifo4/valid: EMPTY_BYPASS

BMC trace 2 cycles, minimized to 2.

Spec: "The buffer must support simultaneous read and write operations and must indicate when it is full."

Scenario from reset (2 cycles); the readings first disagree at cycle 2.

| cycle | wr_en | wr_data | rd_en | A: conventional | B: EMPTY_BYPASS |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2 | 0 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=1 rd_valid=1 full=0 empty=1 | **<- differs**

Which behavior is intended? (or: none of these)

## fifo4/valid: FULL_RW

BMC trace 6 cycles, minimized to 6.

Spec: "The buffer must support simultaneous read and write operations and must indicate when it is full."

Scenario from reset (6 cycles); the readings first disagree at cycle 6.

| cycle | wr_en | wr_data | rd_en | A: conventional | B: FULL_RW |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 0 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2 | 1 | 2 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 3 | 1 | 3 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 4 | 1 | 4 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 5 | 1 | 5 | 1 | rd_data=0 rd_valid=0 full=1 empty=0 | rd_data=0 rd_valid=0 full=1 empty=0 |
| 6 | 0 | 0 | 0 | rd_data=1 rd_valid=1 full=0 empty=0 | rd_data=1 rd_valid=1 full=1 empty=0 | **<- differs**

Which behavior is intended? (or: none of these)

## wdt8/raw: PULSE

BMC trace 10 cycles, minimized to 10.

Spec: "Assert timeout if kick has not been asserted for 8 cycles."

Scenario from reset (10 cycles); the readings first disagree at cycle 10.

| cycle | kick | A: conventional | B: PULSE |
|---|---|---|---|
| 1 | 0 | timeout=0 | timeout=0 |
| 2 | 0 | timeout=0 | timeout=0 |
| 3 | 0 | timeout=0 | timeout=0 |
| 4 | 0 | timeout=0 | timeout=0 |
| 5 | 0 | timeout=0 | timeout=0 |
| 6 | 0 | timeout=0 | timeout=0 |
| 7 | 0 | timeout=0 | timeout=0 |
| 8 | 0 | timeout=0 | timeout=0 |
| 9 | 0 | timeout=1 | timeout=1 |
| 10 | 0 | timeout=1 | timeout=0 | **<- differs**

Which behavior is intended? (or: none of these)

## wdt8/raw: OFF_BY_ONE

BMC trace 9 cycles, minimized to 9.

Spec: "Assert timeout if kick has not been asserted for 8 cycles."

Scenario from reset (9 cycles); the readings first disagree at cycle 9.

| cycle | kick | A: conventional | B: OFF_BY_ONE |
|---|---|---|---|
| 1 | 0 | timeout=0 | timeout=0 |
| 2 | 0 | timeout=0 | timeout=0 |
| 3 | 0 | timeout=0 | timeout=0 |
| 4 | 0 | timeout=0 | timeout=0 |
| 5 | 0 | timeout=0 | timeout=0 |
| 6 | 0 | timeout=0 | timeout=0 |
| 7 | 0 | timeout=0 | timeout=0 |
| 8 | 0 | timeout=0 | timeout=0 |
| 9 | 0 | timeout=1 | timeout=0 | **<- differs**

Which behavior is intended? (or: none of these)
