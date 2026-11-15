#!/bin/bash
# Run the pilot inside the eda env and keep a log next to the results.
pkill -f "experiments.pilot" 2>/dev/null
cd /mnt/c/Users/chhab/clear-rtl
mkdir -p results
bash tools/run.sh python -u -m experiments.pilot "${1:-all}" 2>&1 | tee "results/pilot_${1:-all}.log"
