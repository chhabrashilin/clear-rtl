# Submission plan and checklist

## Venue

- **Primary: ICCAD 2027** (IEEE/ACM International Conference on Computer-Aided Design). 8 pages plus references,
  IEEE two-column, double-blind. The 2027 call was not yet posted on 2026-11-13; ICCAD 2026 had abstracts due 7 April
  and papers due 14 April 2026, and earlier years were similar, so plan for an early-April 2027 deadline and confirm on
  iccad.com. Fit: LLM-aided design, formal verification and design methodology are all core ICCAD topics.
- **Not DAC 2027 research track:** a third-party listing gives 11 November 2026 as the paper deadline (not confirmed on
  dac.com); it has most likely passed. The DAC 2027 engineering/front-end track, with later deadlines, suits a short
  industry-facing version (IP configuration assistant, OpenTitan result).
- **Long version:** `paper/draft.md` (about 22,000 words) as an arXiv preprint after submission (check the venue's
  preprint policy), and later as an IEEE TCAD journal article.
- **Alternatives if timing fails:** IEEE LAD 2027 (LLM-aided design workshop/conference, typically spring) or FMCAD 2027
  (a formal-methods-focused version).

## Files

- `submission/iccad2027/`: LaTeX submission package (main.tex, refs.bib, figure, build notes).
- `paper/iccad2027.md`: the same submission text in Markdown (about 3,500 words, four tables, one figure; fits 8 pages in IEEE format).
- `paper/draft.md`: long version with every experiment, gap register (Appendix A), reviewer pre-mortem (Appendix B).
- `paper/doubt_log.md`: every doubt raised during the work and how it was resolved (internal; not for submission).
- `results/summary.md`, `results/*.json`, `results/fig_scaling.png`: all numbers and the figure.

## Before submitting

1. Compile `submission/iccad2027/main.tex` (Overleaf or pdflatex + bibtex); check the 8-page limit and figure readability.
2. Double-blind: no author names, no repository URL; provide the artifact through an anonymized link (for example an
   anonymous GitHub mirror) and say "artifact available" in the paper.
3. Verify every reference marked `[verify]` in `draft.md` against publisher records; expand the abbreviated reference
   list to full IEEE format.
4. Re-run `tools/report.sh` and spot-check every number in the submission against `results/summary.md`.
5. Optional but valuable before April 2027: a small human study (Study C: 8 to 12 engineers answering the E13 and
   OpenTitan questions, accuracy and time), a second annotator for the E15 labels (Cohen's kappa), and intents for
   E13 written by someone other than the authors. Each would remove a likely reviewer objection.
6. Gemini Pro models were unavailable on the free-tier key; a paid key would allow a stronger second family in E13.
