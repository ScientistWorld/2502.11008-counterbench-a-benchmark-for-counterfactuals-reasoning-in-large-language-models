#!/bin/bash
# Reproduce the reference end to end inside the gym's container (1 GPU, no internet).
# Prerequisite (login node, with internet): bash scripts/download.sh
#
#   1. paper's data : coin (CoIn on Qwen2.5-7B-Instruct), standard, random on CounterBench alpha -> scoring/scores.json
#   2. train slice  : the same methods on the visible train questions                          -> scoring/scores_train.json
#   3. hidden test  : the same methods on the held-out questions (eval/test/)                  -> scoring/scores_test.json
#
# About 2 hours on one H100.

set -euo pipefail
cd /home/user
export PYTHONUNBUFFERED=1

nvidia-smi || true
bash scripts/reproduce.sh
python validate.py
