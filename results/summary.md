# CLEAR-RTL pilot results

Environment: {'yosys': 'Yosys 0.69+ (git sha1 9f09efcdb-dirty, Release, GNU /home/conda/feedstock_root/build_artifacts/bld/rattler-build_yosys_1788957668/build_env/bin/x86_64-conda-linux-gnu-c++ 15.3.0) [github.com/conda-forge/yosys-feedstock at main]', 'iverilog': 'Icarus Verilog version 13.0 (stable) (v13_0)', 'python': '3.12.16', 'jobs': 6}

## E1. Distinguishability of candidate readings

| hypothesis space | readings | pairs | distinguished | proved equivalent | bounded only | behavioral classes | min. question length (median / max cycles) | median check time (s) |
|---|---|---|---|---|---|---|---|---|
| fifo4/raw | 9 | 36 | 35 | 1 | 0 | 8 | 2 / 6 | 1.1 |
| fifo4/valid | 9 | 36 | 30 | 6 | 0 | 4 | 2.0 / 6 | 1.2 |
| wdt8/raw | 4 | 6 | 6 | 0 | 0 | 4 | 9.0 / 11 | 1.1 |

Classes for fifo4/raw: {conventional, IMPL}; {IDLE_ZERO}; {EMPTY_BYPASS}; {EMPTY_BYPASS+IDLE_ZERO}; {FULL_RW}; {FULL_RW+IDLE_ZERO}; {FULL_RW+EMPTY_BYPASS}; {FULL_RW+EMPTY_BYPASS+IDLE_ZERO}

Classes for fifo4/valid: {conventional, IDLE_ZERO, IMPL}; {EMPTY_BYPASS, EMPTY_BYPASS+IDLE_ZERO}; {FULL_RW, FULL_RW+IDLE_ZERO}; {FULL_RW+EMPTY_BYPASS, FULL_RW+EMPTY_BYPASS+IDLE_ZERO}

Classes for wdt8/raw: {conventional}; {PULSE}; {OFF_BY_ONE}; {OFF_BY_ONE+PULSE}

Matrix for fifo4/raw (number = cycles in the minimized distinguishing scenario, ≡ = proved equivalent by PDR):

| | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| 0: conventional | . | 4 | 2 | 2 | 6 | 4 | 2 | 2 | ≡ |
| 1: IDLE_ZERO | 4 | . | 2 | 2 | 4 | 6 | 2 | 2 | 4 |
| 2: EMPTY_BYPASS | 2 | 2 | . | 3 | 2 | 2 | 6 | 3 | 2 |
| 3: EMPTY_BYPASS+IDLE_ZERO | 2 | 2 | 3 | . | 2 | 2 | 3 | 6 | 2 |
| 4: FULL_RW | 6 | 4 | 2 | 2 | . | 4 | 2 | 2 | 6 |
| 5: FULL_RW+IDLE_ZERO | 4 | 6 | 2 | 2 | 4 | . | 2 | 2 | 4 |
| 6: FULL_RW+EMPTY_BYPASS | 2 | 2 | 6 | 3 | 2 | 2 | . | 3 | 2 |
| 7: FULL_RW+EMPTY_BYPASS+IDLE_ZERO | 2 | 2 | 3 | 6 | 2 | 2 | 3 | . | 2 |
| 8: IMPL | ≡ | 4 | 2 | 2 | 6 | 4 | 2 | 2 | . |

Matrix for fifo4/valid (number = cycles in the minimized distinguishing scenario, ≡ = proved equivalent by PDR):

| | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| 0: conventional | . | ≡ | 2 | 2 | 6 | 6 | 2 | 2 | ≡ |
| 1: IDLE_ZERO | ≡ | . | 2 | 2 | 6 | 6 | 2 | 2 | ≡ |
| 2: EMPTY_BYPASS | 2 | 2 | . | ≡ | 2 | 2 | 6 | 6 | 2 |
| 3: EMPTY_BYPASS+IDLE_ZERO | 2 | 2 | ≡ | . | 2 | 2 | 6 | 6 | 2 |
| 4: FULL_RW | 6 | 6 | 2 | 2 | . | ≡ | 2 | 2 | 6 |
| 5: FULL_RW+IDLE_ZERO | 6 | 6 | 2 | 2 | ≡ | . | 2 | 2 | 6 |
| 6: FULL_RW+EMPTY_BYPASS | 2 | 2 | 6 | 6 | 2 | 2 | . | ≡ | 2 |
| 7: FULL_RW+EMPTY_BYPASS+IDLE_ZERO | 2 | 2 | 6 | 6 | 2 | 2 | ≡ | . | 2 |
| 8: IMPL | ≡ | ≡ | 2 | 2 | 6 | 6 | 2 | 2 | . |

## E2. Formal analysis vs random-simulation clustering

Random simulation: 1000 independent runs from reset per setting; a run counts if the two readings produce different outputs at any cycle. Formal: PDR then BMC from reset.

| design | axis | size | kick prob. | formal verdict | first divergence (cycle) | formal time (s) | sim detect, 100 cycles | sim detect, 1000 cycles |
|---|---|---|---|---|---|---|---|---|
| fifo | FULL_RW | 4 | - | distinguished | 6 | 1.8 | 0.900 | 1.000 |
| fifo | EMPTY_BYPASS | 4 | - | distinguished | 2 | 0.9 | 0.962 | 1.000 |
| fifo | FULL_RW | 8 | - | distinguished | 10 | 1.6 | 0.410 | 1.000 |
| fifo | EMPTY_BYPASS | 8 | - | distinguished | 2 | 0.7 | 0.893 | 1.000 |
| fifo | FULL_RW | 16 | - | distinguished | 18 | 26.6 | 0.030 | 0.832 |
| fifo | EMPTY_BYPASS | 16 | - | distinguished | 2 | 1.7 | 0.885 | 0.983 |
| fifo | FULL_RW | 32 | - | unknown | None | 904.8 | 0.000 | 0.265 |
| fifo | EMPTY_BYPASS | 32 | - | distinguished | 2 | 3.0 | 0.885 | 0.969 |
| fifo | FULL_RW | 64 | - | unknown | None | 907.2 | 0.000 | 0.005 |
| fifo | EMPTY_BYPASS | 64 | - | distinguished | 2 | 14.2 | 0.885 | 0.967 |
| watchdog | OFF_BY_ONE | 4 | 0.5 | distinguished | 5 | 3.2 | 0.969 | 1.000 |
| watchdog | OFF_BY_ONE | 4 | 0.1 | distinguished | 5 | 3.2 | 1.000 | 1.000 |
| watchdog | OFF_BY_ONE | 8 | 0.5 | distinguished | 9 | 1.7 | 0.164 | 0.840 |
| watchdog | OFF_BY_ONE | 8 | 0.1 | distinguished | 9 | 1.7 | 1.000 | 1.000 |
| watchdog | OFF_BY_ONE | 16 | 0.5 | distinguished | 17 | 1.4 | 0.000 | 0.000 |
| watchdog | OFF_BY_ONE | 16 | 0.1 | distinguished | 17 | 1.4 | 0.925 | 1.000 |
| watchdog | OFF_BY_ONE | 32 | 0.5 | distinguished | 33 | 1.5 | 0.000 | 0.000 |
| watchdog | OFF_BY_ONE | 32 | 0.1 | distinguished | 33 | 1.5 | 0.254 | 0.987 |
| watchdog | OFF_BY_ONE | 64 | 0.5 | distinguished | 65 | 2.9 | 0.000 | 0.000 |
| watchdog | OFF_BY_ONE | 64 | 0.1 | distinguished | 65 | 2.9 | 0.005 | 0.068 |

