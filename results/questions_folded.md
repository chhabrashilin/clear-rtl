# Folded clarification questions for lifted witnesses

## fifo64: FULL_RW

Spec: "The buffer must support simultaneous read and write operations and must indicate when it is full."

Scenario from reset (66 cycles, folded); the readings first disagree at cycle 66.

| cycles | wr_en | wr_data | rd_en | A: conventional | B: FULL_RW |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 0 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2-64 (63x) | 1 | 2, 3, ... (63 values) | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 65 | 1 | 1 | 1 | rd_data=0 rd_valid=0 full=1 empty=0 | rd_data=0 rd_valid=0 full=1 empty=0 |
| 66 | 0 | 0 | 0 | rd_data=1 rd_valid=1 full=0 empty=0 | rd_data=1 rd_valid=1 full=1 empty=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## fifo1024: FULL_RW

Spec: "The buffer must support simultaneous read and write operations and must indicate when it is full."

Scenario from reset (1026 cycles, folded); the readings first disagree at cycle 1026.

| cycles | wr_en | wr_data | rd_en | A: conventional | B: FULL_RW |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 0 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2-1024 (1023x) | 1 | 2, 3, ... (1023 values) | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 1025 | 1 | 1 | 1 | rd_data=0 rd_valid=0 full=1 empty=0 | rd_data=0 rd_valid=0 full=1 empty=0 |
| 1026 | 0 | 0 | 0 | rd_data=1 rd_valid=1 full=0 empty=0 | rd_data=1 rd_valid=1 full=1 empty=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## fifo64: EMPTY_BYPASS

Spec: "The buffer must support simultaneous read and write operations and must indicate when it is full."

Scenario from reset (2 cycles, folded); the readings first disagree at cycle 2.

| cycles | wr_en | wr_data | rd_en | A: conventional | B: EMPTY_BYPASS |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2 | 0 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=1 rd_valid=1 full=0 empty=1 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## fifo1024: EMPTY_BYPASS

Spec: "The buffer must support simultaneous read and write operations and must indicate when it is full."

Scenario from reset (2 cycles, folded); the readings first disagree at cycle 2.

| cycles | wr_en | wr_data | rd_en | A: conventional | B: EMPTY_BYPASS |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2 | 0 | 0 | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=1 rd_valid=1 full=0 empty=1 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## wdt64: OFF_BY_ONE

Spec: "Assert timeout if kick has not been asserted for 64 cycles."

Scenario from reset (65 cycles, folded); the readings first disagree at cycle 65.

| cycles | kick | A: conventional | B: OFF_BY_ONE |
|---|---|---|---|
| 1-64 (64x) | 0 | timeout=0 | timeout=0 |
| 65 | 0 | timeout=1 | timeout=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## wdt1024: OFF_BY_ONE

Spec: "Assert timeout if kick has not been asserted for 1024 cycles."

Scenario from reset (1025 cycles, folded); the readings first disagree at cycle 1025.

| cycles | kick | A: conventional | B: OFF_BY_ONE |
|---|---|---|---|
| 1-1024 (1024x) | 0 | timeout=0 | timeout=0 |
| 1025 | 0 | timeout=1 | timeout=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## wdt64: PULSE

Spec: "Assert timeout if kick has not been asserted for 64 cycles."

Scenario from reset (66 cycles, folded); the readings first disagree at cycle 66.

| cycles | kick | A: conventional | B: PULSE |
|---|---|---|---|
| 1-64 (64x) | 0 | timeout=0 | timeout=0 |
| 65 | 0 | timeout=1 | timeout=1 |
| 66 | 0 | timeout=1 | timeout=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## wdt1024: PULSE

Spec: "Assert timeout if kick has not been asserted for 1024 cycles."

Scenario from reset (1026 cycles, folded); the readings first disagree at cycle 1026.

| cycles | kick | A: conventional | B: PULSE |
|---|---|---|---|
| 1-1024 (1024x) | 0 | timeout=0 | timeout=0 |
| 1025 | 0 | timeout=1 | timeout=1 |
| 1026 | 0 | timeout=1 | timeout=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)
