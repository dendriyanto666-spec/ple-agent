#!/usr/bin/env bash
# detach the batch from the agent's shell so a session-level SIGTERM cannot
# take it down with the poll command (cost us one batch on 29 Nov 02:39 UTC).
set -u
cd /home/hatch/workspace/ple-hackathon || exit 1
prefix="$1"; shift
budget="$1"; shift
log="runs/batch-${prefix}.log"
: > "$log"
nohup setsid python3 local/run_batch.py --prefix "$prefix" --time-sec "$budget" "$@" >> "$log" 2>&1 &
child=$!
echo "launched pid=$child prefix=$prefix log=$log tasks=$*"
sleep 20
tail -n 3 "$log" | cut -c1-140