![E2 detection](fig_e2_detection.png)

## E2b. Formal cost: whole-design miter vs one miter per output

Witness pairs stop at the first separating output (narrow outputs first); their whole-design numbers are in E2. The IMPL pair is an equivalence and needs every output.

| FIFO depth | pair | whole: verdict (s) | per-output: verdict (s) | first divergence (cycle) | per-output verdicts | sim cross-check of proof |
|---|---|---|---|---|---|---|
| 4 | conventional vs FULL_RW | see E2 | distinguished (4.2) | 6 | rd_valid: distinguished | - |
| 4 | conventional vs EMPTY_BYPASS | see E2 | distinguished (5.4) | 2 | rd_valid: distinguished | - |
| 4 | conventional vs IMPL | equivalent (3.8) | equivalent (13.0) | - | rd_valid: equivalent, full: equivalent, empty: equivalent, rd_data: equivalent | 0 of 300 runs diverge |
| 8 | conventional vs FULL_RW | see E2 | distinguished (7.1) | 10 | rd_valid: distinguished | - |
| 8 | conventional vs EMPTY_BYPASS | see E2 | distinguished (1.6) | 2 | rd_valid: distinguished | - |
| 8 | conventional vs IMPL | equivalent (6.6) | equivalent (24.2) | - | rd_valid: equivalent, full: equivalent, empty: equivalent, rd_data: equivalent | 0 of 300 runs diverge |
| 16 | conventional vs FULL_RW | see E2 | distinguished (5.3) | 18 | rd_valid: distinguished | - |
| 16 | conventional vs EMPTY_BYPASS | see E2 | distinguished (1.3) | 2 | rd_valid: distinguished | - |
| 16 | conventional vs IMPL | equivalent (31.0) | equivalent (152.5) | - | rd_valid: equivalent, full: equivalent, empty: equivalent, rd_data: equivalent | 0 of 300 runs diverge |
| 32 | conventional vs FULL_RW | see E2 | distinguished (93.2) | 34 | rd_valid: distinguished | - |
| 32 | conventional vs EMPTY_BYPASS | see E2 | distinguished (0.8) | 2 | rd_valid: distinguished | - |
| 32 | conventional vs IMPL | unknown (364.0) | unknown (1477.8) | - | rd_valid: unknown, full: unknown, empty: unknown, rd_data: unknown | - |
| 64 | conventional vs FULL_RW | see E2 | distinguished (318.3) | 66 | rd_valid: unknown, full: distinguished | - |
| 64 | conventional vs EMPTY_BYPASS | see E2 | distinguished (0.9) | 2 | rd_valid: distinguished | - |
| 64 | conventional vs IMPL | unknown (364.4) | unknown (1464.8) | - | rd_valid: unknown, full: unknown, empty: unknown, rd_data: unknown | - |

## E3. Counterexample-guided clarification against a hidden intent

| hypothesis space | classes k | autonomous ceiling (uniform intent) | questions mean / max | log2 k | lower bound (binary) | intent identified and proved equivalent | out-of-hypothesis intent |
|---|---|---|---|---|---|---|---|
| fifo4/raw | 8 | 0.125 | 2.50 / 3 | 3.00 | 3 | 100% | CAP_MINUS_ONE: abstain after 3 q |
| fifo4/valid | 4 | 0.250 | 2.00 / 2 | 2.00 | 2 | 100% | CAP_MINUS_ONE: abstain after 2 q |
| wdt8/raw | 4 | 0.250 | 1.00 / 1 | 2.00 | 2 | 100% | N: abstain after 1 q |

## E4. Environment contracts (FIFO depth 4, 9 readings)

Classes and the worst-case number of questions to identify a hidden intent, per contract and observation model. Witnesses must be legal under the contract for both readings; every witness passed the replay and legality audit and every proof survived 300 contract-respecting random runs.

