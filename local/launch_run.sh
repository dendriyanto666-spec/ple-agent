#!/bin/bash
# Usage: launch_run.sh <prefix> <task> [time_sec]
# Detached (setsid) so the agent run survives the tool session's process group.
cd /home/hatch/workspace/ple-hackathon || exit 1
PREFIX="$1"; TASK="$2"; TIME="${3:-1500}"
setsid nohup python3 local/run_batch.py --prefix "$PREFIX" --force --time-sec "$TIME" \
  "$TASK" > "runs/${PREFIX}-${TASK}.batch.log" 2>&1 < /dev/null &
echo "launched $PREFIX $TASK pid $!"
