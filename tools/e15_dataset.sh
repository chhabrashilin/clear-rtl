#!/bin/bash
# Copy the sequential problems of VerilogEval v2 spec-to-RTL (commit c498220d, MIT license) into results/e15/dataset.
set -e
SRC="$HOME/clear-work/ve/verilog-eval"
DST=/mnt/c/Users/chhab/clear-rtl/results/e15/dataset
mkdir -p "$DST"
cd "$SRC/dataset_spec-to-rtl"
for f in $(grep -l 'posedge clk' ./*_ref.sv); do
  p="${f%_ref.sv}"
  cp "${p}_prompt.txt" "${p}_ref.sv" "${p}_test.sv" "$DST/"
done
cp "$SRC/LICENSE" "$DST/LICENSE.verilog-eval"
git -C "$SRC" rev-parse HEAD > "$DST/COMMIT"
ls "$DST"/*_prompt.txt | wc -l