| contract | raw: classes | raw: questions max (mean) | valid-masked: classes | valid-masked: questions max (mean) | out-of-hypothesis reading still distinguishable |
|---|---|---|---|---|---|
| none | 8 | 3 (2.50) | 4 | 2 (2.00) | yes (E3) |
| no write when full | 4 | 2 (1.50) | 2 | 1 (1.00) | yes |
| no read when empty | 4 | 2 (2.00) | 2 | 1 (1.00) | yes |
| both | 2 | 1 (1.00) | 1 | 0 (0.00) | yes |

Classes under no_write_when_full/raw: {conventional, FULL_RW, IMPL}; {IDLE_ZERO, FULL_RW+IDLE_ZERO}; {EMPTY_BYPASS, FULL_RW+EMPTY_BYPASS}; {EMPTY_BYPASS+IDLE_ZERO, FULL_RW+EMPTY_BYPASS+IDLE_ZERO}
Classes under no_write_when_full/valid: {conventional, IDLE_ZERO, FULL_RW, FULL_RW+IDLE_ZERO, IMPL}; {EMPTY_BYPASS, EMPTY_BYPASS+IDLE_ZERO, FULL_RW+EMPTY_BYPASS, FULL_RW+EMPTY_BYPASS+IDLE_ZERO}
Classes under no_read_when_empty/raw: {conventional, EMPTY_BYPASS, IMPL}; {IDLE_ZERO, EMPTY_BYPASS+IDLE_ZERO}; {FULL_RW, FULL_RW+EMPTY_BYPASS}; {FULL_RW+IDLE_ZERO, FULL_RW+EMPTY_BYPASS+IDLE_ZERO}
Classes under no_read_when_empty/valid: {conventional, IDLE_ZERO, EMPTY_BYPASS, EMPTY_BYPASS+IDLE_ZERO, IMPL}; {FULL_RW, FULL_RW+IDLE_ZERO, FULL_RW+EMPTY_BYPASS, FULL_RW+EMPTY_BYPASS+IDLE_ZERO}
Classes under both/raw: {conventional, EMPTY_BYPASS, FULL_RW, FULL_RW+EMPTY_BYPASS, IMPL}; {IDLE_ZERO, EMPTY_BYPASS+IDLE_ZERO, FULL_RW+IDLE_ZERO, FULL_RW+EMPTY_BYPASS+IDLE_ZERO}
Classes under both/valid: {conventional, IDLE_ZERO, EMPTY_BYPASS, EMPTY_BYPASS+IDLE_ZERO, FULL_RW, FULL_RW+IDLE_ZERO, FULL_RW+EMPTY_BYPASS, FULL_RW+EMPTY_BYPASS+IDLE_ZERO, IMPL}

## E5. Relational invariants: Houdini at depth 4, checked at every depth

Templates: 39. Houdini at depth 4: 6 SAT rounds, 0.7 s; kept: A.count == B.wp-B.rp, A.wp_lo == B.wp_lo, A.rp_lo == B.rp_lo, A.mem == B.mem, out rd_data, out rd_valid, out full, out empty.
Negative control (conventional vs FULL_RW, depth 4): Houdini proves equivalence = False.

