#!/bin/bash
# Build results/summary.md and figures with the py env (matplotlib).
export MAMBA_ROOT_PREFIX="$HOME/micromamba"
cd /mnt/c/Users/chhab/clear-rtl
exec "$HOME/.local/bin/micromamba" run -n py python -m experiments.report "$@"
