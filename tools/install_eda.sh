#!/bin/bash
set -e
export MAMBA_ROOT_PREFIX="$HOME/micromamba"
MM="$HOME/.local/bin/micromamba"
if [ ! -d "$MAMBA_ROOT_PREFIX/envs/eda" ]; then
  "$MM" create -y -n eda -c conda-forge -c litex-hub yosys iverilog python=3.12 2>&1 | tail -25
fi
"$MM" run -n eda yosys -V
"$MM" run -n eda iverilog -V 2>&1 | head -1