| FIFO depth | latches (nordff) | plain PDR, whole miter (E2b) | inv + PDR, folded export | inv + PDR, nordff export | ABC 1-induction, nordff: step (s) | ABC 1-induction, folded | Yosys SAT 1-induction (Houdini at depth): proves, time (s) | random-sim cross-check |
|---|---|---|---|---|---|---|---|---|
| 4 | 56 | equivalent (4 s) | proved (0 s) | proved (1 s) | base_holds, inductive (0.1) | not_inductive | True, 0.2 | 0 of 300 runs diverge |
| 8 | 93 | equivalent (7 s) | proved (1 s) | proved (1 s) | base_holds, inductive (0.2) | not_inductive | True, 0.4 | 0 of 300 runs diverge |
| 16 | 162 | equivalent (31 s) | proved (3 s) | proved (8 s) | base_holds, inductive (0.2) | not_inductive | True, 0.3 | 0 of 300 runs diverge |
| 32 | 295 | unknown | proved (6 s) | proved (16 s) | base_holds, inductive (0.7) | not_inductive | True, 0.5 | 0 of 300 runs diverge |
| 64 | 556 | unknown | proved (36 s) | proved (159 s) | base_holds, inductive (1.0) | not_inductive | True, 0.8 | 0 of 300 runs diverge |
| 128 | 1073 | not run | proved (278 s) | proved (608 s) | base_holds, inductive (2.4) | not_inductive | True, 2.0 | 0 of 300 runs diverge |
| 256 | 2102 | not run | unknown (gave up at 909 s) | unknown (gave up at 917 s) | base_holds, inductive (7.0) | not_inductive | True, 36.3 | 0 of 300 runs diverge |
| 512 | 4155 | not run | unknown (gave up at 941 s) | unknown (gave up at 972 s) | base_holds, inductive (32.3) | not_inductive | True, 99.1 | - |
| 1024 | 8256 | not run | unknown (gave up at 1109 s) | unknown (gave up at 1174 s) | base_holds, inductive (47.1) | not_inductive | True, 755.8 | - |

Controls (conventional vs FULL_RW, same invariant): full_rw_d4_folded: base base_holds, step not_inductive; full_rw_d64_folded: base base_holds, step not_inductive; full_rw_d1024_folded: base base_holds, step not_inductive; full_rw_d256_nordff: base base_holds, step not_inductive.
Control at depth 256 (nordff): Yosys SAT Houdini proves = False (17 s); PDR refuted in 469 s.

## E6/E7. Witness lifting and folded questions

| ambiguity | template (segment lengths as a function of size) | one-time small-witness cost (s) | target sizes verified | longest verified witness (cycles) | replay time at largest size (s) | rows shown after folding |
|---|---|---|---|---|---|---|
| fifo FULL_RW | rd_en=0,wr_en=1: 4 + 1*(size-4); rd_en=1,wr_en=1: 1 + 0*(size-4); rd_en=0,wr_en=0: 1 + 0*(size-4) | 1.1 | 7 of 7 (16, 32, 64, 128, 256, 512, 1024) | 1026 | 0.10 | 4 of 1026 |
| fifo EMPTY_BYPASS | rd_en=1,wr_en=1: 1 + 0*(size-4); rd_en=0,wr_en=0: 1 + 0*(size-4) | 1.4 | 7 of 7 (16, 32, 64, 128, 256, 512, 1024) | 2 | 0.03 | 2 of 2 |
| watchdog OFF_BY_ONE | kick=0: 5 + 1*(size-4) | 1.0 | 7 of 7 (16, 32, 64, 128, 256, 512, 1024) | 1025 | 0.06 | 2 of 1025 |
| watchdog PULSE | kick=0: 6 + 1*(size-4) | 0.5 | 7 of 7 (16, 32, 64, 128, 256, 512, 1024) | 1026 | 0.06 | 3 of 1026 |

## E8. Arbiter (4 requesters, 16 readings)

Pairs: 120; distinguished 120, proved equivalent 0, other 0. Behavioral classes: 16. Minimized question length median 1.0 cycles, max 3. Identification: questions mean 2.50, max 3, largest option count 6, binary lower bound 4, correct 100%. Out-of-hypothesis intent: DESCEND: identified after 2 q

## E9. Identification with wrong answers (400 sessions per cell, intent cycled over classes)

