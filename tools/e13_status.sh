#!/bin/bash
# Progress of a running E13 triage: uptime, busiest workers, and work-dir entries per spec.
uptime
ps -eo pid,etime,pcpu,cmd --sort=-pcpu | grep -E 'e13_triage|yosys|vvp' | grep -v grep | head -6
for d in "$HOME"/clear-work/e13/*/; do
  printf '%s %s\n' "$(basename "$d")" "$(ls "$d" | wc -l)"
done
