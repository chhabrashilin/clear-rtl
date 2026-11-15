#!/bin/bash
# Icarus Verilog 12 in its own env: VerilogEval v2 requires v12 ("iverilog v13 is not supported").
export MAMBA_ROOT_PREFIX="$HOME/micromamba"
MM="$HOME/.local/bin/micromamba"
"$MM" env list | grep -q '^ *iv12 ' || "$MM" create -y -n iv12 -c conda-forge "iverilog=12" python=3.12 >/dev/null
"$MM" run -n iv12 iverilog -V 2>&1 | head -1
sed -n 140,175p "$HOME/clear-work/ve/verilog-eval/Makefile.in"