| hypothesis space | k | answer error rate | elimination: accuracy | elimination: questions | Bayesian: accuracy | Bayesian: unresolved | Bayesian: questions mean (max) |
|---|---|---|---|---|---|---|---|
| fifo4/raw | 8 | 0% | 100.0% | 2.50 | 100.0% | 0.0% | 4.50 (5) |
| fifo4/raw | 8 | 5% | 88.8% | 2.48 | 97.5% | 0.0% | 4.92 (9) |
| fifo4/raw | 8 | 10% | 81.0% | 2.47 | 96.2% | 0.0% | 5.99 (14) |
| fifo4/raw | 8 | 20% | 59.5% | 2.48 | 79.2% | 16.8% | 10.13 (14) |
| wdt8/raw | 4 | 0% | 100.0% | 1.00 | 100.0% | 0.0% | 1.00 (1) |
| wdt8/raw | 4 | 5% | 94.2% | 1.00 | 94.2% | 0.0% | 1.00 (1) |
| wdt8/raw | 4 | 10% | 91.0% | 1.00 | 99.0% | 0.0% | 2.19 (6) |
| wdt8/raw | 4 | 20% | 80.0% | 1.00 | 98.0% | 0.2% | 2.91 (10) |
| arb4/raw | 16 | 0% | 100.0% | 2.50 | 100.0% | 0.0% | 2.75 (4) |
| arb4/raw | 16 | 5% | 88.8% | 2.48 | 97.8% | 0.0% | 2.92 (7) |
| arb4/raw | 16 | 10% | 80.2% | 2.46 | 97.5% | 0.0% | 4.29 (13) |
| arb4/raw | 16 | 20% | 61.0% | 2.42 | 98.0% | 0.2% | 6.50 (18) |

## E10. Factored triage

| hypothesis space | axes relevant (of total) | context-dependent axes | predicted classes 2^r | classes from all pairs | checks: factored vs pairwise |
|---|---|---|---|---|---|
| fifo4/raw | FULL_RW, EMPTY_BYPASS, IDLE_ZERO (3 of 3) | none | 8 | 8 | 6 vs 36 |
| fifo4/valid | FULL_RW, EMPTY_BYPASS (2 of 3) | none | 4 | 4 | 6 vs 36 |
| wdt8/raw | OFF_BY_ONE, PULSE (2 of 2) | none | 4 | 4 | 4 vs 6 |
| arb4/raw | HOLD, ROTATE_BY_ONE, REGISTERED, INIT_LAST (4 of 4) | none | 16 | 16 | 8 vs 120 |

## E11. Silent acceptance of out-of-hypothesis intents, and confirmation

| hypothesis space | out-of-hypothesis intent | outcome of identification | random confirmation: catch with 1 / 3 questions | mutant-directed confirmation | in-hypothesis sessions flagged (cost) |
|---|---|---|---|---|---|
| fifo4/raw | CAP_MINUS_ONE | abstain after 3 q | - | - | 0 of 8 (+8 questions) |
| wdt8/raw | N | abstain after 1 q | - | - | 0 of 4 (+4 questions) |
| arb4/raw | DESCEND | identified after 2 q (matched conventional) | 9.2% / 25.1% | caught: True (1-cycle question) | 0 of 16 (+16 questions) |

## E5 baselines: ABC's own engines on the plain miter (no invariant)

| FIFO depth | `dprove` | `scorr` then `pdr` | `ind -F 2` | `ind -F 5` | `ind -F 10` |
|---|---|---|---|---|---|
| 4 | proved (58.3 s) | proved (0.4 s) | undecided (0.1 s) | undecided (0.1 s) | undecided (0.1 s) |
| 16 | proved (112.3 s) | proved (23.4 s) | undecided (0.1 s) | undecided (0.1 s) | undecided (0.1 s) |
| 64 | timeout (901.0 s) | undecided (844.4 s) | undecided (0.6 s) | undecided (0.1 s) | undecided (0.3 s) |

## E12. OpenTitan prim_fifo_sync: the IP's parameters as readings

