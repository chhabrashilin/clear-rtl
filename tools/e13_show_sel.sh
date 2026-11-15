#!/bin/bash
# Show the module behind dispatcher index SEL in an E13 spec's core.v: usage e13_show_sel.sh <spec> <sel>
CORE="$HOME/clear-work/e13/$1/core.v"
LINE=$(grep -A1 "(SEL == $2) begin" "$CORE" | tail -1)
echo "instance: $LINE"
MOD=$(echo "$LINE" | awk '{print $1}')
awk -v m="$MOD" '$0 ~ "module "m"[ (#]" {p=1} p {print} p && /endmodule/ {exit}' "$CORE"
