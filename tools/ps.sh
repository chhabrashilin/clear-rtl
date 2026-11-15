#!/bin/bash
ps -eo pid,etimes,pcpu,rss,args --sort=-etimes | grep -E "yosys|vvp|iverilog|python" | grep -v grep | cut -c1-160