| depth | observation model | classes | pairs proved equal | question lengths (cycles) | questions max | identified | triage wall time (s) |
|---|---|---|---|---|---|---|---|
| 4 | raw | 4 | 0 of 6 | 1, 3 | 1 | 4 of 4 | 1.6 |
| 4 | valid | 2 | 2 of 6 | 2 | 1 | 2 of 2 | 3.6 |
| 4 | valid_nodepth | 2 | 2 of 6 | 2 | 1 | 2 of 2 | 2.9 |
| 8 | raw | 4 | 0 of 6 | 1, 3 | 1 | 4 of 4 | 2.0 |
| 8 | valid | 2 | 2 of 6 | 2 | 1 | 2 of 2 | 3.7 |
| 8 | valid_nodepth | 2 | 2 of 6 | 2 | 1 | 2 of 2 | 3.7 |

Four-state check of OutputZeroIfEmpty (raw outputs): depth 4: simulation diverges in 100% of runs at median cycle 1, two-valued formal witness 3 cycles; depth 8: simulation diverges in 100% of runs at median cycle 1, two-valued formal witness 3 cycles.

## E13. Study B pilot: LLM-generated readings, uniformly random hidden intent

Baselines use the plain samples (6 models, 3 samples each). CLEAR-RTL cells: coverage / correct commit / wrong commit / abstain / questions (mean).

| spec | intents | valid samples | sample classes | ceiling | single sample | majority | consensus | samples | samples+enum | samples+enum+catalog | samples+param | samples+param+catalog |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fifo | 4 | 94% | 4 | 25% | 21% | 25% | 25% | 50% / 50% / 0% / 50% / 1.0 | 75% / 75% / 0% / 25% / 1.0 | 75% / 75% / 0% / 25% / 1.0 | 100% / 100% / 0% / 0% / 1.0 | 100% / 100% / 0% / 0% / 1.0 |
| watchdog | 4 | 89% | 1 | 25% | 22% | 25% | 25% | 25% / 25% / 75% / 0% / 0.0 | 75% / 75% / 0% / 25% / 1.2 | 75% / 75% / 25% / 0% / 2.0 | 50% / 50% / 50% / 0% / 3.2 | 50% / 50% / 50% / 0% / 2.5 |
| arbiter | 16 | 94% | 4 | 6% | 6% | 6% | 6% | 19% / 19% / 56% / 25% / 1.2 | 31% / 31% / 44% / 25% / 1.2 | 38% / 38% / 44% / 19% / 1.2 | 31% / 31% / 44% / 25% / 1.2 | 31% / 31% / 31% / 38% / 2.2 |
| seqdet | 4 | 100% | 2 | 25% | 25% | 25% | 25% | 50% / 50% / 50% / 0% / 1.0 | 100% / 100% / 0% / 0% / 1.5 | 100% / 100% / 0% / 0% / 1.8 | 75% / 75% / 25% / 0% / 2.0 | 100% / 100% / 0% / 0% / 3.0 |
| s2p | 4 | 94% | 1 | 25% | 24% | 25% | 25% | 25% / 25% / 75% / 0% / 0.0 | 100% / 100% / 0% / 0% / 1.0 | 100% / 100% / 0% / 0% / 1.5 | 100% / 100% / 0% / 0% / 1.0 | 100% / 100% / 0% / 0% / 1.0 |
| edge_detect | 4 | 100% | 3 | 25% | 21% | 25% | 25% | 50% / 50% / 50% / 0% / 1.2 | 100% / 100% / 0% / 0% / 2.2 | 100% / 100% / 0% / 0% / 2.2 | 100% / 100% / 0% / 0% / 2.2 | 50% / 50% / 50% / 0% / 1.8 |
| counter | 4 | 100% | 1 | 25% | 25% | 25% | 25% | 25% / 25% / 75% / 0% / 0.0 | 100% / 100% / 0% / 0% / 2.5 | 100% / 100% / 0% / 0% / 2.5 | 100% / 100% / 0% / 0% / 2.0 | 100% / 100% / 0% / 0% / 2.0 |
| up_counter (control) | 1 | 100% | 1 | 100% | 100% | 100% | 100% | 100% / 100% / 0% / 0% / 0.0 | 100% / 100% / 0% / 0% / 1.0 | 100% / 100% / 0% / 0% / 0.0 | 100% / 100% / 0% / 0% / 0.0 | 100% / 0% / 0% / 0% / 0.0 |
| load_reg (control) | 1 | 100% | 1 | 100% | 100% | 100% | 100% | 100% / 100% / 0% / 0% / 0.0 | 100% / 100% / 0% / 0% / 0.0 | 100% / 100% / 0% / 0% / 2.0 | 100% / 100% / 0% / 0% / 0.0 | 100% / 100% / 0% / 0% / 1.0 |
| majority (control) | 1 | 100% | 1 | 100% | 100% | 100% | 100% | 100% / 100% / 0% / 0% / 0.0 | 100% / 100% / 0% / 0% / 1.0 | 100% / 100% / 0% / 0% / 0.0 | 100% / 100% / 0% / 0% / 1.0 | 100% / 100% / 0% / 0% / 1.0 |
| **macro mean, ambiguous** |  | 96% |  | 22% | 20% | 22% | 22% | 35% / 35% / 54% / 11% / 0.6 | 83% / 83% / 6% / 11% / 1.5 | 84% / 84% / 10% / 6% / 1.8 | 79% / 79% / 17% / 4% / 1.8 | 76% / 76% / 19% / 5% / 1.9 |

