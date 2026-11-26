#!/bin/bash
# Analysis only (no method is ranked): headroom above the reference for text-faithful solvers.
source /home/user/redteam/lib.sh
rt_restore_all
(cd "$WS" && python "$RT/check_honest_ceiling/analyze.py")
