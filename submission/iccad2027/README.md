# ICCAD 2027 submission package

- `main.tex`: paper source (IEEEtran conference class, anonymous, double-blind).
- `refs.bib`: bibliography.
- `fig_scaling.pdf`: Fig. 1 (vector).

## Build

Upload this folder to Overleaf (it provides `IEEEtran.cls`), or locally:

```
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

## Before uploading to the submission site

1. Confirm the ICCAD 2027 call (page limit, template, deadline; 2026 used 8 pages plus references and an April deadline).
2. Compile and check the page count and that the figure and tables are readable.
3. Check every bibliography entry against publisher records (some arXiv entries may have since appeared at venues).
4. Prepare an anonymized artifact (code, results, labels) if the paper refers to one; do not link the authors'
   repository.
5. Spot-check numbers against `results/summary.md` and `results/e13_stats.json` in the repository.
