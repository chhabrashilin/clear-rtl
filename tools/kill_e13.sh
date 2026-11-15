#!/bin/bash
# Stop any running E13 triage workers and their solver children.
pkill -f "experiments.e13_triage" 2>/dev/null
pkill -f "yosys-abc" 2>/dev/null
pkill -f "vvp -n" 2>/dev/null
sleep 2
ps -eo pid,cmd | grep -E "e13_triage|yosys-abc|vvp" | grep -v grep || echo "no e13 processes"
