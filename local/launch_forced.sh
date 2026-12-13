#!/usr/bin/env bash
# one-off detached run with --force (launch_batch.sh cannot pass --force)
set -u
cd /home/hatch/workspace/ple-hackathon || exit 1
prefix="$1"; shift
budget="$1"; shift
log="runs/batch-${prefix}.log"
: > "$log"
setsid venv-ifc/bin/python local/run_batch.py --prefix "$prefix" --time-sec "$budget" --force "$@" >> "$log" 2>&1 < /dev/null &
child=$!
echo "launched pid=$child prefix=$prefix log=$log tasks=$*"
sleep 20
tail -n 4 "$log" | cut -c1-160
