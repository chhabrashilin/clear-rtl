<!--
Submission version for ICCAD 2027 (8 pages, IEEE two-column, double-blind). Source of every number: results/*.json via
experiments/report.py and experiments/e13_stats.py; long version: paper/draft.md. Before submission: convert to the
IEEE LaTeX template, check the page count, anonymize the artifact link, and verify references marked [verify] in
draft.md.
-->

# Consensus Is Not Intent: Formal Counterexamples as Clarifying Questions for LLM-Generated RTL

*Anonymous authors*

## Abstract

LLM generators of RTL are scored as if a natural-language specification determined one correct circuit. Often it
does not, and then no generator, and no consensus of generators, can beat the prior probability of the intended
behavior. We present CLEAR-RTL, which identifies intent instead of guessing it: an LLM enumerates the readings a
specification admits, PDR proves which readings are the same circuit, BMC finds short scenarios where they differ under
the block's environment contract, and the engineer answers a multiple-choice waveform question whose options are
guaranteed to be different behaviors. Two pilots measure the problem and the remedy. On VerilogEval v2's 71
sequential problems, 23 of 28 failures of two commercial models were not errors: 10 were formally the same circuit as
the reference, 3 followed text the reference contradicts, and 10 resolved points the prompt leaves open. On seven
ambiguous specifications with 40 hidden intents, six models from two families converged on one convention, so
cross-family consensus delivered the intended design 18% of the time; CLEAR-RTL delivered it 68% to 70% of the time
with 1.4 to 1.6 questions, and one yes/no review removed every remaining wrong commit. Relational invariants checked by
induction prove two FIFO encodings equivalent at depth 1024, the pipeline runs unchanged on OpenTitan's production
FIFO, and all 436 merges we re-checked hold for arbitrary power-up contents.

## I. Introduction

LLM agents now write RTL that compiles, simulates and passes formal checks. These checks establish that a design is
consistent with *some* reading of its specification, not that it is the reading the designer meant. Consider: "The
buffer must support simultaneous read and write operations and must indicate when it is full." Whether a write is
accepted when the FIFO is full and a read happens in the same cycle is not stated; both answers are defensible and
produce different hardware. From that sentence CLEAR-RTL produces this question:

| cycle | wr_en | wr_data | rd_en | A: write rejected when full | B: write accepted when full |
|---|---|---|---|---|---|
| 1-4 | 1 | 1, 2, 3, 4 | 0 | fills the FIFO | fills the FIFO |
| 5 | 1 | 5 | 1 | full=1 | full=1 |
| 6 | 0 | 0 | 0 | rd_data=1, **full=0** | rd_data=1, **full=1** |

*Which behavior is intended? (or: either is fine / this cannot happen / none of these)*

The two options are guaranteed by a model checker to be different circuits, the scenario is legal under the stated
interface, and the answer is directly a regression test. Answering "this cannot happen" records the upstream contract
"no write when full", which by Proposition 2 removes the question for good. Production IP agrees that such choices are real: OpenTitan's `prim_fifo_sync` exposes
`Pass` and `OutputZeroIfEmpty`, Intel's `scfifo` exposes `overflow_checking` and `lpm_showahead`, AMD's
`XPM_FIFO_SYNC` exposes `READ_MODE`. Vendors parameterize these points because they cannot decide them for their users.
An autonomous agent decides them silently.

If a specification is consistent with k behavioral classes, any procedure that sees only the specification outputs a
class independent of the intent, so its accuracy is at most the largest prior class probability (1/k under randomized
intent). More samples, better models and self-consistency move an agent toward the most conventional reading, not
toward the intent. The bound also covers acceptance by agreement: cross-model formal consensus [NoTB] certifies that
models share a convention. Only information from outside the specification can break the ceiling.

CLEAR-RTL obtains that information with the fewest possible questions, each grounded in a formal witness (Fig. 1 in
the long version). Our contributions:

1. **A formulation** of specification ambiguity as observational-equivalence classes under an environment contract
   and an observer, with an autonomy ceiling that also bounds consensus (Corollary 1) and a monotonicity result for
   contracts.
2. **CLEAR-RTL**, combining LLM reading enumeration, PDR merges, contract-respecting BMC witnesses, relational
   invariants learned on small instances and checked by induction at full size, witness lifting, waveform questions
   with abstention, and a confirmation review that removes silent acceptance.
3. **Two pilots of an intent-aware evaluation**: an audit of what VerilogEval failures are made of, and a comparison
   against sampling, majority vote and cross-family consensus with LLM-written readings and hidden intents.
4. **Evidence that the formal machinery is ready**: proofs to depth 1024 with two independent engines, production IP
   (OpenTitan), soundness under arbitrary power-up contents, and nine configuration hazards of formal flows that
   cross-engine checks exposed.

## II. Problem

Let H be candidate readings of a specification, each a synchronous circuit with the same interface. An environment
contract E is a predicate on input sequences (and outputs); an observer O maps output sequences to what the user sees.
Readings h, h' are equivalent under (E, O) if O agrees on all E-legal traces. Classes C1..Ck partition H; the intent is
one class (or none, if H misses it).

**Proposition 1 (autonomy ceiling).** A procedure whose output depends only on the specification is correct with
probability at most max_i π(C_i), where π is the prior over intents; 1/k under uniform intent.

**Corollary 1 (consensus is not intent).** Any acceptance rule computed from generated candidates alone, including
proved agreement across model families, obeys the same bound on ambiguous items.

Both statements are simple, and that is the point: the field's evaluations
ignore them. Benchmarks score agreement with one reference; consensus checkers accept agreement among models. On an
ambiguous item both reward the most conventional reading and penalize a defensible alternative.

**Proposition 2 (contracts merge).** Strengthening E or coarsening O can only merge classes. Hence a question about
the contract ("can a write arrive when full?") can remove design questions; under the usual FIFO contract and a
consumer that reads data only when valid, all nine FIFO readings of our pilot are one class.

A question is a trace; its options are the distinct observable behaviors of the live classes on it. Identification
with generalized binary search needs at most ⌈log_m k⌉ questions with m-way answers in the best case and is
near-optimal greedily; with noisy answers we use a Bayesian information-gain policy that stops at posterior 0.95 and
reports "unresolved" rather than guessing. Answers may also be "either is fine", "this cannot happen" (refines E) or
"none of these" (abstain).

## III. CLEAR-RTL

**Evidence scale.** Every pair of readings ends with one of four
verdicts: *proved* equivalent (unbounded proof, cross-checked), *witnessed* different (a replayed scenario),
*bounded* (no difference up to a depth), or *unknown*. Only proved pairs merge; only witnessed pairs produce
questions; bounded and unknown pairs are reported to the engineer as open risks rather than hidden.

**Reading generation.** An LLM is asked to find the points where competent engineers could write designs that behave
differently on the same input sequence, and to write one module per reading (*enumeration*), optionally seeded with a
convention catalog mined from production IP (boundaries, simultaneity, priority, latency, idle values, reset,
persistence, capacity, saturation). Independent samples are added.

**Triage.** Every reading is validated (elaboration, interface, compilation). Readings are simulated on a bank of
random traces from reset; different outputs separate two readings for certain, with the diverging trace as a replayed
witness. Readings with identical outputs are merged only if ABC's PDR proves the miter unsatisfiable *and* 300
four-state random runs agree; an unknown verdict never merges. Witnesses are replayed in an independent simulator, and
contract-respecting witnesses come from a product machine with a sticky legality monitor, so a question never shows an
illegal scenario. Proofs are re-checked with unconstrained power-up values for state that reset does not set.

**Proofs that scale.** Two encodings of one behavior (an occupancy counter versus wrap-bit pointers) need a relation
between their states. Houdini filters templates (equalities and differences of counters and pointers, low pointer
bits, memories) to the largest inductive subset on a small instance; the surviving relations are instantiated at the
target size and checked by a base case and a one-step inductive step with two engines that share neither encoding nor
solver (ABC `ind` on the AIG, Yosys SAT on its netlist). PDR is the wrong engine for this check: it relearns the
strengthening clause by clause.

**Witnesses that scale.** Minimized witnesses at two small sizes are written as run-length segments, segment lengths
are fit linearly, extrapolated, and replayed at the target size; replay is the check, so lifting can fail but cannot
produce a false witness.

**Product machine.** For contracts, both
readings share inputs in a product whose sticky `env_bad` register latches the first illegal cycle; the property is
"outputs agree, or the environment has misbehaved", so every witness is legal for both readings. Observers are
wrappers that mask outputs (for example, data observed only with its valid flag) or delay them by a fixed number of
cycles. When any reading resets to a non-zero state, the wrapper forces a reset in the first formal cycle with all other
inputs at 0, matching replay.

**Questions and confirmation.** Questions come from rich witnesses (bank traces truncated at the first divergence),
capped at four options for readability. After identification, the engineer reviews the chosen design on one random
40-cycle scenario; a mismatch turns a commit into an abstention. A correct design can never fail this review.

## IV. Evaluation

All experiments use Yosys 0.69, ABC and Icarus Verilog (12 for VerilogEval, 13 otherwise). Every proof is cross-checked
by four-state simulation and every witness by replay.

### A. What are benchmark failures made of? (Study A pilot)

We generated two Claude Haiku samples and one Claude Sonnet sample for each of the 71 sequential problems of
VerilogEval v2 spec-to-RTL, prompts verbatim, scored by the benchmark's own testbench, flags and timeout: 185 of 213
pass (86.6% and 87.3%). Each failure was compared formally with the reference from reset, waveform-specified problems
were replayed against the prompt's own waveform under both timing conventions, and failures were labeled with a rubric
fixed in advance (Table I).

**Table I.** The 28 failures.

| what the failure is | samples | evidence |
|---|---|---|
| power-up value the prompt never gives | 9 | formally equivalent; the reference sets it in an `initial` block; one prompt says "there is no reset" |
| testbench race | 1 | formally equivalent; `resetn` changes in the same time step as the clock edge |
| reference contradicts prompt | 3 | the text opens a valve on a rising level, the reference on a falling one |
| output latency left open | 5 | done or shift-enable one cycle apart; no timing in the text |
| counting boundary left open | 2 | "more than 20 cycles", different first counted cycle |
| waveform timing convention | 2 | samples reproduce the printed waveform if inputs change just before the edge, the reference if just after |
| reset behavior left open | 1 | a falling edge across the release of reset |
| **error** (contradicts a sentence or the waveform) | **5** | |

Only 18% of failures are errors. Counting only errors, pass rates would be 97.2% and 98.6%. On three problems every
sample of both models failed identically; a consensus checker would have accepted their shared convention.

### B. Can questions recover intent when LLMs write the readings? (Study B pilot)

Ten specifications in VerilogEval-style format (seven ambiguous, three fully specified controls) were given to six
models: Claude Haiku, Sonnet and Opus, Gemini 3.5 Flash-Lite, 3 Flash and 3.6 Flash, three samples each (175 of 180
valid). Enumeration used
Claude Sonnet and Gemini 3 Flash, with and without the catalog. Forty hidden intents, never shown to any model, were
answered by a simulated engineer who runs the intent on each question. Table II pools them (95% bootstrap intervals over
specifications).

**Table II.** Delivered designs over 40 hidden intents.

| method | correct design | wrong design | questions |
|---|---|---|---|
| single sample | 16% [10, 24] | 84% | 0 |
| majority vote of 18 samples | 18% [11, 25] | 82% | 0 |
| cross-family consensus | 18% [11, 25] | 82% | 0 |
| CLEAR-RTL on the samples | 30% [22, 43] | 55% | 0.8 |
| CLEAR-RTL + enumeration | 68% [45, 96] | 18% | 1.4 |
| CLEAR-RTL + enumeration with catalog | 70% [50, 96] | 20% | 1.6 |
| ... + one confirmation review | 68% to 70% | **0%** | +1 |

*Consensus is a convention.* On four specifications all 16 to 18 valid samples formed one or two classes; consensus
was never deferred and was right for the one intent its convention matched, the ceiling of Proposition 1.
*Questions about samples are not enough*: samples covered 12 of 40 intents, and on the rest CLEAR-RTL found nothing to
ask and committed wrongly 22 times. *Enumeration closes most of the gap*: coverage 27 to 28 of 40, including every
intent of four specifications and both axes the catalog does not name (sequence overlap, bit order); the catalog
itself added little. *Confirmation removes silent acceptance*: one review caught 22 of 22, 7 of 7 and 8 of 8 wrong
commits. Two cautions: minimized witnesses, though shorter, increase silent acceptance (FIFO: 2 wrong commits versus 2
justified abstentions with rich witnesses), and on fully specified controls enumeration invents distinctions that cost
up to 2 questions. With 10% wrong answers the Bayesian policy kept 81% correct outcomes with enumeration, where
elimination fell to 71%.

### C. Production IP

Run unchanged on OpenTitan's `prim_fifo_sync`, with its parameters `Pass` and `OutputZeroIfEmpty` as the readings
(two semantics-preserving front-end patches), triage finds four behaviors, one three-cycle question separating all of
them (a write into the empty FIFO, then a reset), and a proof that `OutputZeroIfEmpty` is irrelevant to a consumer that
reads data only when valid, under 10 s per configuration:

| cycle | rst | wvalid | wdata | rready | Pass=0, OZIE=0 | Pass=0, OZIE=1 | Pass=1, OZIE=0 | Pass=1, OZIE=1 (default) |
|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 0 | rvalid=0 rdata=0 | rvalid=0 rdata=0 | rvalid=0 rdata=0 | rvalid=0 rdata=0 |
| 2 | 0 | 1 | 1 | 0 | rvalid=0 rdata=0 | rvalid=0 rdata=0 | **rvalid=1 rdata=1** | **rvalid=1 rdata=1** |
| 3 | 1 | 0 | 0 | 0 | **rvalid=0 rdata=1** | rvalid=0 rdata=0 | **rvalid=0 rdata=1** | rvalid=0 rdata=0 |

Cycle 2 separates `Pass` (same-cycle fall-through, the axis AMD calls `READ_MODE` and Intel `lpm_showahead`); cycle 3
separates `OutputZeroIfEmpty` (whether a stale item is visible during reset). The storage of this FIFO is never reset;
a four-state simulation sees the `OutputZeroIfEmpty` difference at the first cycle after power-up, while the
two-valued formal model needs the three-cycle warm-reset scenario above. For a security reviewer this observer question is a threat-
model question: whether anything can sample data while it is not valid.

### D. Scaling and soundness

![Fig. 1](../results/fig_scaling.png)

*Fig. 1. Time to a verdict as the FIFO grows (log scale). Left: equivalence proofs between two state encodings.
Right: the FULL_RW witness. Open markers: the engine gave up.*

**Table III.** Proving two FIFO encodings equivalent.

| depth | state bits | plain PDR | ABC `dprove` | invariant + PDR | invariant + 1-induction (ABC / Yosys SAT) |
|---|---|---|---|---|---|
| 16 | 162 | 31 s | 112 s | 3.2 s | 0.7 s / 0.3 s |
| 64 | 556 | gave up | gave up (900 s) | 36 s | 1.1 s / 0.8 s |
| 256 | 2,102 | not run | not run | gave up | 7.6 s / 36 s |
| 1024 | 8,256 | not run | not run | gave up | 47 s / 756 s |

Houdini found the invariant at depth 4 in 0.7 s; ABC's signal correspondence merges only 4 of 59 state bits because
the needed relation is arithmetic (`count = wp - rp`). The same invariant is not inductive on Yosys's default memory
mapping at any depth: invariants must name state that survives elaboration. Wrong invariants never merge (with the same
invariant, the non-equivalent control pair fails induction at depths 4 to 1024). Lifted witnesses reach the 1026-cycle FULL_RW scenario at depth 1024 in about 1 s, where
BMC is out of reach and 1000-cycle random simulation cannot fill the FIFO; folding renders it as a four-row question.

A control shows why zero-initialized proofs are unsound (non-reset storage observed before its first write is "proved"
equal to zero); all 436 merges of our experiments survive the power-up model. A fixed-delay observer proves the
arbiter's registered and combinational grants equal up to one cycle (8 of 8 pairs), halving its classes for a
latency-insensitive user, while correctly refusing to merge an off-by-one timeout.

**Hazards.** Nine configuration errors would otherwise have produced wrong verdicts or questions, among them an
unsound miter option (`-ignore_gold_x`), an all-zero initial state that is not the reset state, an invariant
invalidated by netlist encoding, a misread induction depth, a replay harness that leaked state between traces through
non-reset memory, constant miters reported undecided, and free inputs during a forced reset. Each surfaced as a
disagreement between independent engines or a failed control. An agent that consumes formal verdicts should treat a
single engine's answer as a claim.

**Threats to validity.** The hidden intents of the Study B pilot were written by us; two of their axes (sequence
overlap, serial bit order) are outside the catalog, and enumeration found both, but intents written by others may be
harder. The Study A labels come from one annotator with a rubric fixed in advance and
a cited piece of evidence per label; 10 of 28 labels rest on a formal proof alone. Bootstrap intervals over seven
specifications are wide. The simulated engineer answers perfectly unless noise is injected; with 10% wrong answers the
Bayesian policy lost one point of correct outcomes, elimination nine.

## V. Related Work

*LLM RTL generation and verification* (MAGE, Spec2RTL-Agent, AIvril, Veri-Sure, VeriRefine) closes the loop with
simulation and formal feedback to repair code, not to ask about intent. *Ambiguity-aware RTL generation* (SpecLens,
VClare, VRank, VFocus) uses behavioral divergence among candidates to rank designs or repair specifications
automatically; NoTB accepts designs by cross-model sequential-equivalence consensus. All must guess on genuinely
ambiguous items (Corollary 1). *Clarification in software* (ClarifyGPT, TiCoder, SpecFix) and its benchmarks
(HumanEvalComm, Ambig-SWE) ask in natural language or repair specifications; Ambig-SWE finds that detecting
underspecification is the bottleneck, which CLEAR-RTL answers with proofs and witnesses. *Query learning* (Angluin's
L*, oracle-guided synthesis, question selection) gives the identification framework; we add readable temporal
questions, contracts and observers, and abstention. *Sequential equivalence* (van Eijk's signal correspondence, ABC
`scorr`/`dprove`, Jasper SEC) and *latency-insensitive equivalence* (KAIROS, bounded latency checking) supply engines
that CLEAR-RTL composes. *Benchmark audits* of VerilogEval and RTLLM report errors; our audit measures
underdetermination.

## VI. Deployment and Limitations

The least risky deployment is an IP configuration assistant: the readings are a vendor's parameters, no RTL is
generated, and the output is parameter values plus the witness tests that justify them. Specification review at the
architecture-to-RTL hand-off and a clarification step inside agentic flows follow; in all three, answers become
regression tests, contract assertions and traceable requirement records, and unresolved points stay parameters.
Limitations: hidden intents were written by the authors; one annotator labeled the audit; the engineer is simulated;
designs are block-level; handshake (data-dependent) latency and multiple clocks are not handled; and Gemini models were
limited to a free tier. A human study of answer accuracy and time, intents written by others, and larger IP are the
next steps.

## VII. Conclusion

When a specification is ambiguous there is no correct circuit to generate, only a correct question to ask. On a public
benchmark most failures we examined were such questions in disguise; with LLM-written readings, models agreed on a
convention while the intent varied, and CLEAR-RTL turned that agreement into one or two waveform questions and a
review, delivering the intended design about four times as often as consensus.

## References (abbreviated; full list in the long version)

VerilogEval v2 (Pinckney et al., TODAES 2025); RTLLM 2.0 (ICCAD 2024); CVDP (2025); NoTB (arXiv:2608.21962); SpecLens
(ASP-DAC 2027); VClare (arXiv:2607.24854); VRank (ISQED 2025); VFocus (SOCC 2025); VeriRefine (arXiv:2607.18519);
MAGE (DAC 2025); Spec2RTL-Agent (2025); Veri-Sure (arXiv:2601.19747); ClarifyGPT (FSE 2024); TiCoder (TSE 2024);
SpecFix (ASE 2025); HumanEvalComm (FSE 2026); Ambig-SWE (ICLR 2026); Angluin (1987); Jha et al. (ICSE 2010); Ji et al.
(PLDI 2020); Golovin and Krause (JAIR 2011); Bradley (VMCAI 2011); Een et al. (FMCAD 2011); Biere et al. (TACAS 1999);
Flanagan and Leino (FME 2001); van Eijk (TCAD 2000); Mishchenko et al. (ICCAD 2008); Carloni et al. (CAV 1999);
KAIROS (FMCAD 2019); Pan and Batten (MEMOCODE 2023); OpenTitan prim_fifo_sync; Intel scfifo; AMD XPM_FIFO_SYNC; Wilson
Research Group 2024.
