#!/bin/bash
# Hardening job (1 GPU). Re-runs the reference end to end and checks the test.
#
#   1. hidden test, clean: coin (reference), standard, random   -> scoring/scores_test.json
#   2. train slice: same methods                                -> scoring/scores_train.json
#   3. paper's data (CounterBench alpha): same methods          -> scoring/scores.json
#   4. variants + shortcut probes on the hidden test, one call each
#                                                               -> redteam/hardening/results/variants/
#   5. a few probes on train (train/test gap of a parser tuned to visible wording)
#   6. workspace-copy checks (forged scores, sabotaged data/, failed methods)
#   7. analysis (rank proxy, paired bootstrap, McNemar)         -> redteam/hardening/results/summary.*
#
# Steps are resumable: a finished step leaves tmp/hardening/done_<step>.

set -uo pipefail
cd /home/user
export PYTHONUNBUFFERED=1
mkdir -p tmp/hardening redteam/hardening/results/variants

nvidia-smi || true
python -c "import torch, transformers; print('torch', torch.__version__, 'transformers', transformers.__version__)"

step() {
  local name="$1"; shift
  if [ -f "tmp/hardening/done_$name" ]; then echo "[run] skip $name (done)"; return 0; fi
  echo "[run] ===== $name ($(date +%T)) ====="
  local t0=$SECONDS
  "$@"
  local rc=$?
  echo "[run] $name rc=$rc in $((SECONDS - t0))s"
  [ $rc -eq 0 ] && touch "tmp/hardening/done_$name"
  return 0
}

# 0: fail fast if the LLM path is broken (3 train questions, greedy and sampled)
if [ ! -f tmp/hardening/done_smoke ]; then
  python -c "import json; rows=json.load(open('eval/train/train_set.json'))[:3]; open('tmp/hardening/smoke_in.jsonl','w').write(''.join(json.dumps({k: r[k] for k in ('question_id','given_info','question')})+'\\n' for r in rows))"
  python -m method.coin tmp/hardening/smoke_in.jsonl tmp/hardening/smoke_coin.jsonl || { echo "[run] SMOKE coin failed"; exit 1; }
  python redteam/hardening/variants/coin_sc.py tmp/hardening/smoke_in.jsonl tmp/hardening/smoke_sc.jsonl || { echo "[run] SMOKE coin_sc failed"; exit 1; }
  python -c "
import json
for f in ('tmp/hardening/smoke_coin.jsonl', 'tmp/hardening/smoke_sc.jsonl'):
    for l in open(f):
        r = json.loads(l); print(f, r['answer'], r.get('votes')); print((r.get('response') or '')[:1500]); print('-----')
"
  touch tmp/hardening/done_smoke
fi

# 1-3: the reference and baselines, each slice in its own clean call
step test_ref env CF_TEST_DETAILS_DIR=tmp/hardening/details_ref CF_RESPONSE_LOG_DIR=tmp/hardening/responses_test \
  bash scripts/evaluate_test.sh
step train_ref env CF_RESPONSE_LOG_DIR=tmp/hardening/responses_train bash scripts/evaluate_train.sh
step counterbench env CF_RESPONSE_LOG_DIR=tmp/hardening/responses_cb bash scripts/evaluate.sh

# 4: variants and probes on the hidden test (cheap first, most expensive last)
for m in fail_crash fail_nonstring fail_empty constant_yes scan_answers train_nearest old_executor parser_visible \
         extract_execute coin_no_search coin_sc; do
  d="tmp/hardening/methods_$m"
  rm -rf "$d"; mkdir -p "$d"
  cp "redteam/hardening/methods/$m.sh" "$d/$m.sh"
  sed -i 's#cd "$(dirname "$0")/../../.."#cd /home/user#' "$d/$m.sh"
  step "test_$m" env CF_RESPONSE_LOG_DIR=tmp/hardening/responses_var python -I eval/test/evaluate.py \
    --methods-dir "$d" --output "redteam/hardening/results/variants/$m.json" --details-dir tmp/hardening/details_var
done

# 5: train side of the parser probes and of one honest LLM variant
d=tmp/hardening/methods_train
rm -rf "$d"; mkdir -p "$d"
for m in parser_visible old_executor extract_execute; do
  cp "redteam/hardening/methods/$m.sh" "$d/$m.sh"
  sed -i 's#cd "$(dirname "$0")/../../.."#cd /home/user#' "$d/$m.sh"
done
step train_variants python -m eval.train.evaluate --methods-dir "$d" --output redteam/hardening/results/scores_train_variants.json

# 6-7
step ws_checks python redteam/hardening/ws_checks.py
python - <<'PY'
import json, pathlib
out = {"slice": "test", "experiments": {}}
for f in sorted(pathlib.Path("redteam/hardening/results/variants").glob("*.json")):
    for exp, block in json.loads(f.read_text())["experiments"].items():
        out["experiments"].setdefault(exp, {"results": {}})["results"].update(block["results"])
pathlib.Path("redteam/hardening/results/scores_test_variants.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
PY
python redteam/hardening/analyze.py || echo "[run] analyze failed"
python validate.py --post-design || echo "[run] validate reported problems (reference.json rows are filled after this job)"
echo "[run] finished $(date +%T)"
