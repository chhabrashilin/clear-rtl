#!/bin/bash
# Rerun every experiment that uses a forced-reset wrapper, after the change that ties non-reset inputs to 0 during the
# forced reset cycle; then the full E13 triage. Logs go to results/rerun_round5.log.
set -o pipefail
LOG=/mnt/c/Users/chhab/clear-rtl/results/rerun_round5.log
R=/mnt/c/Users/chhab/clear-rtl/tools/run.sh
: > "$LOG"
bash /mnt/c/Users/chhab/clear-rtl/tools/run_gaps.sh e8,e9,e11 >> "$LOG" 2>&1 || echo "GAPS FAILED" >> "$LOG"
bash "$R" python -m experiments.e12_opentitan >> "$LOG" 2>&1 || echo "E12 FAILED" >> "$LOG"
bash "$R" python -m experiments.e12_render_valid >> "$LOG" 2>&1 || echo "E12V FAILED" >> "$LOG"
bash "$R" python -m experiments.e12_one_question >> "$LOG" 2>&1 || echo "E12Q FAILED" >> "$LOG"
rm -f /mnt/c/Users/chhab/clear-rtl/results/e13.json
bash "$R" python -m experiments.e13_triage >> "$LOG" 2>&1 || echo "E13 FAILED" >> "$LOG"
echo "ALL DONE" >> "$LOG"