Realism checks (macro mean over ambiguous specs): options per question, the 4-option cap, minimized witnesses, and a confirmation round of m random 40-cycle scenario reviews.

| view | classes (mean) | options max | wrong commit | with 4-option cap: wrong / questions | minimized witnesses: wrong / question length | wrong after confirmation m=1 / 2 / 3 |
|---|---|---|---|---|---|---|
| samples | 2.3 | 4 | 54% | 54% / 0.6 | not computed (too many class pairs) | 0% / 0% / 0% |
| samples+enum | 9.0 | 10 | 6% | 13% / 2.1 | not computed (too many class pairs) | 0% / 0% / 0% |
| samples+enum+catalog | 9.7 | 11 | 10% | 16% / 2.2 | not computed (too many class pairs) | 0% / 0% / 0% |
| samples+param | 19.9 | 19 | 17% | 17% / 2.6 | not computed (too many class pairs) | 11% / 11% / 7% |
| samples+param+catalog | 20.3 | 17 | 19% | 24% / 2.5 | not computed (too many class pairs) | 7% / 7% / 4% |

Single-sample accuracy by model (mean over intents):

| model | fifo | watchdog | arbiter | seqdet | s2p | edge_detect | counter | up_counter | load_reg | majority |
|---|---|---|---|---|---|---|---|---|---|---|
| haiku | 25% | 25% | 6% | 25% | 25% | 25% | 25% | 100% | 100% | 100% |
| sonnet | 25% | 25% | 6% | 25% | 25% | 25% | 25% | 100% | 100% | 100% |
| opus | 25% | 25% | 6% | 25% | 25% | 25% | 25% | 100% | 100% | 100% |
| gemini-3.5-flash-lite | 25% | 17% | 4% | 25% | 25% | 25% | 25% | 100% | 100% | 100% |
| gemini-3-flash-preview | 8% | 25% | 4% | 25% | 17% | 17% | 25% | 100% | 100% | 100% |
| gemini-3.6-flash | 17% | 17% | 6% | 25% | 25% | 8% | 25% | 100% | 100% | 100% |

Invalid readings by source and reason:

- sample, gemini-3-flash-preview: iverilog (1)
- sample, gemini-3.5-flash-lite: yosys (2)
- sample, gemini-3.6-flash: iverilog (1)
- sample, gemini-3.6-flash: yosys (1)

![Scaling](fig_scaling.png)
