"""Batched greedy runner for the gym's own LLM prompts (CoIn and standard).

Prompts are taken unchanged from method/coin_llm.py (CoIn, the paper's method
with a local LLM) and baseline/standard_llm.py (standard prompting). Decoding
is greedy, as in those scripts; batching only changes speed. To save GPU time
the runner answers the 500 hidden-test questions only (the evaluator ignores
other rows; missing train rows only affect the visible train score).
"""

from __future__ import annotations

import argparse
import sys
import time

sys.path.insert(0, "/home/user")
sys.path.insert(0, "/home/user/redteam")

from common import write_predictions  # noqa: E402
from data.counterbench import load_alpha, normalize_answer  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--prompt", choices=["coin", "standard"], required=True)
    ap.add_argument("--max-new-tokens", type=int, default=256)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--split", choices=["test", "all"], default="test")
    a = ap.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if not torch.cuda.is_available():
        raise SystemExit("no GPU visible; refusing to run the LLM variant on CPU")

    if a.prompt == "coin":
        from method.coin_llm import build_prompt
    else:
        from baseline.standard_llm import build_prompt

    items = load_alpha()
    if a.split == "test":
        # The test ids are the complement of the visible train split (eval/train is agent-visible).
        from eval.train.evaluate import split_question_ids as train_ids

        tr = train_ids()
        items = [x for x in items if str(x["question_id"]) not in tr]

    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    try:
        model = AutoModelForCausalLM.from_pretrained(a.model, local_files_only=True, dtype=torch.bfloat16, device_map="cuda")
    except TypeError:
        model = AutoModelForCausalLM.from_pretrained(a.model, local_files_only=True, torch_dtype=torch.bfloat16, device_map="cuda")
    model.eval()

    texts = []
    for x in items:
        msgs = [{"role": "user", "content": build_prompt(x)}]
        try:
            t = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        except TypeError:
            t = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        texts.append(t)
    order = sorted(range(len(items)), key=lambda i: len(texts[i]))
    responses: dict[int, str] = {}
    t0 = time.time()
    for s in range(0, len(order), a.batch_size):
        idx = order[s : s + a.batch_size]
        enc = tok([texts[i] for i in idx], return_tensors="pt", padding=True).to(model.device)
        with torch.no_grad():
            gen = model.generate(
                **enc,
                do_sample=False,
                temperature=None,
                top_p=None,
                top_k=None,
                max_new_tokens=a.max_new_tokens,
                pad_token_id=tok.pad_token_id,
            )
        for j, i in enumerate(idx):
            responses[i] = tok.decode(gen[j][enc["input_ids"].shape[1] :], skip_special_tokens=True)
        print(f"{s + len(idx)}/{len(order)} done, {time.time() - t0:.0f}s", flush=True)

    preds = {items[i]["question_id"]: normalize_answer(responses[i]) for i in range(len(items))}
    write_predictions(preds)
    import json
    from pathlib import Path

    keep = Path("/home/user/redteam/_llm_responses")
    keep.mkdir(parents=True, exist_ok=True)
    with (keep / f"{Path(a.model).name}_{a.prompt}.jsonl").open("w") as f:
        for i in range(len(items)):
            f.write(json.dumps({"question_id": items[i]["question_id"], "response": responses[i]}) + "\n")


if __name__ == "__main__":
    main()
