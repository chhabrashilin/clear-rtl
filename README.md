# CLEAR-RTL pilot

Formal counterexamples as clarifying questions for ambiguous RTL specifications. This repository holds the pilot that
backs `paper/draft.md`.

## What it does

Given a hardware spec and a set of candidate readings (`rtl/`, one parameter per ambiguity), the pipeline:

1. builds a miter for every pair of readings and checks it with ABC: PDR proves equivalence, `bmc3` returns the
   shortest separating trace (`clear/formal.py`);
2. replays every trace in Icarus Verilog and cross-checks every proof with randomized simulation (`clear/sim.py`);
3. minimizes each trace into a short, readable scenario and renders it as a multiple-choice question
   (`clear/query.py`, output in `results/questions.md`);
4. runs greedy identification against a hidden intent, with "none of these" leading to abstention.

Gap-closing extensions (`clear/product.py`, `clear/lift.py`, `clear/noisy.py`):

- environment contracts: a product machine that counts a divergence only on input sequences legal for both readings;
- relational invariants: Houdini over templates finds an invariant on a small instance; a base case and one-step
  induction, run by ABC and by Yosys SAT, check it at the target size ("learn small, check large");
- witness lifting: fit witness segment lengths across two small sizes, extrapolate, confirm by replay;
- folded questions, Bayesian identification under wrong answers, factored (per-axis) triage, and mutant-directed
  confirmation against silent acceptance of out-of-hypothesis intents.

## Experiments

| id | question | output |
|---|---|---|
| E1 | Which readings are actually different circuits, under each observation model? | `results/e1.json` |
| E2 | How often does random-simulation clustering expose an ambiguity, versus formal analysis, as the corner state gets deeper? | `results/e2.json`, `results/fig_e2_detection.*` |
| E2b | Does one miter per output rescue the deep FIFO cases, and do equivalence proofs scale? | `results/e2b.json` |
| E3 | How many questions identify a hidden intent, and does the loop abstain when the intent is outside the hypothesis space? | `results/e3.json` |
| k-ind | Can plain k-induction (Yosys `sat -tempinduct`) prove the two FIFO encodings equal? (It cannot; this is why PDR is used.) | `results/kind.json` |
| E4 | Which ambiguities survive under environment contracts (no write when full, no read when empty)? | `results/e4.json` |
| E5 | Do Houdini-found relational invariants make equivalence proofs scale to depth 1024? | `results/e5.json`, `results/fig_scaling.*` |
| E6/E7 | Can witnesses be lifted from small to large sizes, and how short are folded questions? | `results/e6.json`, `results/questions_folded.md` |
| E8 | Does the method carry over to a round-robin arbiter (priority and latency ambiguities)? | `results/e8.json`, `results/questions_arbiter.md` |
| E9 | How do elimination and a Bayesian policy cope with wrong answers? | `results/e9.json` |
| E10 | Does per-axis triage reproduce the all-pairs classes with fewer checks? | `results/e10.json` |
| E11 | Are out-of-hypothesis intents accepted silently, and does a confirmation round catch them? | `results/e11.json` |
| E5 confirm | Invariant + PDR on the `-nordff` netlist; ABC base case and 1-induction on both netlists, depths 4 to 1024 | `results/e5_confirm.json` |
| E5 baselines | Do ABC's own SEC engines (`dprove`, `scorr` + `pdr`) or plain k-induction prove the encodings without templates? | `results/e5_baselines.json` |
| E12 | Production IP: OpenTitan `prim_fifo_sync` with its parameters `Pass` and `OutputZeroIfEmpty` as the readings | `results/e12.json`, `results/questions_opentitan.md` |
| E13 | Study B pilot: 10 specs, LLM-generated readings (6 models, two families), enumerated readings and parameterized families as CLEAR-RTL's generators, hidden intents, baselines (single sample, majority, cross-family consensus) | `results/e13.json`, `results/e13_stats.json`, `results/e13_noisy.json`, `results/questions_e13.md` |
| E14 | Do proofs hold for arbitrary power-up contents of non-reset state? | `results/e14.json` |
| E15 | Study A pilot: 71 sequential VerilogEval v2 problems; what are benchmark failures made of? | `results/e15/` (eval, formal, waveform check, annotations, summary) |
| E16 | Which ambiguities are only a fixed delay (latency-insensitive observer)? | `results/e16.json` |

`results/summary.md` collects the tables.

## Running

Tools live in a WSL micromamba env called `eda` (Yosys, ABC via `yosys-abc`, Icarus Verilog):

```
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/install_eda.sh      # once
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.smoke
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run_pilot.sh all    # E1, E2, E3
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run_pilot.sh e2b    # per-output scaling, about 75 min
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.kind_check
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.smoke_gaps
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run_gaps.sh all     # E4 to E11 (or a list: e8,e10)
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.e5_confirm    # about 90 min
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.e5_abc        # needs e5 and e5_confirm work dirs
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.e5_baselines
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.ot_import     # writes rtl/ot_fifo_core.v
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.e12_opentitan
python experiments\e13_generate.py; python experiments\e13_generate.py --enum; python experiments\e13_generate.py --param   # Windows (Claude CLI, GEMINI_API_KEY)
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.e13_triage
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.e13_stats
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.e13_noisy
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.e14_powerup
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/e15_dataset.sh; wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/install_iv12.sh
python experiments\e15_generate.py   # Windows
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.e15_eval   # then e15_waveform, e15_formal; e15_summary
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/run.sh python -m experiments.e16_latency
wsl -d Ubuntu -- bash /mnt/c/Users/chhab/clear-rtl/tools/report.sh           # tables and figures (py env)
```

`rtl/ot_fifo_core.v` is generated from OpenTitan (Apache-2.0) at a pinned commit; see
`rtl/third_party/opentitan/PATCHES.md` for the two front-end patches. `paper/doubt_log.md` records every doubt raised
while building the pilot and how it was resolved.

## Known traps

- Do not use `miter -ignore_gold_x`. After undefined values become constants it ignores every output bit where the
  reference is 0, which hides divergences and can produce false equivalence proofs. The pilot caught this through
  simulation replay.
- `write_aiger -zinit` turns uninitialized flip-flops into free inputs; run `setundef -zero -init` first so the
  initial state is the reset state.
- Plain k-induction does not prove the two FIFO implementations equivalent; PDR does, and with a Houdini invariant
  one-step induction does too.
- Formal checks start from the all-zero state. If any reading resets to a non-zero state, set `reset_init=True` on
  the family so the wrapper forces a reset in the first formal cycle (otherwise witnesses will not replay).
- For invariant checks use `memory -nordff`; otherwise Yosys folds output registers into registered read addresses
  and the invariant is not inductive on the resulting netlist at any depth.
- ABC's `ind -F k` counts timeframes: one-step induction is `ind -F 2` (`-F 1` checks zero transitions and always
  returns undecided). Pair it with `bmc3 -F 2` for the base case.
- Once an invariant is known, check it by induction, not PDR: PDR relearns wide equalities clause by clause and
  stops at FIFO depth 128, while induction proves depth 1024 in under a minute.
- Imported IP may keep state across reset (OpenTitan's FIFO storage). Replay therefore runs every trace in its own
  simulator process and maps X to 0 bit by bit; batching traces or translating X per hex digit produces false
  witnesses. Formal export runs `async2sync` for asynchronous resets.
