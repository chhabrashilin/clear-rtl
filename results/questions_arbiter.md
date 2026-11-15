# Arbiter clarification questions

## HOLD

Spec: "A round-robin arbiter grants one of 4 requesters at a time; a requester that has just been granted gets the lowest priority."

Scenario from reset (2 cycles); the readings first disagree at cycle 2.

| cycle | req | A: conventional | B: HOLD |
|---|---|---|---|
| 1 | 2 | gnt=2 | gnt=2 |
| 2 | 3 | gnt=1 | gnt=2 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## ROTATE_BY_ONE

Spec: "A round-robin arbiter grants one of 4 requesters at a time; a requester that has just been granted gets the lowest priority."

Scenario from reset (2 cycles); the readings first disagree at cycle 2.

| cycle | req | A: conventional | B: ROTATE_BY_ONE |
|---|---|---|---|
| 1 | 4 | gnt=4 | gnt=4 |
| 2 | 5 | gnt=1 | gnt=4 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## REGISTERED

Spec: "A round-robin arbiter grants one of 4 requesters at a time; a requester that has just been granted gets the lowest priority."

Scenario from reset (1 cycles); the readings first disagree at cycle 1.

| cycle | req | A: conventional | B: REGISTERED |
|---|---|---|---|
| 1 | 4 | gnt=4 | gnt=0 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)

## INIT_LAST

Spec: "A round-robin arbiter grants one of 4 requesters at a time; a requester that has just been granted gets the lowest priority."

Scenario from reset (1 cycles); the readings first disagree at cycle 1.

| cycle | req | A: conventional | B: INIT_LAST |
|---|---|---|---|
| 1 | 3 | gnt=1 | gnt=2 | **<- differs**

Which behavior is intended? (or: either is fine / this cannot happen / none of these)
