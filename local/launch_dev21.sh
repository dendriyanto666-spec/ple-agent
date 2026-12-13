#!/bin/bash
# Detached launcher: the dev run must survive the tool session's process group.
cd /home/hatch/workspace/ple-hackathon || exit 1
setsid nohup python3 local/run_batch.py --prefix dev21 --force --time-sec 1500 \
  fill-compaction-acceptance > runs/dev21-batch.log 2>&1 < /dev/null &
echo "launched pid $!"
