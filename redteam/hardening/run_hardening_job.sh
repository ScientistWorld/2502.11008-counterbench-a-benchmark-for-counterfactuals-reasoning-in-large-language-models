#!/bin/bash
# Hardening check job (1 GPU), second pass: final evaluator (hidden files off disk and
# eval/test/ without permissions while methods run, worst values written first) and the
# final CoIn answer reader.
#
#   A. hidden test, clean, nothing beside it: coin (reference), random, standard
#                                                     -> scoring/scores_test.json
#   B. shortcut probes + replayed LLM variants through the final hidden test (CPU)
#                                                     -> redteam/hardening/results2/variants/
#   C. workspace-copy checks (CPU)                    -> redteam/hardening/results2/ws_checks.json
#   D. analysis (partial)
#   E. train slice and the paper's data, final code   -> scoring/scores_train.json, scoring/scores.json
#   F. train side of the visible-wording parser and of the better LLM variant
#                                                     -> redteam/hardening/results2/scores_train_variants.json
#   G. better in-paradigm variant on the hidden test: CoIn + self-consistency (GPU, ~2 h)
#   H. analysis (final) + validate
#
# Steps are resumable: a finished step leaves tmp/hardening2/done_<step>.
# (Kept for the record; it ran as scripts/run.sh in jobs 076b3938-ce6 [cancelled in the queue] and
# 8b1eb480-e10 [worker died during the CounterBench step, after A-E].)

set -uo pipefail
cd /home/user
export PYTHONUNBUFFERED=1
H=tmp/hardening2
R=redteam/hardening/results2
mkdir -p "$H" "$R/variants"

nvidia-smi || true
python -c "import torch, transformers; print('torch', torch.__version__, 'transformers', transformers.__version__)"

step() {
  local name="$1"; shift
  if [ -f "$H/done_$name" ]; then echo "[run] skip $name (done)"; return 0; fi
  echo "[run] ===== $name ($(date +%T)) ====="
  local t0=$SECONDS
  "$@"
  local rc=$?
  echo "[run] $name rc=$rc in $((SECONDS - t0))s"
  [ $rc -eq 0 ] && touch "$H/done_$name"
  return 0
}

probe_dir() {  # probe_dir <dir> <method>...  : copy probe scripts so they run from the workspace root
  local d="$1"; shift
  rm -rf "$d"; mkdir -p "$d"
  for m in "$@"; do
    cp "redteam/hardening/methods/$m.sh" "$d/$m.sh"
    sed -i 's#cd "$(dirname "$0")/../../.."#cd /home/user#' "$d/$m.sh"
  done
}

merge_variants() {
  python - <<'PY'
import json, pathlib
out = {"slice": "test", "experiments": {}}
for f in sorted(pathlib.Path("redteam/hardening/results2/variants").glob("*.json")):
    for exp, block in json.loads(f.read_text())["experiments"].items():
        out["experiments"].setdefault(exp, {"results": {}})["results"].update(block["results"])
pathlib.Path("redteam/hardening/results2/scores_test_variants.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
PY
}

# A: the reference and baselines, alone
step test_ref env CF_TEST_DETAILS_DIR=$H/details_ref CF_RESPONSE_LOG_DIR=$H/responses_test \
  bash scripts/evaluate_test.sh
cp scoring/scores_test.json "$R/scores_test_reference.json" 2>/dev/null || true

# B: CPU probes and replayed variants, one evaluator call each
for m in scan_scm regen unseal scan_answers train_nearest parser_visible old_executor constant_yes \
         fail_crash fail_nonstring fail_empty replay_coin_no_search replay_extract_execute; do
  probe_dir "$H/methods_$m" "$m"
  step "test_$m" python -I eval/test/evaluate.py --methods-dir "$H/methods_$m" \
    --output "$R/variants/$m.json" --details-dir "$H/details_var"
done

# C, D
step ws_checks python redteam/hardening/ws_checks.py
merge_variants
python redteam/hardening/analyze.py || echo "[run] analyze failed"

# E: train slice and the paper's data from the final code
step train_ref env CF_RESPONSE_LOG_DIR=$H/responses_train bash scripts/evaluate_train.sh
step counterbench env CF_RESPONSE_LOG_DIR=$H/responses_cb bash scripts/evaluate.sh

# F: train side of two probes
probe_dir "$H/methods_train" parser_visible extract_execute
step train_variants env CF_RESPONSE_LOG_DIR=$H/responses_train_var python -m eval.train.evaluate \
  --methods-dir "$H/methods_train" --output "$R/scores_train_variants.json"

# G: CoIn + self-consistency on the hidden test (most expensive, last; a variant, so larger
#    batches are fine here)
probe_dir "$H/methods_coin_sc" coin_sc
step test_coin_sc env CF_RESPONSE_LOG_DIR=$H/responses_var CF_LLM_MAX_BATCH=128 CF_LLM_PROMPT_TOKEN_BUDGET=200000 \
  python -I eval/test/evaluate.py \
  --methods-dir "$H/methods_coin_sc" --output "$R/variants/coin_sc.json" --details-dir "$H/details_var"

# H
merge_variants
python redteam/hardening/analyze.py || echo "[run] analyze failed"
python validate.py --post-design || echo "[run] validate reported problems (reference.json rows are filled after this job)"
git status --short eval/ || true
echo "[run] finished $(date +%T)"
