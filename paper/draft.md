<!--
Author notes (not part of the paper)
- Status: manuscript draft v3. Pilot numbers come from results/*.json via experiments/report.py; rerun
  tools/run_pilot.sh all, tools/run_gaps.sh all and tools/report.sh before submission.
- Citations marked [verify] were not confirmed against the publisher record; check them before submission.
-->

# CLEAR-RTL: Formal Counterexamples as Clarifying Questions for Agentic RTL Design

**Keywords:** RTL generation, specification ambiguity, intent identification, model checking, sequential
equivalence, active learning, LLM agents, IP configuration

## Abstract

Spec-to-RTL generators are evaluated as though a natural-language specification determined one correct circuit.
Often it does not. When a specification admits k observationally distinct behaviors, no autonomous generator can be
correct with probability above the prior mass of the intended behavior, regardless of model capability, tool feedback
or test-time compute, and the same bound holds for consensus: agreement among generators, even formally proved
agreement, measures a shared convention, not the designer's intent. We present CLEAR-RTL, which identifies intent
instead of guessing it. It has an LLM enumerate the readings a specification admits, proves which readings are the
same circuit, finds short cycle-level scenarios where they differ under the block's environment contract, and asks
the engineer a multiple-choice waveform question whose options are guaranteed to be different behaviors, abstaining
when no reading matches. We measure both halves of the problem. In a pilot audit of VerilogEval v2, 23 of 28 failures
of two commercial models on its sequential problems were not errors: 10 were formally the same circuit as the
reference, 3 followed text that the reference contradicts, and 10 resolved points the prompt leaves open. In a pilot
with LLM-written readings and 40 hidden intents over seven ambiguous specifications, six models from two families
agreed on one convention so consistently that cross-family consensus delivered the intended design 18% of the time;
CLEAR-RTL with enumerated readings delivered it 68% to 70% of the time with 1.4 to 1.6 questions, and one yes/no review
of the chosen design removed every remaining wrong commit. The formal machinery scales and holds on real IP: Houdini
invariants checked by induction prove two FIFO encodings equivalent at depth 1024 (8,256 state bits, two independent
engines), lifted witnesses reach depth 1024 in a second, the pipeline runs unchanged on OpenTitan's production FIFO
with its own parameters as readings, and every proof we re-checked holds for arbitrary power-up contents. Building it
exposed nine configuration hazards in formal flows, each caught only by disagreement between independent engines or
by a control. We map the method onto IP configuration, specification review and agentic design flows, and define an
intent-randomized evaluation protocol for the field.

## 1. Introduction

### 1.1 One sentence, several circuits

LLM agents now write RTL that compiles, simulates and passes formal checks [1, 2, 8, 9]. These checks establish that
a design is consistent with some reading of its specification. They do not establish that it is the reading the
designer meant. Consider the requirement:

> "The buffer must support simultaneous read and write operations and must indicate when it is full."

It does not say whether a write is accepted when the FIFO is full and a read happens in the same cycle. Both answers
are defensible, they produce different hardware, and a testbench that never fills the FIFO cannot tell them apart.
From that one sentence, CLEAR-RTL's formal triage produces this question:

| cycle | wr_en | wr_data | rd_en | A: write rejected when full | B: write accepted when full |
|---|---|---|---|---|---|
| 1-4 | 1 | 1, 2, 3, 4 | 0 | fills the FIFO | fills the FIFO |
| 5 | 1 | 5 | 1 | full=1 | full=1 |
| 6 | 0 | 0 | 0 | rd_data=1, **full=0** | rd_data=1, **full=1** |

*Which behavior is intended? (or: either is fine / this cannot happen / none of these)*

The question is six cycles long, it is posed in the vocabulary engineers already use (a waveform), and its two
options are guaranteed by a model checker to be different circuits. Its answer is directly a regression obligation.

This is not a toy concern. Production FIFO IP resolves exactly these questions with configuration parameters:
OpenTitan's `prim_fifo_sync` has a `Pass` parameter ("allow requests to pass through empty FIFO") and an
`OutputZeroIfEmpty` parameter [41]; Intel's `scfifo` has `overflow_checking` and `underflow_checking`, which decide
what a write when full or a read when empty does, and `lpm_showahead`, which decides read latency [42]; AMD's
`XPM_FIFO_SYNC` has a `READ_MODE` of standard or first-word-fall-through, and its effective depth changes with the
mode [43]. The vendors did not decide these conventions for their users. Someone still has to, and in an agentic flow
that someone is the agent unless it asks.

### 1.2 The autonomy ceiling, and why consensus does not lift it

If the specification is consistent with k behavioral classes and the designer's intent is one of them, any procedure
that sees only the specification outputs a class that is independent of the intent. Its accuracy is at most the
largest prior probability of a class, and at most 1/k when intent is randomized (Proposition 1). More capable models,
more samples, better testbenches and self-consistency voting cannot raise this ceiling; they move an agent toward the
most conventional reading. The same holds for acceptance rules built on agreement (Corollary 1). NoTB [29] clusters
designs from several model families by sequential equivalence checking and accepts a design when families agree,
which is a strong, testbench-free correctness signal for well-specified tasks. On an ambiguous task it certifies that
the families share a convention. SpecLens reports being "less reliant on benchmark-aligned priors" [10], VClare repairs
vague, contradictory and incomplete specifications automatically [11], and SpecFix rewrites ambiguous software
requirements toward one sampled interpretation without a human [30]. All are valuable, and on a genuinely ambiguous
item all must still guess. Only information from outside the specification, such as an answer from the engineer, can
break the ceiling.

### 1.3 Why now

Two trends make this matter now. First, autonomy: EDA vendors have announced agentic flows that execute front-end
design and verification with little human involvement, including Cadence's ChipStack AI Super Agent [45] and
Synopsys's AgentEngineer [46]. The more autonomous the flow, the more decisions it makes that the specification does
not determine, and the less often a human sees them. Second, cost: the 2024 Wilson Research Group study reports that
only 14% of IC/ASIC projects achieved first-silicon success, the lowest level in two decades [38], and the study series
has long identified changing, incorrect and incomplete specifications as a recurring source of functional flaws [39].
An agent that silently resolves a specification ambiguity converts a question that costs minutes into a bug that is
found, at best, in integration.

### 1.4 What is new

Behavioral divergence among sampled candidates is already used to rank RTL (VRank [12], VFocus [13], SpecLens [10]),
to repair specifications (VClare [11]), and to cluster designs by proved equivalence (NoTB [29]); in software,
divergence among sampled programs triggers clarifying questions (ClarifyGPT [14]; TiCoder [15] asks users to approve
tests) or automatic requirement repair (SpecFix [30]); and the idea of querying an oracle on distinguishing inputs is
classic in program synthesis and automata learning [25, 26, 27]. We do not claim any of these ideas individually.
CLEAR-RTL's contribution is their combination for hardware, where three properties change the problem:

1. **Behaviors are temporal and deep.** A distinguishing scenario may need a full FIFO or a timer that has run for N
   cycles. Random simulation rarely reaches such states (Section 5.2), so questions must come from a model checker,
   and for large parameters from a model checker plus witness lifting (Section 3.4).
2. **Merging must be proved.** Asking about two readings that are the same circuit wastes the engineer's time, and
   merging two that are not loses the intent silently. Simulation can split candidates but never justify a merge. We
   merge only on an unbounded proof, and make those proofs scale with automatically found relational invariants
   (Section 3.3).
3. **Meaning depends on the environment and the observer.** Whether a FIFO accepts a write when full is irrelevant if
   no user ever writes when full. CLEAR-RTL makes the environment contract and the observation model first-class,
   proves which ambiguities they make irrelevant, and asks about them when that is cheaper (Section 3.5).

Around these we add query complexity results, a Bayesian policy for wrong answers, abstention when the intent is
outside the hypothesis space, an evidence ledger that records what each conclusion rests on, and a cross-engine
discipline that caught nine configuration hazards in our own pipeline (Section 5.13).

### 1.5 Contributions

- **C1. Formulation.** Specification ambiguity for RTL as observational equivalence classes under an environment
  contract and an observation model, with an autonomy ceiling that also bounds consensus-based acceptance, query
  complexity bounds, a monotonicity result for contracts, and a four-level evidence scale.
- **C2. Method.** CLEAR-RTL: PDR merging, relational invariants found by Houdini on a small instance and checked
  by induction at the target size, contract-respecting BMC witnesses, witness lifting across design sizes,
  cross-engine replay, counterexample minimization and folding, waveform questions with five answer types,
  factored triage, and Bayesian identification with abstention.
- **C3. Evaluation.** Sixteen experiments with open tools (Yosys, ABC, Icarus Verilog), including two pilots of the
  full study: a Study B pilot with readings written by six LLMs from two families and 40 hidden intents (E13), and a
  Study A pilot that dissects every failure of two commercial models on VerilogEval v2's sequential problems (E15).
  The others measure triage, the formal versus simulation gap, proof and witness scaling, environment contracts,
  identification with perfect and noisy answers, silent acceptance and its remedies, latency-insensitive observation,
  power-up soundness, and a production IP block (OpenTitan's `prim_fifo_sync`, with its configuration parameters as
  the reading space), and they document nine configuration hazards in formal flows that only cross-engine checks and
  controls caught.
- **C4. Industrial analysis.** Evidence from production IP that the hypothesis spaces are real, five deployment
  scenarios, a mapping onto commercial sequential-equivalence and formal tools, and the risks that deployment must
  manage.
- **C5. Evaluation methodology.** Intent-randomized scoring, a benchmark audit that separates implementation errors
  from defensible readings, and a staged evaluation plan including a human study and an industrial field pilot.

Section 2 formalizes the problem, Section 3 describes the method, Section 4 the implementation, and Section 5 the
pilot. Section 6 discusses industrial application, Section 7 the full evaluation plan, Section 8 related work,
Section 9 what would change if the approach holds up, and Section 10 limitations and open problems. Appendix A is a
register of every gap we found in this work and its status.

## 2. Problem formulation

### 2.1 Readings, environments and observations

Let S be a specification and H = {h1, ..., hn} a set of candidate readings, each a synchronous circuit with the same
interface, started from reset. An environment contract E is a set of legal input sequences, usually given as a
per-cycle legality predicate over inputs and outputs (for example, "never write when full"). An observation model O
maps an output trace to what the consumer can see; for instance, `rd_data` is only observed in cycles where
`rd_valid` is high. Two readings are observationally equivalent under (E, O), written hi ≡ hj, if
O(hi(x)) = O(hj(x)) for every input sequence x that is legal under E for both readings. The behavioral classes are
C = H / ≡, with k = |C|. The designer's intent is a class c* in C; when no reading in H matches the intent we say the
hypothesis space is unrealizable.

A pair of readings is *distinguishable* if some legal input sequence separates them, and a witness is the shortest
such sequence. Classes are defined over unbounded traces; bounded search is one kind of evidence, not the definition.
The requirement that a witness be legal for *both* readings matters when the readings disagree on outputs that the
contract mentions: a scenario that is legal only under one reading is not a fair question, because the engineer could
reject it as impossible whichever reading they intend.

### 2.2 Evidence scale

Every claim CLEAR-RTL makes about a pair of readings carries one of four evidence levels:

| level | meaning | produced by | independent confirmation |
|---|---|---|---|
| proved | hi ≡ hj for all legal traces | PDR, possibly on a property strengthened by a checked invariant | second engine (SAT-based induction on the same invariant) and randomized simulation |
| witnessed | a concrete legal trace separates hi and hj | BMC counterexample, or a lifted trace | replay in an independent simulator, with a legality audit under E |
| bounded | no separating trace of length at most K | BMC without counterexample, no unbounded proof | none needed; never used to merge |
| unknown | solver timeout | any engine | none |

Only *proved* licenses merging two readings, and only *witnessed* licenses asking a waveform question about them. A
pair left at *bounded* or *unknown* is neither merged nor asked about with a waveform: the agent records it as an
unresolved assumption, and any natural-language question it asks instead is marked unverified. Requirements carry
provenance tags (stated, externally confirmed, inferred, unresolved, contradicted); an externally confirmed
requirement must cite the answered question that confirmed it.

### 2.3 Propositions

**Proposition 1 (autonomy ceiling).** Let A be any procedure, possibly randomized and with unlimited computation, whose
output depends on S, H and E but not on c*. If c* ~ π over C, then P[A outputs a reading in c*] ≤ max_c π(c). Under
uniform intent the bound is 1/k.

*Proof.* Given S, H and E, the output of A is independent of c*. For the output class a,
P[a = c*] = Σ_a P[A = a] π(a) ≤ max_c π(c). ∎

The proposition is elementary, but it changes how results should be read. On an item with k defensible readings, a
benchmark score measures how often a system lands on the benchmark author's reading. Differences between systems on
such items are differences in prior alignment, which are worth knowing about but are not differences in capability.
When conventions are strongly skewed, max π can be large (say 0.9), and the ceiling is then not a reason to ask; the
decision rule of Section 2.5 handles that case. The ceiling binds where conventions genuinely split, which is an
empirical question (Study A).

**Corollary 1 (consensus is not intent).** Let G be any generation procedure, using one model or many independent
model families, and let an acceptance rule decide, from S and the generated designs only, whether to accept one of
them. Under randomized intent, P[accepted design ∈ c* | accepted] ≤ max_c π(c).

*Proof.* The acceptance event and the accepted design are functions of S and of randomness independent of c*;
condition Proposition 1 on the acceptance event. ∎

Consensus methods such as NoTB [29] can therefore report high precision against a fixed benchmark reference (when the
benchmark author shares the generators' convention), but on items with several defensible classes their precision
under randomized intent is capped at max π. This is not a criticism of consensus as a correctness signal on
well-specified items; it says that consensus and clarification answer different questions, and that disagreement
among families (NoTB's "defer" set) is a natural place to ask.

**Proposition 2 (query complexity).** Suppose each question is a trace and its answer is the intended class's
observable behavior on that trace, so a question partitions the live classes into at most m groups. (a) Any strategy
needs at least ⌈log_m k⌉ questions in the worst case. (b) If the question pool contains a witness for every
distinguishable pair, the greedy policy that minimizes the expected number of surviving classes terminates after at
most k - 1 questions and identifies c* whenever the hypothesis space is realizable. (c) Its expected number of
questions is within a factor O(ln(1/min_c π(c))) of the optimal adaptive policy (generalized binary search [16, 17]).
With noisy answers, the EC² objective gives a comparable guarantee [18].

**Proposition 3 (questions with no value).** If hi ≡ hj is proved, every question about their difference has zero
expected information, and an agent may choose between them autonomously with no loss. Conversely, a witnessed pair
cannot be resolved without information that the specification does not contain, unless the agent accepts the risk in
Proposition 1.

**Proposition 4 (contracts only remove questions).** Let E' be a stronger contract than E (every input sequence legal
under E' is legal under E). Then hi ≡ hj under E implies hi ≡ hj under E', so every class under E' is a union of
classes under E, k' ≤ k, and every witness under E' is a witness under E.

*Proof.* Equivalence under E' quantifies over a subset of the traces quantified over under E. ∎

Proposition 4 makes contract questions safe to ask early: confirming a contract can only merge classes, never split
them. It also makes them worth asking early when they collapse many design questions at once. If a yes/no question
about the contract leads to k_yes or k_no classes, asking it first is worthwhile when
1 + P(yes) Q(k_yes) + P(no) Q(k_no) < Q(k), where Q is the expected number of design questions. The same holds for
questions about the observation model. Section 5.5 measures this.

Together these say what an agent should do with uncertainty: compute the classes under the agreed contract and
observation model, merge what is proved equal, ask about what is witnessed (and about the contract when that is
cheaper), and continue autonomously only on what is provably irrelevant or what the cost model says is not worth a
question.

### 2.4 Answers that are not options

Engineers do not always pick an option, and their other answers carry information. CLEAR-RTL accepts five answers:

| answer | meaning | effect |
|---|---|---|
| option X | the intended behavior on this scenario is X | live classes not producing X are dropped |
| either is fine | the difference is not observable to my consumer | the observation model is refined (for example "rd_data is ignored while rd_valid is low"), triage re-runs, and the affected readings are proved equivalent |
| this cannot happen | the scenario violates how the block is used | a contract is added to E (for example "no write when full"), triage re-runs; the contract becomes an assertion on the upstream block |
| none of these | no option matches my intent | abstention: the hypothesis space is unrealizable, and new readings are generated |
| I don't know | the person asked does not own this decision | the question is routed to the owner and the agent proceeds with the axis kept as a parameter (Section 3.7) |

The second and third answers are the bridge between the formal model and how engineers think: they convert a design
question into a statement about the environment or the observer, which Proposition 4 and its observation-model
analogue turn into proofs.

### 2.5 Decision rule and noisy answers

Let L be the loss of shipping an unintended class, q the cost of one question, and π the agent's prior over live
classes, estimated from the frequency of readings among sampled generations or from a convention survey. The agent
stops and commits to the most likely class when (1 - max π) L < q; otherwise it asks. When answers can be wrong, the
agent keeps a posterior over classes under a symmetric noise model (the answer matches the intended class's behavior
with probability 1 - ε, otherwise it is one of the other shown options), chooses the question with the largest
expected information gain, and stops when one class reaches posterior 1 - δ. If the budget runs out first it reports
the decision as unresolved instead of guessing. Section 5.7 measures the cost of this robustness.

## 3. Method

CLEAR-RTL runs in six stages. Stages 2 to 5 are where this paper's mechanisms live.

### 3.1 Reading generation

An LLM extracts atomic requirements, flags those that admit alternatives, and writes one candidate per combination of
alternatives. Independent samples of full designs from several model families are added (as in NoTB [29]), so that
ambiguities the extractor missed still show up as behavioral differences. A convention catalog seeds the extractor
with the axes on which hardware specifications most often split: boundary conditions (N or N + 1), simultaneity
(what a read and a write in the same cycle do at full or empty), priority between simultaneous events, latency
(registered or combinational outputs, show-ahead reads), idle values (hold, zero or don't-care), reset (synchronous or
asynchronous, reset values), persistence (sticky or pulsed flags, locked or re-arbitrated grants), capacity, and
saturation or wrap-around. The catalog can be mined from the configuration parameters of production IP (Section 6.2),
which is evidence that each axis is one on which competent engineers actually differ. Readings are kept as parameters
of a single parameterized design where possible (as in our pilot RTL), which makes deferred answers cheap
(Section 3.7).

### 3.2 Triage

For each pair of candidates a product machine runs both readings on the same inputs from reset and raises a flag
when their observable outputs differ on a contract-legal trace. A sticky register records whether the contract has
ever been violated, so a divergence counts only on fully legal prefixes, legal for both readings. The product is
exported as an AIG; ABC's PDR either proves the flag unreachable or returns a counterexample depth, and BMC (ABC
`bmc3`) returns the shortest witness [19, 20, 21].

Two refinements keep triage tractable. **Per-output miters** check each observable output in its own product; two
readings are equivalent iff every output is, so the split is sound and complete, and each miter keeps only that
output's cone of influence. **Factored triage** avoids the O(n²) pairs of a full pairwise check when readings are
combinations of a independent axes: for each axis it compares two readings that differ only in that axis, in a few
contexts of the other axes (all off and all on in the pilot), which costs O(a) checks instead of O(4^a). An axis that
is proved irrelevant in every tested context is a candidate for dropping; an axis whose verdict changes with context
interacts with others and is triaged pairwise within its interacting group. Testing a subset of contexts can miss an
interaction: an axis that is irrelevant in the tested contexts may matter in the context the engineer's answers
select. So before committing, CLEAR-RTL re-proves every dropped axis irrelevant in the identified context (one check
per dropped axis) and asks about it if that proof fails. With this re-check a missed interaction costs a question,
not correctness.

### 3.3 Proofs that scale: relational invariants

Proving two different state encodings equivalent (an occupancy counter versus wrap-bit pointers) needs a relation
between them. Plain k-induction cannot find it: with idle inputs the state does not change, so an unreachable state
pair whose outputs agree but whose bookkeeping does not can be held for any k cycles and then exposed. Bit-level PDR
can learn the relation in principle, but an arithmetic relation such as count = wp - rp needs many clauses, and our
pilot shows it stops scaling at FIFO depth 16 (Section 5.2).

CLEAR-RTL therefore proves the stronger property "outputs equal AND I", where I is a conjunction of relational
invariants, which implies "outputs equal". I is never trusted: a wrong I makes the strengthened property false or
non-inductive, so the proof fails and nothing is merged. Candidates come from templates over a verification view of
each reading's state (counters, pointers, pointer differences, low pointer bits, memories), and in the full system
also from an LLM that reads both RTL files. We filter them with Houdini [37]: start from all candidates, drop every
candidate that fails initially or after one transition from a state satisfying all remaining candidates, and repeat.
The result is the largest inductive subset of the candidates; if it contains every output equality, the readings
are proved equivalent. Houdini runs on a small instance of a parameterized design, and the surviving template names
are then instantiated at the target size and checked there by a base case and a one-step inductive step, run by two
engines that share neither encoding nor solver. We call this *learn small, check large*: the large check is the proof,
and the small run only proposes it. Induction, not PDR, is the right engine for the large check: PDR would have to
relearn the strengthening clause by clause (Section 5.3).

The verification view is exposed through ports that a `DBG` parameter enables; in commercial tools the same role is
played by SVA `bind` and hierarchical references. To keep the invariant honest, each port exposes only state that the
selected encoding actually uses, so an invariant cannot lean on dead registers.

### 3.4 Witnesses that scale: contracts, minimization and lifting

A witness must be legal under the contract for both readings (Section 2.1); the product machine enforces this, and
an audit replays every witness in simulation and re-checks legality cycle by cycle. Witnesses are minimized by
truncation after the first divergence and greedy zeroing of inputs, and data values are canonicalized (items
numbered 1, 2, 3, ...) so the question reads as a story.

BMC cost grows with the depth of the distinguishing state, so a deep FIFO is out of reach. But in a parameterized
design the shortest witness usually has the same shape at every size: fill, then do the corner operation. *Witness
lifting* finds minimized witnesses at two small sizes, writes each as run-length segments of control inputs, fits each
segment length as a linear function of the size, extrapolates to the target size, and replays the extrapolated trace
on the target-size readings, trying small corrections if the exact extrapolation does not diverge. The replay is the
check: a lifted trace counts as a witness only if the target-size readings really diverge on it. Lifting can fail; it
cannot produce a false witness. It is related to cutoff and small-model arguments in parameterized verification, but
needs no cutoff theorem because the result is confirmed on the real design.

### 3.5 Questions

Options are the distinct observable behaviors of the live classes on the scenario, so a question can have more than
two options (the watchdog question in Section 5.6 has four). Long scenarios are *folded*: consecutive cycles with the
same control inputs, unchanged outputs for every option and no disagreement are shown as one row ("cycles 2 to 1024,
1023 times: wr_en=1"), with data shown as a range. Contract and observation-model questions ("can a write arrive when
the FIFO is full?", "is rd_data meaningful while rd_valid is low?") are asked in natural language but are grounded the
same way: each is generated only when a witness exists whose legality or visibility depends on the answer, and its
expected value is computed from the class counts it would produce (Section 2.3).

### 3.6 Identification

Without noise, generalized binary search selects the question that minimizes the expected number of surviving classes,
breaking ties by scenario length. With noise, the Bayesian policy of Section 2.5 is used. Contract and observation
questions are scheduled first when their expected saving exceeds one question. A "none of these" answer triggers
abstention and new reading generation; a "cannot happen" or "either is fine" answer re-runs triage under the refined
model. After identification, two checks run before the agent commits. A *confirmation round* mutates the identified
class along convention-catalog axes that are not in H and asks the witness between the class and each mutant that is
not proved equivalent to it; an intent that matches the mutant reveals that H was too small, and the axis is added
(E11 shows why random confirmation questions are not enough). Then the agent's final design is proved equivalent to
the identified class under the agreed E and O, and dropped axes are re-proved irrelevant in that context
(Section 3.2).

### 3.7 Evidence ledger and artifacts

Each answer is stored with human provenance and produces artifacts that outlive the conversation:

- a **witness test**: the scenario and the expected outputs, added to regression;
- a **parameter value** when the axis is kept as a parameter, so a late answer changes a parameter, not the RTL;
- an **assertion or cover property** generalized from the answer, itself checked against the witness;
- a **contract assertion** for every "cannot happen" answer, to be proved on the upstream block (assume-guarantee);
- a **requirement record** linking the specification sentence, the question, the answer, its author and the
  artifacts, for requirement management tools and safety cases.

Unanswered questions remain visible as unresolved assumptions with the agent's default and its prior. Keeping an
unresolved axis as a parameter (as production IP already does) lets the agent proceed without blocking on the answer
and without hiding the decision.

### 3.8 Soundness discipline

Every verdict needs two engines that agree: invariant-based proofs are checked by two independent induction engines,
and every proof by randomized four-state simulation; witnesses are replayed in an independent simulator with a
legality audit, each trace in its own simulator process from power-up; the final design is proved against the
identified class. Proofs are also re-checked with unconstrained power-up values for state that reset does not set.
This discipline exists because building the pilot surfaced nine configuration hazards, in the miter, the initial
state, the netlist encoding, a tool option, our own replay and testbench harnesses, constant miters, the
zero-initialized model and the inputs during a forced reset, and every one of them showed up as a disagreement between two engines or a failed control
(Section 5.13).

## 4. Implementation

The pilot is written in Python (about 2,900 lines including experiments and reporting, plus 170 lines of Verilog for
our three cores) over open tools: Yosys 0.69 builds products and exports AIGs, ABC runs PDR, `bmc3` and induction,
Yosys's SAT engine runs Houdini and the second induction engine, and Icarus Verilog 13.0 replays witnesses, one
simulator process per trace, and runs four-state randomized cross-checks. Readings are parameters of one Verilog core
per design; a generated wrapper applies the observation model and, where needed, the forced first-cycle reset. The
OpenTitan FIFO enters the same way: an import script fetches the upstream RTL at a pinned commit, elaborates each
parameter configuration with Yosys, and writes a dispatcher core whose parameters are the reading axes. All experiments ran under WSL2 Ubuntu on a Windows 11 laptop; the code,
logs and result files are in the repository (Appendix D).

## 5. Pilot evaluation

**Designs and readings.** Three specifications with hand-written reading spaces, and one production IP block whose
reading space is its own parameter set (LLM-generated readings are part of the full study):

- **FIFO** (depth 4 unless stated, 4-bit data): "The buffer must support simultaneous read and write operations and
  must indicate when it is full." Axes: write accepted when full with a simultaneous read (FULL_RW), same-cycle bypass
  when empty (EMPTY_BYPASS), `rd_data` zero rather than held when idle (IDLE_ZERO); plus a second implementation of
  the conventional reading (occupancy counter versus wrap-bit pointers) and an out-of-hypothesis intent (full raised
  one entry early). Observation models: raw outputs, and `rd_data` observed only when `rd_valid` is high.
- **Watchdog**: "Assert timeout if kick has not been asserted for N cycles." Axes: N or N + 1 idle cycles
  (OFF_BY_ONE), sticky or pulsed timeout (PULSE); out-of-hypothesis intent N - 1.
- **Arbiter** (four requesters): "A round-robin arbiter grants one of four requesters at a time; a requester that has
  just been granted gets the lowest priority." Axes: a granted requester keeps the grant while it keeps requesting
  (HOLD), priority moves one position per decision rather than to the requester after the grantee (ROTATE_BY_ONE),
  grant one cycle after the request (REGISTERED), and after reset requester 0 counts as just granted (INIT_LAST);
  out-of-hypothesis intent: the search runs downward from the priority pointer.
- **OpenTitan `prim_fifo_sync`** (E12, depths 4 and 8, 4-bit data, valid/ready interface): production RTL from the
  upstream repository; readings are the IP's own parameters `Pass` and `OutputZeroIfEmpty`. Observation models: every
  output; `rdata` observed only with `rvalid`; the same with the occupancy output `depth_o` unused.
- **E13 (Study B pilot)**: ten one-sentence specifications with fixed module headers, the format of VerilogEval-style
  tasks: our FIFO, watchdog and arbiter, four new ones built on known ambiguity patterns (a 1011 sequence detector, an
  8-bit serial-to-parallel converter, a rising-edge detector, a counter with enable and clear), and three fully
  specified controls (an up-counter, a load register, a majority function). Readings are written by LLMs; hidden
  intents are 4 to 16 reference readings per specification along convention axes (40 in total), never shown to any
  model.
- **E15 (Study A pilot)**: the 71 sequential problems of VerilogEval v2 spec-to-RTL, with their official references
  and testbenches.

Every proof was cross-checked by randomized simulation (no divergence in any run) and every witness was replayed in
Icarus Verilog and, under a contract, audited for legality. All numbers are from `results/summary.md`.

### 5.1 E1 and E8: formal triage merges soundly and makes short questions

| hypothesis space | readings | pairs witnessed | pairs proved equal | behavioral classes | question length (cycles) |
|---|---|---|---|---|---|
| FIFO, raw outputs | 9 | 35 | 1 | 8 | 2 to 6 |
| FIFO, `rd_data` observed only with `rd_valid` | 9 | 30 | 6 | 4 | 2 to 6 |
| Watchdog | 4 | 6 | 0 | 4 | 9 to 11 |
| Arbiter (E8) | 16 | 120 | 0 | 16 | 1 to 3 (median 1) |

Each pair took a few seconds (AIG export, PDR, and BMC when needed). The two FIFO implementations of the conventional
reading were proved equivalent by PDR in under 2 s, while plain k-induction (Yosys `sat -tempinduct`) on the same
product failed at every length up to 20 (97 s), for the structural reason given in Section 3.3. Under the second
observation model the IDLE_ZERO axis is provably irrelevant, so its question is never asked (Proposition 3).

The arbiter behaves differently from the FIFO: all four of its axes are relevant, its 16 readings are 16 classes, and
every distinguishing scenario is at most 3 cycles long (median 1), because priority and latency conventions show up as
soon as two requesters compete. Short witnesses do not make the arbiter easy for an autonomous agent; they make it
cheap to ask. The whole 120-pair triage, with minimization and cross-checks, took 35 s. Building E8 also exposed a
second soundness problem in our own flow (Section 5.13).

### 5.2 E2: formal witnesses versus random-simulation clustering

We compare formal triage with the clustering signal used by simulation-based rankers, here with fair random stimulus
(1000 runs from reset per setting).

| ambiguity | size | first divergence (cycle) | sim, 100 cycles | sim, 1000 cycles | formal |
|---|---|---|---|---|---|
| FIFO FULL_RW | depth 4 / 8 / 16 | 6 / 10 / 18 | 90% / 41% / 3% | 100% / 100% / 83% | witnessed, 1.6 to 27 s |
| FIFO FULL_RW | depth 32 / 64 | 34 / 66 | 0% / 0% | 27% / 0.5% | whole-design miter timed out; per-output miters witnessed it in 93 s / 318 s |
| FIFO EMPTY_BYPASS (control) | depth 4 to 64 | 2 | 89% to 96% | 97% to 100% | witnessed, under 15 s |
| Watchdog OFF_BY_ONE | N = 4 / 8 / 16 / 32 / 64 | N + 1 | 97% / 16% / 0% / 0% / 0% | 100% / 84% / 0% / 0% / 0% | witnessed, under 3.5 s |
| same, kick biased to 10% | N = 16 / 32 / 64 | N + 1 | 93% / 25% / 0.5% | 100% / 99% / 6.8% | (same) |

![Figure 1](../results/fig_e2_detection.png)

*Figure 1. Share of runs that expose each deep ambiguity, by design size. Formal points are deterministic verdicts
(100% = a witness was found); open diamonds are whole-design solver timeouts, which carry no verdict and are not
drawn as detections. Where the whole-design line is not visible it lies under the per-output line.*

The control row matters: the shallow EMPTY_BYPASS ambiguity is found by simulation at every depth, so the gap tracks
how deep the distinguishing state is, not how large the design is. The whole-design miter did not scale: at FIFO
depths 32 and 64 both PDR (300 s) and BMC (600 s) timed out, which the ledger records as *unknown*, not as
equivalence. Per-output miters found the 34- and 66-cycle witnesses in 93 s and 318 s (at depth 64 the `rd_valid`
miter itself timed out and the witness came from the `full` miter), but did not rescue proofs: the two FIFO encodings
were proved equivalent at depths 4, 8 and 16 (3.8, 6.6 and 31 s for the whole miter) and at depths 32 and 64 every
engine timed out under both strategies. Sections 5.3 and 5.4 close both gaps.

Uniform random stimulus is the weakest simulation baseline. Rankers such as VRank use LLM-written testbenches, which
often include directed tests such as filling a FIFO. E2 shows that undirected simulation misses deep corners; whether
LLM-directed testbenches cover the corners that matter for ambiguity is measured in Study B (the mis-merge rate). The
lasting advantages of the formal route do not depend on that outcome: only a proof can justify a merge, witnesses are
minimal, and no testbench has to be written.

### 5.3 E5: relational invariants make equivalence proofs scale

Houdini ran once, at depth 4, over 39 templates: 6 SAT rounds, 0.7 s. It kept four relations, `A.count == B.wp -
B.rp`, equality of the low pointer bits (write and read), and equality of the storage arrays, plus the four output
equalities, so it proved the depth-4 pair equivalent. On the conventional versus FULL_RW pair it kept nothing. The
four relation names were then instantiated at each target depth and checked there from scratch.

| FIFO depth | state bits in the product | plain PDR (E2b) | invariant + PDR | invariant + 1-induction, ABC (s) | invariant + 1-induction, Yosys SAT (s) | same invariant, default memory mapping |
|---|---|---|---|---|---|---|
| 4 | 56 | proved, 3.8 s | proved, 0.4 s | 0.5 | 0.2 | not inductive |
| 8 | 93 | proved, 6.6 s | proved, 1.2 s | 0.4 | 0.4 | not inductive |
| 16 | 162 | proved, 31 s | proved, 3.2 s | 0.7 | 0.3 | not inductive |
| 32 | 295 | gave up (364 s) | proved, 6.1 s | 0.9 | 0.5 | not inductive |
| 64 | 556 | gave up (364 s) | proved, 36 s | 1.1 | 0.8 | not inductive |
| 128 | 1,073 | not run | proved, 278 s | 2.6 | 2.0 | not inductive |
| 256 | 2,102 | not run | gave up (909 s) | 7.6 | 36 | not inductive |
| 512 | 4,155 | not run | gave up (941 s) | 33 | 99 | not inductive |
| 1024 | 8,256 | not run | gave up (1,109 s) | 47 | 756 | not inductive |

The PDR column uses Yosys's default memory mapping, as in E2b; on the netlist that keeps the output register, PDR
proves the same depths more slowly (608 s at depth 128) and also gives up at 256. PDR does not need the strengthening
to be inductive, which is why it can use it on either netlist.

"1-induction" means a base case (the strengthened property holds in the first two frames from reset, ABC `bmc3`)
and an inductive step (from any state satisfying "outputs equal AND I" under any input, the next state satisfies it
too). ABC's `ind` works on the exported AIG and the Yosys SAT engine on Yosys's own netlist of the product, so the
two engines share neither the encoding step nor the solver. Both prove the strengthened property at every depth up
to 1024, where the product has 8,256 state bits; ABC needs 47 s. Every proof up to depth 256 also survived 300
random-simulation runs of 2,000 cycles with no divergence.

**Controls.** With the same invariant, the conventional versus FULL_RW pair is not inductive at depths 4, 64, 256 and
1024 (ABC), PDR refutes it with a real counterexample at depths 4, 64 and 256, and Houdini at depth 256 drops every
candidate. A wrong invariant therefore cannot merge two readings: it fails the step or the base case, and the pair
stays unmerged.

**Baselines without templates.** Inductive relations between two circuits are the classic engine of sequential
equivalence checking [51, 52], so we ran ABC's own flow on the plain miter. `dprove` proved depths 4 and 16 (58 s and
112 s) and timed out at depth 64 (900 s). Signal correspondence (`scorr`) merged only 4 of 59 state bits at depth 4
and 8 of 169 at depth 16, and PDR on the reduced miter proved depths 4 and 16 (0.4 s and 23 s) and gave up at 64.
Plain k-induction with k = 2, 5 and 10 was undecided at every depth, as in E1. We did not run these engines at 256
and 1024. They stop where plain PDR stops because signal correspondence looks for equal signals, and the relation
this pair needs is arithmetic across the two designs (`count = wp - rp`), which is what the templates supply.
Invariant plus induction proves depth 64 in about a second.

**PDR is the wrong engine once the invariant is known.** Strengthening the property helped PDR (depth 16 to depth
128) but did not carry it further, under either memory mapping. PDR does not use the strengthening as a lemma; it
learns its own clauses one blocked cube at a time, and an equality between two 1,024-entry arrays costs it thousands
of clauses. Its time grew six- to eightfold per doubling of the depth from 32 to 128 (6 s, 36 s, 278 s). Once a candidate strengthening is
known to be inductive, the cheapest sound check is the inductive step itself, which is one SAT call per depth. So
CLEAR-RTL uses Houdini to find the strengthening, two induction engines to check it at the target size, and PDR only
where no invariant is available.

**The invariant must name the state the checker sees.** By default Yosys moves the FIFO's output register into the
memory's read port, so the netlist holds a registered read address instead of `rd_data`. The behavior is unchanged,
but the invariant no longer constrains a register that the outputs depend on, and the same four relations are not
inductive at any depth on that netlist (last column). Exporting with `memory -nordff` keeps the register and the
names. PDR is indifferent to this (it proves through depth 128 on both netlists), which is how the problem first hid:
an earlier version of this pipeline confirmed PDR proofs with an induction command whose frame count we had misread
(ABC's `ind -F 1` checks zero transitions and can never succeed), so every confirmation came back undecided and we
first blamed the memory mapping for PDR's stall. Both mistakes were found by asking why two engines disagreed. In
commercial sequential-equivalence tools the same issue appears as the requirement that user lemmas refer to state that
survives elaboration and retiming.

### 5.4 E6 and E7: lifted witnesses and folded questions

Templates were learned from minimized BMC witnesses at sizes 4 and 8 and replayed at sizes 16 to 1024.

| ambiguity | learned template (segment: length) | target sizes verified | longest witness (cycles) | one-time cost at sizes 4 and 8 (s) | replay at size 1024 (s) | rows after folding, at 1024 |
|---|---|---|---|---|---|---|
| FIFO FULL_RW | write only: size; write and read: 1; idle: 1 | 7 of 7 | 1026 | 1.1 | 0.10 | 4 of 1026 |
| FIFO EMPTY_BYPASS | write and read: 1; idle: 1 | 7 of 7 | 2 | 1.4 | 0.03 | 2 of 2 |
| Watchdog OFF_BY_ONE | no kick: size + 1 | 7 of 7 | 1025 | 1.0 | 0.06 | 2 of 1025 |
| Watchdog PULSE | no kick: size + 2 | 7 of 7 | 1026 | 0.5 | 0.06 | 3 of 1026 |

![Figure 2](../results/fig_scaling.png)

*Figure 2. Time to a verdict as the FIFO grows, log scale. Left: equivalence proofs between the counter and pointer
encodings, by plain PDR, by PDR on the invariant-strengthened property, and by one-step induction on it with two
independent engines (base case included). Right: witnesses for the FULL_RW ambiguity. Open markers are the time at
which an engine gave up (no verdict). Lifting includes the one-time cost of the two small witnesses.*

In every case the exact linear extrapolation diverged on the first try, so no corrections were needed. At depths 32
and 64 the lifted witnesses are exactly the 34- and 66-cycle witnesses that per-output BMC needed 93 s and 318 s to
find. At depth 1024, where BMC is out of reach and 1000-cycle random simulation cannot even fill the FIFO, lifting
produced a verified 1026-cycle witness in about a second, almost all of it the one-time cost of the two small BMC
runs. Folding turns that witness into a four-row question (Appendix C), so a 1026-cycle scenario costs the engineer
no more reading than a 6-cycle one. Lifting worked because each witness has a regular shape; a witness whose
structure changes with size (for example, a corner that needs a size-dependent number of pointer wraps) would need a
richer template or plain BMC, and the replay check would reject a bad extrapolation rather than accept it.

### 5.5 E4: environment contracts make ambiguities irrelevant

FIFO depth 4, nine readings (eight axis combinations and the second implementation), under three contracts and two
observation models. Questions are counted as in E3, restricted to scenarios legal under the contract for every reading
still shown.

| contract | raw: classes | raw: questions max (mean) | valid-masked: classes | valid-masked: questions max (mean) | pairs proved equivalent (raw / valid) |
|---|---|---|---|---|---|
| none (E1, E3) | 8 | 3 (2.5) | 4 | 2 (2.0) | 1 / 6 |
| no write when full | 4 | 2 (1.5) | 2 | 1 (1.0) | 6 / 16 |
| no read when empty | 4 | 2 (2.0) | 2 | 1 (1.0) | 6 / 16 |
| both | 2 | 1 (1.0) | **1** | **0** | 16 / **36 of 36** |

Proposition 4 is visible row by row. "No write when full" merges every FULL_RW reading with its counterpart, "no read
when empty" does the same for EMPTY_BYPASS, and under both contracts with the valid-masked observer all nine readings
are one class: all 36 pairs are proved equivalent and no design question remains. Every witness was replayed and
audited for legality (all are at most 6 cycles), and every contract-relative proof survived 300 contract-respecting
random runs. Contracts did not hide genuine differences: the out-of-hypothesis reading (full raised one entry early)
remained distinguishable under every contract, because its difference is visible on legal traces.

Two practical consequences follow. First, asking about the contract first pays off when the contract is likely: a
joint contract question costs one question and, if confirmed, reduces the expected design questions from 2.5 to 1
(raw) or from 2 to 0 (valid-masked), so it is worth asking first when the engineer confirms it with probability above
2/3 (raw) or 1/2 (valid-masked). Second, the contract question often costs nothing extra: the FULL_RW question in
Section 1.1 shows a write arriving when the FIFO is full, and the answer "this cannot happen" removes the axis and
records the contract, which then becomes an assertion on the upstream block. Intel's `overflow_checking` parameter is
the alternative design choice, making the FIFO itself ignore such writes (Section 6.2); the question tells the
integrator which of the two situations they are in.

### 5.6 E3 and E8: identification against a hidden intent

Hidden intents were every class, each played by a different member of the class where one existed (so the agent never
saw the exact module it had to match), plus one intent outside the hypothesis space per design.

| hypothesis space | classes k | autonomous ceiling (uniform intent) | questions mean / max | lower bound | identified | out-of-hypothesis intent |
|---|---|---|---|---|---|---|
| FIFO, raw | 8 | 12.5% | 2.5 / 3 | 3 (binary), 2 (3-way) | 8 of 8 | abstained after 3 questions |
| FIFO, valid-masked | 4 | 25% | 2.0 / 2 | 2 | 4 of 4 | abstained after 2 questions |
| Watchdog | 4 | 25% | 1.0 / 1 | 1 (4-way) | 4 of 4 | abstained after 1 question |
| Arbiter | 16 | 6.25% | 2.5 / 3 | 4 (binary), 2 (6-way) | 16 of 16 | **accepted silently** after 2 questions; caught by one confirmation question (E11) |

The watchdog needs a single question: holding `kick` low for 11 cycles yields four different `timeout` waveforms,
one per reading, so one four-way question resolves both axes. The arbiter's questions have up to six options, so its
16 classes take 2.5 questions on average and at most 3, where binary search would need 4. The out-of-hypothesis FIFO intent (full raised
one entry early) agreed with some option on the first two questions and was caught only on the third.

**E11: the realizability gap, and a remedy.** The arbiter made gap G5 concrete. Its out-of-hypothesis intent, which
searches downward from the priority pointer, produced the same grants as the conventional class on both questions
asked, and was accepted. We tested two remedies on all three designs:

| remedy | catches the arbiter's out-of-hypothesis intent | cost on in-hypothesis intents |
|---|---|---|
| random confirmation questions from the witness pool | 9.2% with one question, 25.1% with three (11 of 120 pool witnesses expose the difference) | one question each |
| mutant-directed confirmation (Section 3.6) | yes, with one 1-cycle question | one question per catalog axis; 0 false alarms in 28 sessions |

Random confirmation is weak because the pool was built to separate in-hypothesis readings, not to expose deviations
from them. Mutant-directed confirmation works because it asks exactly the question that separates the identified
class from its neighbor along a known convention axis. It is only as good as the catalog: a deviation that no catalog
axis describes can still be accepted silently, which is why Study B measures the false-acceptance rate with
LLM-generated readings.

### 5.7 E9: identification with wrong answers

A simulated engineer answers wrongly with probability ε, picking one of the other shown options at random.
Elimination is the E3 loop; the Bayesian policy assumes ε_model = max(ε, 0.05), stops at posterior 0.95, and has a
budget of 4⌈log2 k⌉ + 2 questions. 400 sessions per cell, intents cycled over all classes.

| hypothesis space | k | ε | elimination: accuracy | elimination: questions | Bayesian: accuracy | Bayesian: unresolved | Bayesian: questions mean (max) |
|---|---|---|---|---|---|---|---|
| FIFO, raw | 8 | 0 | 100% | 2.50 | 100% | 0% | 4.50 (5) |
| | | 5% | 88.8% | 2.48 | 97.5% | 0% | 4.92 (9) |
| | | 10% | 81.0% | 2.47 | 96.3% | 0% | 5.99 (14) |
| | | 20% | 59.5% | 2.48 | 79.3% | 16.8% | 10.13 (14) |
| Watchdog | 4 | 0 | 100% | 1.00 | 100% | 0% | 1.00 (1) |
| | | 5% | 94.3% | 1.00 | 94.3% | 0% | 1.00 (1) |
| | | 10% | 91.0% | 1.00 | 99.0% | 0% | 2.19 (6) |
| | | 20% | 80.0% | 1.00 | 98.0% | 0.3% | 2.91 (10) |
| Arbiter | 16 | 0 | 100% | 2.50 | 100% | 0% | 2.75 (4) |
| | | 5% | 88.8% | 2.48 | 97.8% | 0% | 2.92 (7) |
| | | 10% | 80.2% | 2.47 | 97.5% | 0% | 4.29 (13) |
| | | 20% | 61.0% | 2.43 | 98.0% | 0.3% | 6.51 (18) |

Elimination degrades steadily with the error rate because one wrong answer removes the true class for good. At a 10%
error rate the Bayesian policy keeps accuracy between 96% and 99%, where elimination falls to between 80% and 91%,
at a cost of 1.2 to 3.5 extra questions. Three caveats. At zero noise the policy, configured for 5% noise, asks
confirmation questions it does not need (4.5 instead of 2.5 on the FIFO), so ε should be measured (Study C), not set
pessimistically. On the watchdog at 5% a single four-way answer already reaches the stopping threshold, so the
policy behaves exactly like elimination; the threshold δ, not only ε, sets the trade-off. And on the FIFO at 20% the
policy ran out of budget in 17% of sessions; it reported those as unresolved instead of guessing, so its accuracy
among resolved sessions was 95%. Errors here are symmetric and independent; an engineer who consistently misreads one
kind of waveform is not modeled.

### 5.8 E10: factored triage

| hypothesis space | relevant axes | context-dependent axes | predicted classes (2^r) | classes from all pairs | checks: factored vs all pairs |
|---|---|---|---|---|---|
| FIFO, raw | FULL_RW, EMPTY_BYPASS, IDLE_ZERO (3 of 3) | none | 8 | 8 | 6 vs 36 |
| FIFO, valid-masked | FULL_RW, EMPTY_BYPASS (2 of 3) | none | 4 | 4 | 6 vs 36 |
| Watchdog | OFF_BY_ONE, PULSE (2 of 2) | none | 4 | 4 | 4 vs 6 |
| Arbiter | HOLD, ROTATE_BY_ONE, REGISTERED, INIT_LAST (4 of 4) | none | 16 | 16 | 8 vs 120 |

Factored triage reproduced the all-pairs class structure exactly in all four spaces with up to 15 times fewer checks
(the FIFO's all-pairs count includes the second implementation), and found no context-dependent axis. That is partly a
property of our readings, whose axes act on separate parts of the logic; Study D measures how often axes interact in
real designs. With the re-check of dropped axes in the identified context (Section 3.2), a missed interaction would
cost one extra question, not a wrong design.

### 5.9 E12: the method on production IP

All designs so far were written by us. E12 runs the unchanged pipeline on OpenTitan's `prim_fifo_sync` [41], the
synchronous FIFO primitive of an open-source silicon root of trust, taken from the upstream repository at a pinned
commit. The reading space is not ours either: it is the IP's own configuration parameters `Pass` ("allow requests to
pass through empty FIFO") and `OutputZeroIfEmpty` ("always output 0 when FIFO is empty"), four configurations, each
elaborated by Yosys from the upstream RTL. Two mechanical, semantics-preserving patches were needed for the
open-source front end (a one-line package function inlined, a packed two-dimensional array declared as a memory);
`Secure` is 0 and the clear input is tied low (Appendix D). The FIFO has an asynchronous active-low reset (made
synchronous for the formal model by Yosys's `async2sync`) and an internal register that resets to 1, so the
forced-reset wrapper introduced for the arbiter (Section 5.13) was needed;
nothing else in the pipeline changed.

| observation model | FIFO depth | classes | pairs proved equal | question length (cycles) | questions to identify | classes identified |
|---|---|---|---|---|---|---|
| every output | 4 and 8 | 4 | 0 of 6 | 1 to 3 | 1 | 4 of 4 |
| `rdata` observed only with `rvalid` | 4 and 8 | 2 | 2 of 6 | 2 | 1 | 2 of 2 |
| same, `depth_o` left unconnected | 4 and 8 | 2 | 2 of 6 | 2 | 1 | 2 of 2 |

The production IP behaves like our FIFO. With every output observed, the two parameters are four behaviors, and one
three-cycle question separates all four: a write into the empty FIFO (cycle 2) shows whether data passes straight
through, and a reset after that write (cycle 3) shows whether the stale item remains visible on `rdata`.

| cycle | rst | wvalid | wdata | rready | Pass=0, OZIE=0 | Pass=0, OZIE=1 | Pass=1, OZIE=0 | Pass=1, OZIE=1 (default) |
|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 0 | rvalid=0 rdata=0 | rvalid=0 rdata=0 | rvalid=0 rdata=0 | rvalid=0 rdata=0 |
| 2 | 0 | 1 | 1 | 0 | rvalid=0 rdata=0 | rvalid=0 rdata=0 | **rvalid=1 rdata=1** | **rvalid=1 rdata=1** |
| 3 | 1 | 0 | 0 | 0 | **rvalid=0 rdata=1** | rvalid=0 rdata=0 | **rvalid=0 rdata=1** | rvalid=0 rdata=0 |

*(OZIE = OutputZeroIfEmpty; `wready`, `full` and `depth_o` agree in all four and are omitted.)*

When `rdata` is observed only together with `rvalid`, as the valid/ready protocol intends, `OutputZeroIfEmpty` is
provably irrelevant (both merges proved by PDR in under 3 s and confirmed by 300 four-state random runs), and the
remaining question is the latency one: does a write into an empty FIFO appear on the read side in the same cycle?
This is the same axis that AMD exposes as `READ_MODE` and Intel as `lpm_showahead` (Section 6.2), found here by the
pipeline in a third organization's IP. The whole triage took under 10 s per depth and observation model.

E12 also exercised gap G18, the two-valued model. The FIFO's storage is never reset. Our formal model starts from
zero-initialized state, so it cannot see power-up contents; its `OutputZeroIfEmpty` witness instead writes one item
and then asserts reset, and while reset is asserted the conventional configuration shows the stale item on `rdata`. A four-state
simulation sees the same difference sooner: right after power-up `rdata` is X in one configuration and 0 in the other.
All 300 random runs diverged, at a median of the first cycle after reset. The two-valued witness is longer but real, and the merge proved under the
valid-masked observer survived the four-state check. This is why every proof is cross-checked by four-state random
simulation: a zero-initialized model can in principle merge two readings that differ only on uninitialized state.

For an industrial user the observation-model question has a security reading. "Is `rdata` meaningful while `rvalid`
is low?" is, in a security review, "can any agent sample `rdata` while `rvalid` is low?" (a debug path, a consumer
that samples early, a fault). If the answer is yes, `OutputZeroIfEmpty` decides whether stale data is exposed, and
CLEAR-RTL must not assume the valid-masked observer; it should ask. The observation model is part of the threat model.

### 5.10 E13: LLM-generated readings and hidden intents (Study B pilot)

E1 to E12 used readings we wrote. E13 removes that circularity. Ten one-sentence specifications with fixed module
headers (Section 5, preamble) were given to six models from two families: Claude Haiku, Sonnet and Opus, and Gemini
3.5 Flash-Lite, 3 Flash and 3.6 Flash, three samples each, 180 plain samples in all. CLEAR-RTL's own generators (Section 3.1) were run as separate
configurations: an *enumeration* prompt that asks one model to list the points where competent engineers could
differ and to write one module per reading (Claude Sonnet and Gemini 3 Flash, 2 to 12 readings each), and a
*parameterized family* prompt that asks for one module with a 0/1 parameter per open point, every combination of
which is a reading (Claude Sonnet, up to 6 parameters), each with and without the convention catalog of Section 3.1
in the prompt. Hidden intents are 40 reference readings (4 per ambiguous specification, 16 for the arbiter), written
by us along convention axes and never shown to a model. Every reading is validated (elaboration, exact interface,
compilation); readings are separated by simulation on a bank of 60 random 40-cycle traces and merged only by a PDR
proof confirmed by 300 four-state random runs; the simulated engineer answers by running the hidden intent on the
question's scenario. Baselines get the plain samples: one sample (the expected accuracy of a random sample), majority
vote over the 18 samples, and cross-family consensus in the style of NoTB (the largest class that both families
produce; defer if none).

**Results, pooled over the 40 intents of the seven ambiguous specifications** (95% intervals from a bootstrap over
specifications, since intents of one specification are not independent):

| method | correct design | correct outcome (design or justified abstention) | wrong design delivered | questions |
|---|---|---|---|---|
| single sample | 16% [10, 24] | 16% | 84% [76, 90] | 0 |
| majority vote | 18% [11, 25] | 18% | 82% [75, 89] | 0 |
| cross-family consensus | 18% [11, 25] | 18% | 82% [75, 89] | 0 |
| CLEAR-RTL, plain samples only | 30% [22, 43] | 45% [32, 62] | 55% [38, 68] | 0.8 |
| CLEAR-RTL, + enumerated readings | 68% [45, 96] | 82% [67, 100] | 18% [0, 33] | 1.4 |
| CLEAR-RTL, + enumerated readings with catalog | 70% [50, 96] | 80% [66, 100] | 20% [0, 34] | 1.6 |
| CLEAR-RTL, + parameterized family | 65% [44, 96] | 75% [62, 96] | 25% [4, 38] | 1.6 |
| CLEAR-RTL, + parameterized family with catalog | 62% [42, 93] | 78% [65, 93] | 22% [7, 35] | 2.0 |
| any CLEAR-RTL configuration, + one confirmation review (below) | unchanged | | 0% to 8% | +1 |

| specification | intents | sample classes | consensus | plain samples: covered / correct / wrong | + enumeration with catalog: covered / correct / wrong |
|---|---|---|---|---|---|
| FIFO | 4 | 4 | 25% | 2 / 2 / 0 | 3 / 3 / 0 |
| watchdog | 4 | 1 | 25% | 1 / 1 / 3 | 3 / 3 / 1 |
| arbiter | 16 | 4 | 6% | 3 / 3 / 9 | 6 / 6 / 7 |
| sequence detector | 4 | 2 | 25% | 2 / 2 / 2 | 4 / 4 / 0 |
| serial-to-parallel | 4 | 1 | 25% | 1 / 1 / 3 | 4 / 4 / 0 |
| edge detector | 4 | 3 | 25% | 2 / 2 / 2 | 4 / 4 / 0 |
| counter | 4 | 1 | 25% | 1 / 1 / 3 | 4 / 4 / 0 |

Six findings.

1. **The models agree, and the agreement is a convention.** On four of the seven ambiguous specifications all valid
   samples from both families, 16 to 18 designs, fall into one or two behavioral classes; on the watchdog, the
   serial-to-parallel converter and the counter they are a single class. Cross-family consensus is therefore never
   deferred and always confident, and it is right for exactly the one intent its convention matches: 18% pooled, the
   autonomy ceiling of Proposition 1. This is Corollary 1 measured on live models.
2. **Asking about sampled designs is not enough.** Plain samples cover only 12 of the 40 intents. CLEAR-RTL on them
   is right whenever the intent is covered and asks under one question on average, but on the uncovered intents it
   commits to a wrong design in 22 cases: the samples never disagree on the point the intent differs on, so nothing
   prompts a question.
3. **CLEAR-RTL's own reading generators close most of the gap.** Asking a model to enumerate the open points raises
   coverage to 27 or 28 of 40 intents and correct designs to 68% to 70%, with 1.4 to 1.6 questions on average, against
   18% for the best baseline. Enumeration found every intent of four specifications, including the two axes the
   catalog does not name (sequence overlap and serial bit order). The parameterized family did about as well pooled
   (62% to 65%) but not better: its readings are combinations of a few parameters, and on the watchdog and edge
   detector the model chose parameters that do not span the intents. The catalog made little pooled difference
   (68% versus 70%). The arbiter remains hard: 16 intents, of which enumeration covers 6.
4. **One yes/no review removes silent acceptance.** After identification, showing the engineer the chosen design's
   behavior on one random 40-cycle scenario and asking "is this right?" exposes every wrong commit in the sample and
   enumeration configurations (22 of 22, 7 of 7, 8 of 8) and 7 of 9 or 10 in the parameterized ones, turning them into
   abstentions; it cannot raise a false alarm, because a correct design agrees with the intent on every scenario. In
   E11 confirmation drawn from the minimized-witness pool was weak; a long random scenario is not, because it exercises
   many behaviors at once.
5. **Short questions and safe questions pull in opposite directions.** Witnesses taken from the random bank are a few
   cycles longer than minimized ones, and with them uncovered intents more often match no option and lead to abstention;
   on the FIFO the same classes gave 2 correct abstentions with bank witnesses and 2 wrong commits with minimized ones.
   Capping questions at 4 options, which a human can read, costs 0.5 to 1.0 extra questions and lowers justified
   abstention (correct outcome 70% instead of 80% with the catalog-seeded enumeration). Questions remain few: at most
   4 on average for any specification and configuration, against 4 to 16 intents and up to 44 candidate classes.
6. **Wrong answers hurt less with better hypothesis spaces.** With 10% of answers wrong (Section 2.5's Bayesian policy),
   correct outcomes fell from 82% to 81% with catalog-seeded enumeration and from 78% to 76% with the parameterized
   family, where elimination fell to 71% and 70%; at 20% wrong answers the Bayesian policy still reached 81% and 77%.

The controls behave as Section 7 predicted. On the three fully specified specifications all 18 samples are one class
and match the reference, so no question is asked; enumeration and the parameterized family, however, invent
distinctions where there are none (up to 3 classes on the load register), and CLEAR-RTL then asks up to 2 questions
whose answer is always the reference; on the up-counter two parameterized readings could not be separated or merged
within the solver budget, so no design was chosen. These are the "questions about nothing" that Study B must count.
Of the 180 plain samples, 175 were valid; three failed elaboration in Yosys and two failed to compile.

The pilot's limits: hidden intents written by us (on axes we chose, though overlap and bit order are outside the
catalog), seven ambiguous specifications, a simulated engineer, and Gemini models limited to the free tier (Pro models
unavailable; Gemini's parameterized families incomplete, so that configuration uses Claude's only).

### 5.11 E14 and E16: two refinements of the formal model

**E14: proofs that hold for any power-up contents.** Starting every register at zero is sound for witnesses, since
all-zero is one possible power-up state, but not for proofs: two readings that differ only when storage that is
never reset starts non-zero would be merged. E14 re-checks merges in a model where every register starts
unconstrained and the forced reset in the first cycle then sets every register that has a reset, so only genuinely
non-reset state (a FIFO's memory, OpenTitan's storage) stays arbitrary. A control shows the model is needed: a
register written on demand and observed before its first write is proved equal to a constant zero by the
zero-initialized model and refuted by the power-up model. All 436 merges we re-checked survived:

| merges re-checked | zero-initialized model | arbitrary power-up |
|---|---|---|
| control (non-reset storage observed before the first write) | equivalent | **refuted** |
| E1, our FIFO, valid-masked observer | 6 equivalent | 6 proved |
| E12, OpenTitan FIFO, depths 4 and 8, both valid-masked observers | 8 equivalent | 8 proved |
| E13, LLM-written readings: up to 40 sample merges per specification and every intent-to-class proof, ten specifications | 422 equivalent | 422 proved |

**E16: ambiguities that are only a fixed delay.** Gap G10 is that cycle-exact observation over-asks about latency.
Part of it can be closed with the existing product machine: an observer that cares what happens but not about a
fixed latency sees two readings as one behavior if one reading's outputs equal the other's delayed by d cycles,
and putting d register stages on one reading's outputs turns that into an ordinary equivalence check. For every
combination of the arbiter's other three axes, the combinational-grant reading delayed by one cycle is **proved
equivalent** to the registered-grant reading under the contract "no reset after start" (8 of 8 pairs), and is
distinguished by a two-cycle witness without it, because the combinational reading can grant during a reset. For
such an observer the arbiter's 16 classes are 8, and the REGISTERED question need not be asked. The watchdog's
OFF_BY_ONE axis, which looks like a one-cycle shift, fails the same check under the same contract (10-cycle witness):
a kick clears both readings in the same cycle, so it is a boundary difference, not a latency. Latency that varies with
the data, as in a valid/ready handshake, still needs transaction-level comparison (Section 10).

### 5.12 E15: what benchmark failures are made of (Study A pilot)

Study A asks how many benchmark failures are defensible readings rather than errors. E15 is a pilot of it on
VerilogEval v2 spec-to-RTL [22], the benchmark most often used to rank LLM RTL generators: the 71 problems whose
reference design is sequential, each prompt used verbatim with VerilogEval's own system message, two samples from
Claude Haiku and one from Claude Sonnet (213 samples), scored exactly as the benchmark scores them (its testbench, its
compiler flags and its timeout, with Icarus Verilog 12, which the harness requires). 185 samples pass: 86.6% for
Haiku and 87.3% for Sonnet.

Each of the 28 failures was then examined three ways. A formal check compared it with the reference from reset
(PDR, then BMC, both designs reset in the first cycle). For problems that specify behavior by a printed waveform, a
replay checked whether the sample reproduces every row of that waveform. And each failure was labeled with a rubric
fixed before labeling: an **error** contradicts an explicit sentence of the prompt or fails to reproduce its
waveform; a **benchmark defect** follows the prompt where the reference contradicts it, or is formally equivalent to
the reference and fails only through a testbench artifact; a failure is **defensible** if the prompt is silent on
the point where sample and reference differ and the difference lies on a convention axis. Every label cites its
evidence (a formal verdict, a waveform replay or a quoted sentence) and is released with the samples.

| what the failure is | samples | problems | evidence |
|---|---|---|---|
| power-up value the prompt never gives | 9 | 3 | formally equivalent from reset; the reference sets the value with an `initial` statement, and one prompt says "there is no reset" |
| testbench race | 1 | 1 | formally equivalent; the testbench changes `resetn` in the same time step as the clock edge |
| reference contradicts the prompt | 3 | 1 | the prompt opens a valve when "the previous level was lower than the current level"; the reference opens it after the level falls; all three samples follow the text |
| output latency left open | 5 | 3 | done or shift-enable one cycle earlier or later than the reference; the prompt gives no timing, and one says "assert done each time it finds a stop bit", which the earlier timing matches |
| counting boundary left open | 2 | 1 | "falls for more than 20 clock cycles" with a different first counted cycle |
| waveform timing convention | 2 | 1 | the samples reproduce every row of the prompt's waveform if inputs change just before a clock edge; the reference does so if they change just after |
| reset behavior left open | 1 | 1 | whether a falling edge that straddles the release of reset is captured |
| **error** | **5** | **4** | contradicts an explicit sentence (2), or reproduces the printed waveform under neither convention (3) |

Only 5 of the 28 failures (18%) are errors in this sense; 10 are formally the same circuit as the reference, 3 follow
the text where the reference does not, and 10 resolve a point the prompt leaves open, on exactly the axes of the
convention catalog (initial and reset values, latency, boundaries). Counting only errors as failures, the pass rates
would be 97.2% for Haiku and 98.6% for Sonnet: on this subset the benchmark overstates both models' error rates
several-fold (from 2.8% to 13.4% for Haiku, from 1.4% to 12.7% for Sonnet). Underdetermination is also concentrated:
9 of the 15 failing problems have no failure other than defensible ones. And on the three power-up problems all
three samples of both models failed in exactly the same way (one mismatch, in the first cycle), as did one sample of
each model on both serial receivers (72 mismatches each). That is Corollary 1 in a benchmark: two models of one
family agree with each other on a convention that the reference author did not choose, and a consensus-based checker
would have accepted their agreement with confidence.

Each of these failures is also a CLEAR-RTL question waiting to be asked: "before the first clock edge, should `q` be
0 or unknown?", "should `done` rise in the stop-bit cycle or the cycle after?". The pilot has the limits that Study A
is designed to remove: one annotator, one model family, 71 problems, and failures of capable models only. It already
shows that, on this benchmark, a failing sample is more often a defensible reading or a benchmark defect than an error.

### 5.13 Nine hazards in the verifier, and how two engines exposed them

Building the pilot surfaced nine ways in which a formal flow can produce a confident wrong answer. None was found by
inspection; each surfaced as a disagreement between two engines that were supposed to agree.

1. **Miter option.** Our first miter used Yosys's `-ignore_gold_x`. Once undefined values are made constant, as the
   AIG export and two-valued SAT do, its mask reduces to "ignore every output bit where the reference is 0".
   Divergences in which the reference reads 0 disappear, BMC reports later and wrong witnesses, and an unbounded
   engine can report a false equivalence. Found because replay disagreed with BMC about the cycle of divergence.
2. **Initial state.** The formal flow started from the all-zero state, which is the reset state of our FIFO and
   watchdog but not of the arbiter reading INIT_LAST (pointer resets to 1) or of OpenTitan's FIFO (an internal flag
   resets to 1). BMC then explored a state the hardware never reaches and returned a witness that did not diverge
   from reset. Wrappers now force a reset in the first formal cycle, hide outputs during it and drop it from
   witnesses. Found by replay.
3. **Netlist encoding.** Yosys moves a FIFO's output register into the memory's read port. Behavior is unchanged,
   but a relational invariant written over the RTL no longer names a register the outputs depend on, and it is not
   inductive on that netlist at any depth (Section 5.3). Exported with `memory -nordff` whenever an invariant is
   used. Found because Houdini's SAT engine and ABC's induction disagreed.
4. **Tool option.** We read ABC's `ind -F 1` as one-step induction; it counts frames and checks zero transitions,
   so it can never succeed. Every confirmation came back undecided, which we first misattributed to the netlist
   encoding. The failure was conservative (no false proof), but it would have made us report that a second engine
   could not confirm valid proofs. Found because PDR proved what the "confirming" engine could not.
5. **Replay harness.** To save simulator start-ups, our replay ran many traces in one simulation with a reset
   between them, and printed outputs in hexadecimal, mapping any digit containing X to 0. OpenTitan's FIFO broke both
   shortcuts: its storage survives reset, so data written in one trace leaked into the next, and the minimizer
   accepted one-cycle "witnesses" that did not diverge on their own; and an X in `rdata` zeroed the neighbouring
   `wready` bit in the same hex digit, inventing a difference in a signal the parameter does not touch. Found because
   a rendered question showed two identical options. Replay now runs each trace in its own simulator process and maps
   X to 0 bit by bit. Our own cores reset every observable register, and rerunning the smoke tests reproduced every
   earlier witness, so the earlier results stand.
6. **Name collision in a generated testbench.** The random-simulation harness declared loop variables `c`, `t` and
   `seed`; a specification with an input called `c` (E13's majority function) collided with them. Found because a
   cross-check failed to compile; testbench internals are now prefixed.
7. **Constant miters.** Two readings that synthesize to the same logic give a miter with no latches and no gates,
   and ABC's PDR reports such a property as undecided rather than proved, so identical readings would never merge.
   It did not affect any result (every E13 family keeps a register through the forced-reset wrapper), but it would
   have inflated class counts on combinational specifications. Found while building E14's control; a constant miter
   that is never asserted now counts as proved.
8. **Zero-initialized proofs.** Starting every register at zero is sound for witnesses (all-zero is one possible
   power-up state) but not for proofs: a pair that differs only when storage that is never reset starts non-zero
   is merged. E14 (Section 5.11) adds a model with unconstrained power-up values and shows on a control that it
   rejects such a merge; every merge we re-checked survives it. A related trap: Yosys replaces a register that only
   holds its own value and has no initial value by an undefined constant, which `setundef` then turns into 0, so
   such state silently disappears from the formal model.
9. **Inputs during the forced reset.** The forced first-cycle reset left the other inputs free in the formal model,
   while replay's reset row drives them to 0. An LLM-written reading in E13 keeps the input bit seen during reset as
   history, and BMC found a witness that relied on that bit being 1; replay could not reproduce it, and the triage
   stopped on the disagreement. Wrappers now tie every other input to 0 during the forced cycle, a disagreement is
   recorded as an unresolved pair instead of stopping the run, and every experiment that uses a forced reset (E8, E9,
   E11, E12, E13) was rerun.

Benchmarks have their own version of the last hazard. With Icarus Verilog 13, every VerilogEval testbench fails to
elaborate, because a `$dumpvars` call names a wire before its declaration; the harness requires version 12 (E15).

A verification result is only as trustworthy as the configuration that produced it. Five of these hazards (1, 2, 5,
8 and 9) would have produced wrong questions or wrong merges silently, and every one surfaced as a disagreement between
two engines, a failed control, or a question whose options looked wrong. We think this is the most transferable
lesson of the pilot for any agentic flow that consumes formal results: the agent should treat a single engine's
verdict as a claim, not a fact.

### 5.14 What the pilot shows, and what it does not

The pilot shows that underdetermination is common where it matters (most VerilogEval failures of two commercial
models resolve points the prompt leaves open, E15); that LLM generators converge on a convention, so consensus is
right only when the convention happens to be the intent (E13); that CLEAR-RTL with LLM-enumerated readings delivers
the intended design about four times as often as consensus, with under two questions, and that a single yes/no review
removes its silent acceptances; that the formal machinery scales (proofs and witnesses at depth 1024), is sound for
arbitrary power-up contents, and runs unchanged on production IP; and that contracts, observation models and fixed
latency remove questions as the theory predicts. It does not show that engineers answer waveform questions accurately
and quickly (Study C), that LLM-enumerated readings cover intents written by others than the authors (Study B at
scale), that the method scales to blocks larger than a FIFO or arbiter (Study D), or that it pays off in a real
project (Study E).

## 6. Industrial application

### 6.1 Where ambiguity costs

Specification ambiguity enters a chip project at three hand-offs: from the architecture specification to the RTL
designer, from an IP provider to the integrator who configures it, and, increasingly, from a human to an agent. At
each hand-off one party resolves a question the other party never saw. The cost is asymmetric: a question costs
minutes; a wrong guess that survives to integration or silicon costs a debug cycle, a late specification change or a
respin, and first-silicon success is already rare (14% in 2024 [38]). Industrial verification practice addresses the
symptom (more tests, more coverage) but rarely the cause, because a testbench written from the same specification
inherits the same ambiguity.

### 6.2 Evidence that the readings are real

A natural objection is that our hypothesis spaces are invented. Production IP says otherwise: library designers met
the same ambiguities and, unable to choose for every user, turned them into parameters.

| ambiguity axis in this paper | OpenTitan `prim_fifo_sync` [41] | Intel `scfifo` [42] | AMD `XPM_FIFO_SYNC` [43] |
|---|---|---|---|
| EMPTY_BYPASS: a write passes straight to the read port when empty | `Pass` ("allow requests to pass through empty FIFO") | | |
| IDLE_ZERO: what the data output shows when nothing valid is read | `OutputZeroIfEmpty` ("always output 0 when FIFO is empty") | | |
| contract: what a write when full or a read when empty does | | `overflow_checking`, `underflow_checking` (protection circuitry disables the request) | |
| latency of read data (registered versus show-ahead) | | `lpm_showahead` | `READ_MODE` ("std" or "fwft"), `FIFO_READ_LATENCY` |
| capacity relative to the nominal depth | | | effective depth `FIFO_WRITE_DEPTH` in standard mode, `FIFO_WRITE_DEPTH + 2` in FWFT mode |

The mapping is by kind, not exact semantics: OpenTitan's `OutputZeroIfEmpty`, for example, concerns the empty FIFO
rather than every idle cycle. The point is that every column contains axes from our catalog, chosen independently by
three organizations, and that each library's user must still decide them. The same pattern appears in arbiters (lock
or re-arbitrate, round-robin variants) and in interface IP (registered or combinational ready). E12 (Section 5.9)
goes beyond documentation: run on OpenTitan's FIFO with its two parameters as the reading space, the pipeline
reproduced the structure we found on our own FIFO, including the proof that `OutputZeroIfEmpty` does not matter to a
consumer that reads data only when it is valid. E15 (Section 5.12) found the same axes from the other direction: in
the most widely used RTL generation benchmark, most failures of two commercial models are resolutions of exactly these
points (power-up values, output latency, counting boundaries, reset behavior) that the prompt leaves open. The axes
are real both where vendors expose them and where benchmark authors forgot to specify them.

### 6.3 Deployment scenarios

**S1. IP configuration assistant (lowest risk).** The hypothesis space is the parameter space of verified IP, so
there is no generation risk at all. Given the integrator's informal requirement and the upstream contract, triage
proves which parameters are irrelevant (with overflow protection upstream, the write-when-full behavior is moot, by
Proposition 4) and asks waveform questions about the rest. The output is a parameter set, the witness tests that
justify each value, and contract assertions for the neighbors. This scenario needs no LLM in the loop beyond reading
the requirement, and it can be offered by IP vendors, by FPGA tool vendors, and by internal IP teams. E12 is a small
instance of S1: for an integrator of OpenTitan's FIFO, the assistant asks one observation question ("can anything
sample `rdata` while `rvalid` is low?") and, if the answer is no, one two-cycle latency question, and returns both
parameter values with the witness tests that justify them. For encrypted vendor IP the formal steps need an engine
that is permitted to read the protected model, but the questions and answers involve only interface-level waveforms,
so nothing about the IP's internals reaches the integrator.

**S2. Specification review at the architecture to RTL hand-off.** Before coding, CLEAR-RTL runs on the specification
and the team's convention catalog and produces an ambiguity report: each item is a witnessed scenario with options,
routed to the specification owner. Answers flow into the requirement management system; unanswered items become
explicit risks in the verification plan. This fits existing design-review meetings and needs no change to the RTL
flow.

**S3. Clarification inside agentic design flows.** Agentic flows that write and verify RTL (Section 1.3) need a
principled answer to "when should the agent ask?". CLEAR-RTL provides one: ask only about witnessed, unmerged
differences whose expected loss exceeds the cost of a question, batch the questions for the owner, and proceed
meanwhile with the axis kept as a parameter so that the answer arrives as a parameter change. The ledger gives the
human reviewer of an autonomous run a short list of decisions the agent did not make alone.

**S4. Verification planning.** Every answered question becomes a directed test and a cover point; every "cannot
happen" answer becomes an assertion on the upstream block; every unanswered question becomes a tracked risk. This
turns ambiguity resolution into verification artifacts that survive staff changes and specification revisions; when
the specification changes, re-running triage shows which earlier answers are affected.

**S5. Safety-critical and regulated development.** Automotive and avionics processes require requirements that are
unambiguous and verifiable, with traceability from each requirement to its realization and verification (ISO 26262
Part 8, Clause 6 [40]; DO-254 has analogous expectations [verify]). The ledger is an auditable record that a
requirement was checked for ambiguity, how each ambiguity was resolved, by whom, and which test enforces it. Using it
as evidence raises tool-qualification questions (Section 6.6).

A sixth audience is **benchmark maintainers and model developers**, for whom intent-randomized scoring and the audit
of Study A separate capability from convention matching.

### 6.4 Mapping onto commercial tools

The pipeline is engine-agnostic: it needs a sequential equivalence checker that handles different state encodings,
a bounded model checker that respects assumptions, a simulator, and a waveform viewer.

| CLEAR-RTL step | open-source pilot | commercial counterpart |
|---|---|---|
| merge proofs | ABC PDR on a product AIG, Houdini invariants | sequential equivalence checking apps (for example Jasper SEC App [44], which targets RTL pairs whose registers do not map one to one), with helper invariants as user lemmas |
| witnesses under a contract | product machine with a legality monitor, ABC `bmc3` | formal property verification with SVA `assume` properties as the contract and cover properties for divergence |
| verification view for invariants | `DBG` ports | SVA `bind` and hierarchical references |
| replay and audit | Icarus Verilog | the team's simulator |
| question display | folded markdown table | VCD or FSDB with two annotated option traces in the team's waveform viewer |
| ledger | JSON | requirement management and verification planning tools |

The models used for reading generation can run on premises, and the questions contain only interface-level scenarios,
which matters for IP confidentiality.

### 6.5 Who would use it

- **EDA vendors** building agentic flows, as the clarification capability that decides when an autonomous agent stops
  to ask, and as a front end to their sequential equivalence and formal products.
- **SoC and system companies** (design leads, architects, verification leads), in specification review and in
  agent-assisted RTL development, where the ledger is the hand-off between the agent and the reviewer.
- **IP vendors and open IP consortia**, as a configuration assistant that turns parameter documentation into
  questions with waveforms.
- **FPGA and HLS users**, who configure vendor IP daily and are often not RTL specialists.
- **Automotive, aerospace and industrial suppliers**, for requirement disambiguation evidence and traceability.
- **Verification service providers**, who receive specifications written by others and must surface their gaps
  early.

Public announcements indicate where the first users are likely to be: Cadence reports early deployments of its
agentic flow at several semiconductor companies [45, verify], and Synopsys has announced agentic workflows developed
with AMD and Microsoft [46, verify]. We do not claim any of these organizations uses or endorses CLEAR-RTL.

### 6.6 Adoption path, economics and risks

**Adoption path.** S1 and S2 need no trust in generated RTL and can be deployed first; S4 follows from S2; S3 comes
last, once teams trust the questions. Each stage produces artifacts (tests, assertions, parameter choices) that are
useful even if the next stage is never adopted.

**Economics.** The decision rule (Section 2.5) is the business case in miniature: ask when (1 - max π) L > q. The
inputs are measurable in a field pilot: q from answer times (Study C), π from how often engineers disagree (Study A),
and L from the project's own escape data. We deliberately do not quote a return on investment; a field pilot
(Study E) should report questions per block, answer latency, the share of questions answered "cannot happen" or
"either is fine", ambiguities that would have reached integration, and engineer-reported usefulness.

**Risks and how the design addresses them.**

| risk | mitigation |
|---|---|
| question fatigue | ask only witnessed, unmerged, high-loss differences; contract and observation questions first; batching |
| answer latency stalls the agent | keep axes as parameters with defaults; deferred answers change parameters, not RTL |
| wrong answers | Bayesian policy with an explicit unresolved outcome (E9); answers become tests that fail visibly if contradicted |
| false sense of completeness | the ledger shows the hypothesis space and the unknown and bounded pairs; "none of these" and Study A measure coverage |
| confidentiality | on-premises models and tools; questions are interface-level scenarios |
| tool cost and licenses | open tools suffice for block-level triage; commercial engines for large blocks |
| tool qualification in safety flows | cross-engine agreement and replay give independent detection of tool errors, which supports a tool-confidence argument; formal qualification is future work |
| ownership | each question is routed to the owner of the requirement; "I don't know" is a valid answer that re-routes it |

## 7. Evaluation plan for the full study

**Study A: benchmark ambiguity audit (headline).** Recent audits found inaccurate descriptions and inconsistent
references in VerilogEval v2 [35], broken golden references in RTLLM v2.0 [34], and specification-testbench
contradictions as well as at least one case of genuine ambiguity (serial2parallel) in RTLLM [2, verify]. These audits
look for errors. Study A looks for *underdetermination*: items where the specification is correct but admits more than
one defensible circuit. For VerilogEval v2 spec-to-RTL [22] and RTLLM v2 [23], take the failing generations of several
frontier models; for each failure, BMC against the reference yields a minimized witness, which two annotators label as
"the specification supports this behavior" or "the specification rules it out", with adjudication and Cohen's kappa.
Outputs: the share of failures that are defensible readings, the share of items with two or more defensible classes,
the empirical convention prior π on those items, and per-model accuracy recomputed under intent randomization. E15
(Section 5.12) piloted the protocol on 71 VerilogEval items and added two steps that remove much of the judgment
before annotators see anything: a formal equivalence check against the reference from reset (10 of 28 failures were
the same circuit), and, for waveform-specified items, a replay of the prompt's own waveform under both timing
conventions. The pilot's defensible share was 68% (19 of 28), far above the 20% we had assumed; at that rate a ±5-point
95% interval needs about 335 labeled failures, still feasible because annotators judge one short scenario per
failure, not a whole design.

**Study B: intent-randomized comparison.** E13 (Section 5.10) piloted the design on ten specifications with 40
hidden intents and fixed the method's reading generator (enumeration, with a confirmation review); the full study
scales it. Starting from VClare's defect-injected sets [11] and ambiguous variants of
CVDP [6] and RTL-BenchLS [7] tasks, assign each item a hidden intent sampled across its classes. Compare direct
generation, VRank-style clustering with LLM-written testbenches [12], cross-family formal consensus (NoTB-style [29]),
SpecLens [10], VClare [11], VeriRefine [2], a ClarifyGPT-style natural-language clarifier [14], an always-ask agent,
and CLEAR-RTL, with the same model, sample budget and tools, and a simulated engineer that answers from the hidden
intent with ε ∈ {0, 0.05, 0.1, 0.2}. Readings are generated by LLMs, not by hand, which measures coverage and
abstention honestly. Two design choices follow the strongest recent clarification benchmarks in software.
Following Ambig-SWE [50], which scores detection of underspecification, question asking and use of the answers
separately and pairs every underspecified task with its fully specified original, Study B includes the unambiguous
originals as a control set and reports how often each method asks when nothing is ambiguous. CLEAR-RTL is not
guaranteed to stay silent there: an LLM-generated reading that is simply wrong differs from the correct one by a
genuine witness, and the engineer is then asked about a bug. Such questions are cheap to answer but are not
clarification, so the control set reports them separately, and a pre-filter that checks readings against assertions
mined from the specification is an ablation. Following HumanEvalComm [49],
Study B also reports communication rate (share of ambiguous items on which the method asks at all) and good-question
rate, so results are comparable with the software literature. Both benchmarks answer questions with an LLM that holds
the full specification, which can leak information beyond the question asked. Our simulated engineer instead answers
by running the hidden intent on the question's scenario, so an answer carries exactly the information the question
asks for; an LLM-based answerer is kept as a secondary condition for comparability.

**Study C: human study.** Twelve to sixteen hardware engineers answer waveform questions (folded and unfolded),
natural-language questions and contract questions for the same ambiguities. Measure answer accuracy, time,
confidence, perceived effort, and the rate of "cannot happen" and "either is fine" answers, which addresses the
concern that counting questions misstates human cost and provides ε and q for the decision rule.

**Study D: scale.** Report triage time, the proved/witnessed/bounded/unknown mix, Houdini success rate and lifting
success rate as design size grows, on CVDP and RTL-BenchLS designs and on parameterized open IP (for example
OpenTitan primitives), with per-output miters and factored triage.

**Study E: industrial field pilot.** Deploy S1 (configuration assistant) or S2 (specification review) with a design
team for one project phase, and report the measures listed in Section 6.6.

**Metrics.** Intent accuracy under randomized intent; questions per item and per resolved ambiguity; abstention
precision and recall on unrealizable items; false-acceptance rate; unsupported-assumption rate (implementation
decisions without a ledger entry); the mis-merge rate of simulation clustering; evidence mix; tokens, solver time and
human time; for comparability with software benchmarks, communication rate, good-question rate and the rate of
questions asked on unambiguous control items.

**Statistics and ablations.** Paired bootstrap confidence intervals over items, multiple seeds and model families,
splits by design family, and stratification by ambiguity type and corner depth. Ablations remove PDR merging, Houdini
invariants, contracts, lifting, minimization, folding, greedy selection, the Bayesian policy, abstention and the
ledger, each under a matched compute budget.

## 8. Related work

| work | domain | how divergence is found | proves readings equal | asks a human | question form | identification guarantee |
|---|---|---|---|---|---|---|
| VRank [12], VFocus [13] | RTL | LLM testbench simulation | no | no | none | no |
| SpecLens [10] | RTL | behavioral divergence of candidates | no | no | none | no |
| VClare [11] | RTL | spec mining and simulation clustering | no | no | none (automatic repair) | no |
| NoTB [29] | RTL | cross-family sequential equivalence checking | yes | no (accept or defer) | none | no |
| VeriRefine [2] | RTL | layered audit of a structured intent | no | optional review | none | no |
| CNL / BDD workflow [31] | RTL | controlled natural language, FPV | no | specification authoring | Gherkin scenarios | no |
| FormalRTL [32] | RTL | equivalence counterexamples against a C reference | yes, to a reference | no | none (automatic patching) | no |
| ClarifyGPT [14] | software | sampled programs on generated inputs | no | yes | natural language | no |
| TiCoder [15] | software | tests | no | yes | approve or reject tests | no |
| SpecFix [30] | software | semantic entropy of sampled programs | no | no | none (automatic repair) | no |
| HumanEvalComm [49], Ambig-SWE [50] | software (benchmarks) | the agent decides | no | yes (LLM-simulated user) | natural language | no |
| van Eijk, ABC `scorr`/`dprove` [51, 52] | circuits | none (one known pair) | yes, by signal correspondence | no | none | not applicable |
| nl2spec [24] | temporal logic | sub-formula alignment | no | yes | edit sub-formulas | no |
| OGIS, L*, question selection [25, 26, 27] | programs, automata | SMT or equivalence queries | yes | oracle | input-output queries | yes |
| **CLEAR-RTL** | RTL | PDR + BMC under a contract, lifting, replay | **yes** | **yes** | **waveform multiple choice, contract and observation questions** | **yes (GBS, Bayesian)** |

**LLM-based RTL generation and verification.** Multi-agent generators (MAGE [1], Spec2RTL-Agent [8], AIvril [9],
Veri-Sure [47]) close the loop with simulation and formal feedback, and counterexample-guided agent loops are common in
assertion generation (surveyed in [5]). These loops use counterexamples to repair code, not to ask about intent. Zhang
et al. identify ambiguous specifications as one of four main causes of LLM RTL errors and clarify inputs with design
description rules [36]; CLEAR-RTL instead treats residual ambiguity as information that must come from a person.

**Ambiguity and clarification in code generation.** ClarifyGPT [14] and TiCoder [15] are the closest software
analogues; SpecFix [30] shows that clustering sampled programs by behavior measures ambiguity, and reports that LLM
clarifying questions are often redundant, which is exactly what grounding questions in witnesses prevents. Symbolic
execution has been used to cluster equivalent programs as an uncertainty signal [48]; CLEAR-RTL uses unbounded proofs
because hardware behaviors are temporal and the merge must be justified for all traces. Two recent benchmarks set the
evaluation conventions for interactive clarification. HumanEvalComm [49] rewrites HumanEval problems to be ambiguous,
inconsistent or incomplete and finds that code LLMs mostly generate code instead of asking; it scores communication
rate and good-question rate with an LLM answering the questions. Ambig-SWE [50] makes SWE-bench issues
underspecified, lets agents query a simulated user who holds the full issue, and separates detecting
underspecification, asking, and using the answer; interaction improved results substantially, while detection was
weak for most models. Both confirm that the bottleneck is knowing when and what to ask. CLEAR-RTL answers "when" with a
proof or a witness and "what" with a checked scenario, and Study B adopts both benchmarks' metrics and controls.

**Formal foundations.** PDR [19, 20], BMC [21], Houdini [37] and sequential equivalence checking [44] are standard;
our use of Houdini is to discover relational invariants between two readings, learned on a small instance and proved
at the target size. Inductive invariants that relate two circuits are the classic engine of sequential equivalence
checking: van Eijk's method computes a greatest fixed point of signal correspondences [51], and ABC's `scorr` and
`dprove` implement scalable versions of it [52]. Correspondences are equalities between signals; the FIFO encodings
also need an arithmetic relation (`count = wp - rp`) that relates a counter to a difference of two pointers, which
is why CLEAR-RTL's templates include such relations, and why Section 5.3 measures ABC's engines as a baseline. Learning
the strengthening on a small instance and checking it by induction at the target size is closest in spirit to
invariant generalization in parameterized verification. Witness lifting relates to cutoff and small-model results in
parameterized verification but is validated by replay rather than by a cutoff theorem. Oracle-guided inductive synthesis [25], automata learning [26] and
question selection for interactive program synthesis [27] are the closest formal relatives of the query loop;
CLEAR-RTL brings them to LLM-proposed hypothesis spaces over RTL, where the oracle is an engineer, questions must be
readable, the environment and observer are themselves uncertain, and the hypothesis space may not contain the intent.

**Benchmarks and their audits.** VerilogEval [22], RTLLM [23], CVDP [6] and RTL-BenchLS [7] assume one correct
reference per item. Audits have found errors in descriptions, references and testbenches [34, 35]; NotSoTiny evaluates
with miter-based equivalence against golden references [33]. Study A complements these audits by measuring
underdetermination rather than error. Its pilot (E15) also found the kinds of defect earlier audits report, a
reference that contradicts its prompt and a testbench race that fails a design formally equivalent to the reference,
but most failures it examined were neither errors nor defects: they were resolutions of points the prompt leaves
open. NotSoTiny already scores samples by equivalence against the reference [33]; the pilot uses the same kind of
check for a different purpose, to separate failures that are the same circuit as the reference (and therefore
testbench or initial-value artifacts) from real behavioral differences before any human judgment.

## 9. Discussion: what changes if this works

The pilot is small, but the mechanism suggests six shifts in how agentic hardware design is built and judged. We
state each with the evidence that supports it and the measurement that would settle it.

**Clarification becomes auditable.** In CLEAR-RTL every question carries a certificate that its options differ (a
replayed witness), and every question not asked carries a certificate that it does not matter (a proof, a contract or
an observer that makes the readings one class). An agentic flow built this way can make a checkable promise: no
behavioral decision that the specification left open was made silently. Each was asked, proved irrelevant, or recorded
as an assumption with its default and prior. A reviewer can replay the ledger after the fact. The metric is the
unsupported-assumption rate (Section 7), and the promise is only as strong as the reading space, which is why
abstention, confirmation (E11) and Study A matter.

**Benchmarks should publish classes, not single references.** Proposition 1 implies that on an underdetermined item
a model's accuracy measures how well it matches the benchmark author's convention. The remedy is cheap once Study A
has labeled the items: publish each item's defensible classes and their prior, score against an intent drawn from
them, and score a model that asks on both its accuracy and its questions. Leaderboards would then separate capability
from convention matching, and a model that asks one good question on an ambiguous item would no longer lose to one
that guessed the author's convention.

**Agents should emit parameters, not guesses.** Production IP answers unresolvable ambiguity with parameters
(Section 6.2), and E12 shows the integrator's side of that bargain: two parameters, one three-cycle question. An agent
that keeps each unresolved axis as a parameter with a default, a witness test and a ledger entry delivers a design
that is correct for every answer, and a late answer becomes a one-line change instead of a re-generation. This turns
"generate the design" into "generate the design family and the questions that select its member".

**Much ambiguity belongs to the neighbors.** Under the usual FIFO contract and a consumer that reads data only when it
is valid, no design question about our FIFO remains (E4), and on OpenTitan's FIFO one of the two parameters becomes
irrelevant (E12). Many apparent ambiguities in a block are really questions about the blocks around it, and their
answers are interface contracts that system integration needs anyway, ready for assume-guarantee reasoning. E12 also
shows the limit of this move: in a security review the observer is part of the threat model, so a merge that relies on
a well-behaved consumer must be asked for, not assumed.

**Formal verdicts inside agent loops need a second engine.** Agents increasingly call formal tools and act on their
verdicts [5, 9, 47]. Section 5.13 lists nine configuration errors we made or met in a few thousand lines of pilot
code, three of which would have produced wrong results silently. An agent that trusts one engine inherits such errors
without noticing; requiring two engines that share neither encoding nor solver costs seconds on the designs here and
caught every one of them.

**The pattern is not specific to hardware.** CLEAR-RTL needs three things: a checker that can prove two candidate
behaviors equal, a generator of short scenarios where they differ, and a rendering of a scenario that domain experts
read fluently. Communication protocols (message sequence charts), PLC and control software (timing diagrams),
smart contracts (transaction traces) and database migrations (before-and-after tables) all have them. Corollary 1
applies to any field that accepts generated artifacts by agreement among samples.

## 10. Limitations and open problems

The full gap register is Appendix A; the most important limitations are these.

- **Coverage of the reading space.** All guarantees are relative to H. An LLM may miss a reading; "none of these"
  catches some misses, but an out-of-hypothesis intent that agrees with the chosen class on every question asked is
  accepted silently (Section 5.6). Study A and Study B measure this.
- **Hand-written readings and small designs.** The pilot demonstrates the mechanism on three designs with
  hand-written readings and on one production FIFO whose parameters are the readings (E12). Production IP shows that
  the axes are real and that the pipeline runs on industrial RTL, not that an LLM will find the axes or that the
  method scales beyond block-level primitives.
- **Cycle-accurate observation.** Our observation models are cycle-exact projections. Many intents are
  latency-insensitive (the order of grants matters, not the cycle), and a cycle-exact model over-asks about latency;
  E12's `Pass` question is an example that some integrators would answer "either is fine". E16 handles the
  fixed-latency case with a delay-d observation model (the arbiter's registered and combinational grants are proved
  the same up to one cycle). Latency-insensitive
  equivalence has a mature theory [53] and checkers for designs that differ in latency, such as KAIROS for HLS
  refinements [54] and bounded latency equivalence checking for stall invariance [55]. A transaction-level
  observation model for CLEAR-RTL would reuse that machinery as stream comparators in the product machine; it is
  designed, not implemented.
- **Open-loop scenarios.** The product machine drives both readings with the same inputs, which presumes that the
  environment does not react to the design's outputs. Valid/ready producers do react: a producer that must hold
  `wvalid` until `wready` issues different input sequences to two readings whose `wready` differs. Our contracts
  require a witness to be legal for both readings, which is sound but can miss differences that only a reactive
  environment exposes. The principled fix composes each reading with its own copy of a nondeterministic environment
  model, driven by shared choice variables, and compares the observable transaction streams; questions then show two
  waveforms with different inputs, which is how engineers already reason about handshakes. We have not built it.
- **Template-bound invariants.** Houdini finds only invariants expressible in its templates. LLM-proposed candidates
  widen the space at no soundness cost, but proofs can still fail and degrade to unknown.
- **Lifting needs regular witnesses.** Lifting fits linear segment lengths; witnesses whose shape changes with size
  need a richer fit or plain BMC.
- **Single clock, two-valued semantics.** The pilot handles one clock, and its formal model is two-valued and
  zero-initialized. E12 measured what that costs on storage that is never reset: the formal witness for
  `OutputZeroIfEmpty` needed a write and a reset (3 cycles), where four-state simulation sees the difference at the
  first cycle after power-up. The two-valued model delayed that difference but did not hide it; it could hide a
  difference that exists only on uninitialized state, so every proof is cross-checked by four-state random simulation,
  and a formal model with unconstrained power-up values for non-reset state is future work. Multiple clocks and
  clock-domain crossings are out of scope.
- **Oracle model.** E9 uses a symmetric noise model; real errors are likely correlated with scenario length and
  complexity. Study C measures them.
- **Verification view.** Invariant checks need access to internal state, here through debug ports, in commercial
  tools through `bind`. Black-box IP limits this to output-level proofs.

## 11. Conclusion

When a specification is ambiguous, there is no correct circuit to generate, only a correct question to ask.
CLEAR-RTL makes that question concrete: a short scenario, produced by a model checker under the block's real contract,
lifted to the real design size and confirmed by replay, with options that are guaranteed to matter. The pilot shows
that formal triage merges readings soundly, that relational invariants and witness lifting remove the two scaling
limits we found, that contracts and observation models remove questions as the theory predicts, and that a Bayesian
policy absorbs wrong answers. Production IP shows that the ambiguities are real enough that vendors parameterize them,
and OpenTitan's FIFO shows that the pipeline runs on such IP unchanged and asks one short question where its
documentation leaves the integrator two parameters to decide. Along the way, every one of nine configuration
hazards in our own formal flow was caught only because two engines disagreed or a control failed, which is a lesson
for any agent that consumes formal verdicts.
The full study will measure how much of the field's reported progress on ambiguous items is convention matching, and
how much engineer time it takes to replace guessing with knowing.

## References

Verified in this revision (title, authors or source, identifier): [1]-[8], [10], [11], [13]-[15], [22]-[24],
[29]-[36], [38], [41]-[46], [49], [50], [52]-[55]. Classic references [16]-[21], [25]-[27], [37] are standard but were not re-checked here;
items marked [verify] need checking before submission.

[1] Y. Zhao et al. MAGE: A Multi-Agent Engine for Automated RTL Code Generation. DAC 2025.
[2] X. Kong, T. Tabassum, M. Abdelwahab, H. Zheng. A Progressive Approach to Synthesizable RTL Design Generation Using LLMs (VeriRefine). arXiv:2607.18519, 2026.
[3] Y. Wu, W. Fang, J. Wang, W. Li, Z. Guo, Z. Xie. AssertLLM2: A Comprehensive LLM Benchmark for Assertion Generation from Design Specifications. arXiv:2605.27472, 2026.
[4] M. Nie et al. HierSVA: A Data Synthesis Pipeline, Dataset, and Benchmark for LLM-Driven Hierarchical Hardware Formal Verification. arXiv:2606.13706, 2026.
[5] H. Zheng, J. R. Imperial, B. Nadimi, X. Kong. A Survey on LLM-Integrated Hardware Design Verification. arXiv:2610.10580, 2026.
[6] N. Pinckney et al. Comprehensive Verilog Design Problems (CVDP). arXiv:2506.14074, 2025.
[7] J. Wang, S. Liu, W. Fang, Y. Wu, Y. Zhu, Z. Xie. RTL-BenchLS: A Large-Scale Benchmark for RTL Reasoning and Generation with Large Language Models. arXiv:2606.08976, 2026.
[8] Z. Yu, M. Liu, M. Zimmer, Y. C. Lin, Y. Liu, H. Ren. Spec2RTL-Agent: Automated Hardware Code Generation from Complex Specifications Using LLM Agent Systems. arXiv:2506.13905, 2025.
[9] AIvril: AI-Driven RTL Generation with Verification In-The-Loop. arXiv:2409.11411, 2024. [verify authors]
[10] W. Bing, B. Li. SpecLens: LLM-Based Verilog Generation with Specification-Derived Constraints via Behavioral Divergence. arXiv:2609.16729, ASP-DAC 2027.
[11] Z. Zhao, B. Li, Y. Li, Z. Yan, U. Schlichtmann. VClare: Resolving Imperfect Specifications in LLM-Based Verilog Generation. arXiv:2607.24854, 2026.
[12] Z. Zhao et al. VRank: Enhancing Verilog Code Generation from Large Language Models via Self-Consistency. ISQED 2025, arXiv:2502.00028. [verify author list]
[13] Z. Zhao, B. Li, G. L. Zhang, U. Schlichtmann. VFocus: Better Verilog Generation from Large Language Model via Focused Reasoning. SOCC 2025, arXiv:2511.02285.
[14] F. Mu et al. ClarifyGPT: A Framework for Enhancing LLM-Based Code Generation via Requirements Clarification. FSE 2024.
[15] S. K. Lahiri, S. Fakhoury et al. Interactive Code Generation via Test-Driven User-Intent Formalization. arXiv:2208.05950, 2022; S. Fakhoury, A. Naik, G. Sakkas, S. Chakraborty, S. K. Lahiri. LLM-Based Test-Driven Interactive Code Generation: User Study and Empirical Evaluation. IEEE TSE 50(9):2254-2268, 2024.
[16] S. Dasgupta. Analysis of a Greedy Active Learning Strategy. NeurIPS 2004.
[17] D. Golovin, A. Krause. Adaptive Submodularity: Theory and Applications in Active Learning and Stochastic Optimization. JAIR 42, 2011.
[18] D. Golovin, A. Krause, D. Ray. Near-Optimal Bayesian Active Learning with Noisy Observations. NeurIPS 2010.
[19] A. R. Bradley. SAT-Based Model Checking without Unrolling. VMCAI 2011.
[20] N. Een, A. Mishchenko, R. Brayton. Efficient Implementation of Property Directed Reachability. FMCAD 2011.
[21] A. Biere, A. Cimatti, E. Clarke, Y. Zhu. Symbolic Model Checking without BDDs. TACAS 1999.
[22] N. Pinckney, C. Batten, M. Liu, H. Ren, B. Khailany. Revisiting VerilogEval: A Year of Improvements in Large-Language Models for Hardware Code Generation. ACM TODAES 30(6), 2025.
[23] S. Liu, Y. Lu, W. Fang, M. Li, Z. Xie. OpenLLM-RTL: Open Dataset and Benchmark for LLM-Aided Design RTL Generation (RTLLM 2.0). ICCAD 2024, arXiv:2503.15112.
[24] M. Cosler, C. Hahn, D. Mendoza, F. Schmitt, C. Trippel. nl2spec: Interactively Translating Unstructured Natural Language to Temporal Logics with Large Language Models. CAV 2023.
[25] S. Jha, S. Gulwani, S. A. Seshia, A. Tiwari. Oracle-Guided Component-Based Program Synthesis. ICSE 2010.
[26] D. Angluin. Learning Regular Sets from Queries and Counterexamples. Information and Computation 75(2), 1987.
[27] R. Ji, J. Liang, Y. Xiong, L. Zhang, Z. Hu. Question Selection for Interactive Program Synthesis. PLDI 2020.
[28] C. Wolf. Yosys Open SYnthesis Suite. https://yosyshq.net/yosys/
[29] E. L. Alvanaki, J. Yang, B. Seyoum, L. P. Carloni. NoTB: Oracle-Free Triage of LLM-Generated RTL via Cross-Model Formal Consensus. arXiv:2608.21962, 2026.
[30] H. Jia, R. Morris, H. Ye, F. Sarro, S. Mechtaev. Automated Repair of Ambiguous Problem Descriptions for LLM-Based Code Generation (SpecFix). ASE 2025, arXiv:2505.07270.
[31] L. Müller, Q. Liu, R. Drechsler. LLM-enabled Behavior Driven Development Workflow for Formally Verified Hardware Designs. arXiv:2609.15318, 2026.
[32] FormalRTL: Verified RTL Synthesis at Scale. arXiv:2603.08738, 2026. [verify authors]
[33] NotSoTiny: A Large, Living Benchmark for RTL Code Generation. arXiv:2512.20823, 2025. [verify authors]
[34] GateTruth: Auditing the Rigor of RTL Design Benchmarks via Mutation Testing. arXiv:2608.12635, 2026. [verify authors]
[35] EVOLVE: Evolutionary Search for LLM-Based Verilog Generation and Optimization (introduces Mod-VerilogEval v2). arXiv:2601.18067, 2026. [verify authors]
[36] J. Zhang, C. Liu, L. Cheng, X. Li, H. Li. Understanding and Mitigating Errors of LLM-Generated RTL Code. IEEE TCAD (accepted), arXiv:2508.05266.
[37] C. Flanagan, K. R. M. Leino. Houdini, an Annotation Assistant for ESC/Java. FME 2001.
[38] Siemens EDA. 2024 Wilson Research Group IC/ASIC Functional Verification Trend Report (white paper), 2024.
[39] H. Foster. The 2022 Wilson Research Group Functional Verification Study, Part 12. Siemens Verification Horizons blog, January 2023; and SemiEngineering, "ASIC/IC Trends With A Focus On Factors Of Silicon Success" (2018 study).
[40] ISO 26262-8:2018, Road vehicles: Functional safety, Part 8: Supporting processes, Clause 6. [verify wording against the standard]
[41] lowRISC. OpenTitan `prim_fifo_sync.sv`, hw/ip/prim/rtl. https://github.com/lowRISC/opentitan
[42] Intel. Embedded Memory User Guide, FIFO parameter settings (`scfifo`: lpm_showahead, overflow_checking, underflow_checking).
[43] AMD. UG974 Vivado Design Suite Libraries Guide, XPM_FIFO_SYNC (READ_MODE, FIFO_READ_LATENCY).
[44] Cadence. Jasper Sequential Equivalence Checking (SEC) App, product description.
[45] Cadence. Cadence Unleashes ChipStack AI Super Agent, press release, 10 February 2026; Cadence Announces ChipStack AI Super Agent (Level-5 autonomy), press release, 31 May 2026. [verify deployment list]
[46] Reuters. Synopsys lays out strategy for AI "agents" to design computer chips, 20 March 2025; Synopsys advances agentic AI chip design with AMD and Microsoft, 2026. [verify]
[47] J. Liu, T. Zhou, T. Jiang. Veri-Sure: Multi-Agent RTL Code Generation with Temporal Tracing, Slicing and Formal Verification. arXiv:2601.19747, 2026.
[48] A. Sharma, C. David. Assessing Correctness in LLM-Based Code Generation via Uncertainty Estimation. arXiv:2502.11620, 2025. [verify]
[49] J. J. W. Wu, F. H. Fard. HumanEvalComm: Benchmarking the Communication Competence of Code Generation for LLMs and LLM Agent. arXiv:2406.00215; journal-first paper at FSE 2026.
[50] S. Vijayvargiya, X. Zhou, A. Yerukola, M. Sap, G. Neubig. Ambig-SWE: Interactive Agents to Overcome Underspecificity in Software Engineering. ICLR 2026, arXiv:2502.13069.
[51] C. A. J. van Eijk. Sequential Equivalence Checking Based on Structural Similarities. IEEE TCAD 19(7), 2000. [verify pages]
[52] A. Mishchenko, M. L. Case, R. K. Brayton, S. Jang. Scalable and Scalably-Verifiable Sequential Synthesis. ICCAD 2008, pp. 234-241.
[53] L. P. Carloni, K. L. McMillan, A. L. Sangiovanni-Vincentelli. Latency Insensitive Protocols. CAV 1999, LNCS 1633, pp. 123-133.
[54] L. Piccolboni, G. Di Guglielmo, L. P. Carloni. KAIROS: Incremental Verification in High-Level Synthesis through Latency-Insensitive Design. FMCAD 2019, pp. 105-109.
[55] P. Pan, C. Batten. Formal Verification of the Stall Invariant Property for Latency-Insensitive RTL Modules. MEMOCODE 2023, pp. 148-158.

## Appendix A. Gap register

Every gap we found while building and stress-testing this work, with what we did about it. Severity: **critical**
(would sink the paper if unaddressed), **major** (a reviewer would require it), **minor**. Status: **closed** (fixed and
measured in the pilot), **partly closed**, **designed** (method specified, evaluation planned), **open**.

| # | gap | severity | how this revision addresses it | status |
|---|---|---|---|---|
| | **Novelty and positioning** | | | |
| G1 | Merging candidates by proved sequential equivalence is already done by NoTB [29] | major | Not claimed as new. Corollary 1 shows consensus measures a shared convention on ambiguous items; NoTB's multi-family generation is reused as a reading generator and its "defer" set as a trigger for questions | closed |
| G2 | Clarifying questions from divergent samples exist in software (ClarifyGPT, TiCoder, SpecFix), and distinguishing-input queries are classic (OGIS, L*, question selection) | major | Contribution restated as the hardware-specific combination (deep temporal witnesses, proved merges, contracts and observers); related-work table extended | closed |
| G3 | The field moves monthly; "first" claims age fast | minor | Literature re-checked in November 2026; uncertain details marked [verify] | partly closed (re-check before submission) |
| | **Theory** | | | |
| G4 | The 1/k ceiling assumes uniform intent; real conventions are skewed | major | Ceiling stated as max π; decision rule uses π; Study A estimates π on real items | closed in text, measured in Study A |
| G5 | An out-of-hypothesis intent that agrees with the chosen class on every question is accepted silently (observed on the arbiter, E11, and on 22 of 40 intents with plain LLM samples, E13) | critical for safety use | Mutant-directed confirmation along catalog axes (E11); richer hypothesis spaces from LLM enumeration (E13: 7 to 8 wrong commits of 40 instead of 22); and one yes/no review of the chosen design on a random 40-cycle scenario, which caught every remaining wrong commit with enumerated readings and cannot raise a false alarm (E13) | largely closed (no coverage guarantee beyond the hypothesis space) |
| G6 | Unit question cost ignores scenario length and complexity | minor | Folding (E7) shortens long scenarios; cost-aware greedy selection is a drop-in change | partly closed |
| G7 | Perfect oracle | major | Bayesian policy with an unresolved outcome (E9) | closed in simulation; human error model in Study C |
| G8 | Environment and observation models were assumed given | major | Both are ledger entries; "cannot happen" and "either is fine" answers refine them; Proposition 4; E4 | closed |
| G9 | Unconstrained inputs produce scenarios an engineer rejects as impossible | major | Contract-respecting product machine, legality for both readings, replay audit (E4) | closed |
| G10 | Cycle-accurate equivalence over-asks about latency when only order matters | major | Fixed-latency differences: a delay-d observation model turns them into ordinary equivalence checks; on the arbiter all 8 combinational/registered pairs are proved equal with one cycle of skew under "no reset after start", halving its classes for such an observer, and the watchdog's boundary axis is correctly not merged (E16). Data-dependent latency (handshakes) needs stream comparators reusing latency-insensitive equivalence [53, 54, 55] | partly closed |
| G11 | Pairwise triage is O(n²) and axes may interact | major | Factored triage with context checks and a final full proof (E10) | partly closed |
| | **Formal and technical** | | | |
| G12 | Equivalence proofs across state encodings stopped at FIFO depth 16 (E2b) | critical | Houdini over invariant templates at depth 4, checked by one-step induction with two independent engines at every depth to 1024 (E5); PDR on the strengthened property stops at 128, so induction is the checking engine | closed for the FIFO; generality measured in Study D |
| G13 | BMC cannot reach deep witnesses (depth 1024) | major | Witness lifting validated by replay (E6) | closed for witnesses with regular shape |
| G14 | A miter option (`-ignore_gold_x`) silently hid divergences | critical | Option removed; cross-engine discipline (Section 3.8) | closed |
| G15 | Formal checks started from the all-zero state, but one arbiter reading resets to a non-zero state; witnesses then did not replay | critical | Found by replay in this revision; wrappers force a reset in the first formal cycle when any reading's reset state is non-zero, and BMC drops that cycle | closed |
| G15b | Factored triage can miss an axis interaction in an untested context, and the final proof against the identified class does not catch it | major | Found while writing up E10; dropped axes are re-proved irrelevant in the identified context before committing (Section 3.2) | closed in method; not exercised by the pilot (no interactions occurred) |
| G16 | Yosys folds an output register into a registered memory read address; the invariant is then not inductive at any depth on that netlist (E5) | major | Netlists for invariant checks keep the register (`memory -nordff`); invariants must name state that survives elaboration | closed |
| G17 | Invariants need internal state | minor | Debug ports here, SVA `bind` in commercial tools; black-box IP limited to output-level proofs | designed |
| G18 | Single clock; two-valued, zero-initialized formal model, which can delay or hide differences on state that is never reset | major | E12 measured the delay on OpenTitan's FIFO; E14 re-checks proofs with unconstrained power-up values for non-reset state, shows on a control that the zero-initialized model merges a pair the power-up model refutes, and finds that every re-checked merge survives; four-state random cross-checks remain; multiple clocks out of scope | partly closed (closed for single-clock proofs) |
| G19 | Industrial block sizes | critical for adoption | Per-output miters, factored triage, invariants, lifting, commercial engines; Study D | designed |
| | **Empirical** | | | |
| G20 | Hand-written readings make the pilot circular | critical | E13 uses readings written by six LLMs from two families in an isolated context; production IP shows the axes are real (Section 6.2); the hidden intents are still ours, so Study B needs intents written by others | partly closed |
| G21 | Only two toy designs | major | Third design with a different ambiguity type (arbiter, E8); production IP with its own parameters as readings (OpenTitan `prim_fifo_sync`, E12); larger IP in Study D; benchmark items in Study A | partly closed |
| G22 | Uniform random simulation is a weak baseline | major | Acknowledged; Study B adds LLM-directed testbenches and cross-family formal consensus | designed |
| G23 | No LLM in the pilot loop, so the agentic claim is untested | critical | E13 runs the loop with LLM generation and enumeration on ten specifications against baselines; E15 measures failures of two commercial models on a public benchmark; the full agentic study (Study B) remains | partly closed |
| G24 | No human data on answerability or time | major | Study C; folding reduces question size | designed |
| G25 | Benchmark audits already exist (Mod-VerilogEval, GateTruth, VeriRefine) | major | Study A redefined as an underdetermination audit; piloted on 71 VerilogEval items (E15): of 28 failures, 5 errors, 4 benchmark defects (one testbench race, one reference that contradicts its prompt), 19 defensible readings; protocol adds a formal equivalence pre-check and waveform replay | partly closed (one annotator, one model family) |
| G26 | One machine, fixed seeds | minor | Seeds fixed and logged; independent cross-checks for every verdict | partly closed |
| | **Industrial** | | | |
| G27 | No evidence of industrial demand | major | Vendor parameterization (Section 6.2); scenario S1 demonstrated on OpenTitan's FIFO (E12); field pilot (Study E) | partly closed |
| G28 | IP confidentiality | major | On-premises models and tools; interface-level questions | designed |
| G29 | Waiting for answers blocks an agent | major | Axes kept as parameters; deferred answers change parameters, not RTL | designed |
| G30 | Using the ledger as safety evidence needs tool qualification | major | Cross-engine agreement supports a tool-confidence argument; formal qualification is future work | open |
| G31 | Real specifications are long documents, not one sentence | major | Readings generated per requirement cluster; retrieval over long specifications | open |
| G32 | Specifications change | minor | Re-run triage on change; ledger diffs show which answers are affected | designed |
| G33 | Return on investment is unquantified | major | Decision-rule inputs (q, π, L) are measurable; Study E reports them | open |
| | **Found in this revision** | | | |
| G34 | Replay ran traces back to back in one simulation and mapped X to 0 per hex digit: non-reset storage leaked between traces and an X zeroed neighbouring bits, so the minimizer accepted witnesses that did not diverge on their own | critical | Found on OpenTitan's FIFO (a question with two identical options); one simulator process per trace, X mapped per bit; smoke tests reproduce every earlier witness | closed |
| G35 | ABC `ind -F 1` checks zero transitions; used as the confirming engine, it returned undecided on valid proofs | major | `ind -F 2` with a separate `bmc3` base case; found because PDR and the confirming engine disagreed | closed |
| G36 | Shared-input products presume an open-loop environment; reactive (valid/ready) producers can expose differences that no shared input sequence does | major | Per-reading environment copies with shared nondeterministic choices, comparing transaction streams (Section 10) | designed |
| G37 | A reviewer will ask whether ABC's own sequential-equivalence engines (signal correspondence, `dprove`) prove the FIFO encodings without templates | major | Measured (Section 5.3): `dprove` and `scorr` + PDR prove depths 4 and 16 and give up at 64, where invariant plus induction takes about a second; signal correspondence cannot express `count = wp - rp` | closed |
| G38 | The valid-masked observer is not safe to assume in security reviews: stale data on `rdata` while `rvalid` is low is a leak (E12) | major | Observation model treated as part of the threat model; asked, never assumed, when the requirement is security-relevant | designed |
| G39 | Clarification results must be comparable with software benchmarks, and a method may ask about bugs on unambiguous items | minor | Study B adds unambiguous control items, communication rate and good-question rate [49, 50], and reports bug questions separately | designed |

## Appendix B. Reviewer pre-mortem

| likely objection | response in the paper |
|---|---|
| "Proposition 1 is trivial." | Yes, and that is the point: it is trivial yet the field's evaluation ignores it, and Corollary 1 extends it to consensus methods. The contribution is the measurement it motivates (Study A) and the mechanism that escapes it. |
| "NoTB already merges candidates by formal equivalence." | Agreed and cited; we do not claim proved merging as new. NoTB answers "is this design correct?" assuming one intent; CLEAR-RTL answers "which intent?" and asks when the answer is not in the specification. The two compose (Section 1.2). |
| "Just ask the user everything." | The always-ask baseline is in Study B. Proposition 3 and E4 show many apparent ambiguities are provably irrelevant once the observer and contract are known; under the usual FIFO contract and valid-masked observation no design question remains. |
| "Hand-written readings make the pilot circular." | Production IP from three organizations parameterizes the same axes (Section 6.2); Study B uses LLM-generated readings and measures abstention when they miss the intent. |
| "PDR will not scale." | E2b showed where it stops; E5 shows Houdini invariants found at depth 4 and checked at the target depth carry the proof much further, and E6 shows witnesses can be lifted. Unproved pairs are labeled unknown and never merged. |
| "Lifted witnesses are heuristic." | The lifting is heuristic; the witness is not, because it counts only after the target-size readings diverge on it in simulation. |
| "Simulated oracles overstate gains." | E9 adds answer noise; Study C uses real engineers and supplies the error model. |
| "Random simulation is a straw man." | Agreed for detection; Study B uses LLM-directed testbenches. The formal route's lasting advantages are justified merges, minimal witnesses and no testbench authoring. |
| "Isn't this ClarifyGPT for Verilog?" | ClarifyGPT detects divergence on sampled inputs and asks in natural language. CLEAR-RTL proves equivalences, witnesses deep divergences under the block's contract, asks with checked scenarios, refines the environment and observer from answers, and gives identification guarantees with abstention (Section 8). |
| "Who would deploy this?" | Section 6: an IP configuration assistant needs no generated RTL at all, and specification review fits existing design reviews; agentic flows are the third step. |
| "These are toy designs." | E12 runs the unchanged pipeline on OpenTitan's production FIFO with the IP's own parameters as readings. It is still a primitive, not a subsystem; Study D scales up. |
| "ABC already proves sequential equivalence; why templates?" | Measured in Section 5.3: ABC's `dprove` and `scorr` + PDR stop at depth 64, like plain PDR, because the needed relation is arithmetic rather than a signal correspondence. Invariant plus induction proves depth 64 in about a second and depth 1024 in 47 s. |
| "Why should anyone trust your formal pipeline?" | Section 5.13 lists nine configuration hazards we hit, five of which would have produced wrong results silently; all were caught by the two-engine rule or by controls, which the paper recommends for any agent that consumes formal verdicts. |
| "Your simulated user is easier than an LLM user." | It is stricter about leakage: it answers by running the hidden intent on the shown scenario, so it reveals only what the question asks. An LLM answerer holding the full specification, as in HumanEvalComm and Ambig-SWE, is a secondary condition in Study B. |

## Appendix C. A folded question at depth 1024

The FULL_RW question for a FIFO of depth 1024, generated by witness lifting (E6) and folded (E7). Data values are
item numbers modulo 16 (4-bit data).

| cycles | wr_en | wr_data | rd_en | A: conventional | B: write accepted when full |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 0 | rd_data=0 rd_valid=0 full=0 empty=1 | rd_data=0 rd_valid=0 full=0 empty=1 |
| 2-1024 (1023x) | 1 | 2, 3, ... (1023 values) | 0 | rd_data=0 rd_valid=0 full=0 empty=0 | rd_data=0 rd_valid=0 full=0 empty=0 |
| 1025 | 1 | 1 | 1 | rd_data=0 rd_valid=0 full=1 empty=0 | rd_data=0 rd_valid=0 full=1 empty=0 |
| 1026 | 0 | 0 | 0 | rd_data=1 rd_valid=1 **full=0** empty=0 | rd_data=1 rd_valid=1 **full=1** empty=0 |

*Which behavior is intended? (or: either is fine / this cannot happen / none of these)*

An engineer who answers "this cannot happen" (cycle 1025 writes into a full FIFO) adds the contract "no write when
full", which by E4 removes this question and its axis entirely.

## Appendix D. Reproducibility

Tools live in a WSL micromamba environment named `eda` (Yosys 0.69 with `yosys-abc`, Icarus Verilog 13.0, Python
3.12); plotting uses a separate environment with matplotlib. From the repository root on Windows:

```
wsl -d Ubuntu -- bash tools/install_eda.sh        # once
wsl -d Ubuntu -- bash tools/run_pilot.sh all      # E1, E2, E3
wsl -d Ubuntu -- bash tools/run_pilot.sh e2b      # per-output scaling
wsl -d Ubuntu -- bash tools/run.sh python -m experiments.kind_check
wsl -d Ubuntu -- bash tools/run_gaps.sh all       # E4 to E11
wsl -d Ubuntu -- bash tools/run.sh python -m experiments.e5_confirm    # invariant + PDR at depths 4 to 1024
wsl -d Ubuntu -- bash tools/run.sh python -m experiments.e5_abc        # ABC base case and 1-induction, both netlists
wsl -d Ubuntu -- bash tools/run.sh python -m experiments.e5_baselines  # ABC dprove, scorr + pdr, plain k-induction
wsl -d Ubuntu -- bash tools/run.sh python -m experiments.ot_import     # fetch and elaborate OpenTitan prim_fifo_sync
wsl -d Ubuntu -- bash tools/run.sh python -m experiments.e12_opentitan # E12
wsl -d Ubuntu -- bash tools/report.sh             # results/summary.md and figures
```

E12 uses OpenTitan at commit `b84154c71810e853c0b37c00e96bb830804dd9f4` (Apache-2.0). `experiments/ot_import.py`
applies two patches for the Yosys 0.69 front end, recorded in `rtl/third_party/opentitan/PATCHES.md`: the package
function `prim_util_pkg::vbits(x)` is inlined as its own body, `((x) == 1 ? 1 : $clog2(x))`, and the packed array
`logic [Depth-1:0][Width-1:0] storage` is declared as `logic [Width-1:0] storage [0:Depth-1]`, which indexes the same
entries. `Secure` is 0, so `err_o` is constant and omitted, and `clr_i` is tied to 0.

Every experiment writes a JSON file in `results/` and a log next to it. Random seeds are fixed in the code. The
smoke tests `experiments/smoke.py` and `experiments/smoke_gaps.py` exercise every component in under a minute.
