#!/bin/bash
# Run the gap-closing experiments (E4 to E10) inside the eda env and keep a log next to the results.
cd /mnt/c/Users/chhab/clear-rtl
mkdir -p results
bash tools/run.sh python -u -m experiments.gaps "${1:-all}" 2>&1 | tee "results/gaps_${1:-all}.log"
