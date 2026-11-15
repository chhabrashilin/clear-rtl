#!/bin/bash
# Run a command inside the eda micromamba env from the repo root.
export MAMBA_ROOT_PREFIX="$HOME/micromamba"
cd /mnt/c/Users/chhab/clear-rtl
exec "$HOME/.local/bin/micromamba" run -n eda "$@"
