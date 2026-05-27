"""CoIn prompt runner for local instruction models.

The original paper used closed API LLMs.  This runner preserves the CoIn
prompting protocol with temperature 0 for an offline HuggingFace model.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from data.counterbench import full_prompt, load_alpha, normalize_answer, variable_count


COIN_INSTRUCTION = """Step 1) Extract the causal graph: Identify the causal graph that depicts the relationships in the scenario. The diagram should simply consist of edges denoted in "var1 -> var2" format, separated by commas. If you get V1 -> Not V2 for example, replace it with V1 -> V2.

Step 2) Gather all relevant data: Collect all directly given information into a given values set. 1 means observed/occurs. 0 means explicitly not observed/not occurring. Do not infer variable values yet. Then describe how variables influence another variable using AND, OR, and NOT.

Step 3) Adopt this algorithm to get the result: infer the target by searching through intermediate variables step by step. If a value cannot be inferred directly, backtrack to its parents and try a promising unresolved variable. Reassess each intermediate calculation before using it.

Step 4) Conclude the final answer from the inferred target value. There is an identifiable answer. Start the final line with exactly "Yes" or "No".
"""


FEW_SHOT = """Question: We know that Nuv causes Splee, Blen and Druk, not Druk causes Plog, Plog causes Skrim, Skrim or Druk causes Zimb, Zimb causes Yurd, and Yurd causes Wrox. Would Wrox occur if not Nuv and not Splee?
Answer: Step 1) Nuv -> Splee, Nuv -> Blen, Nuv -> Druk, Druk -> Plog, Plog -> Skrim, Skrim -> Zimb, Druk -> Zimb, Zimb -> Yurd, Yurd -> Wrox.
Step 2) Given values: Nuv=0, Splee=0. Relations: Splee=Nuv, Blen=Nuv, Druk=Nuv, Plog=NOT Druk, Skrim=Plog, Zimb=Skrim OR Druk, Yurd=Zimb, Wrox=Yurd.
Step 3) Infer: Druk=0, Plog=1, Skrim=1, Zimb=1 OR 0 = 1, Yurd=1, Wrox=1.
Step 4) Yes.
"""


def build_prompt(item: dict) -> str:
    return f"{COIN_INSTRUCTION}\n{FEW_SHOT}\nQuestion: {full_prompt(item)}\nAnswer:"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="data/downloads/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--dataset", default="data/downloads/data_balanced_alpha_V1.json")
    parser.add_argument("--output-dir", default="outputs/coin_llm")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--max-new-tokens", type=int, default=256)
    args = parser.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        local_files_only=True,
        torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
        device_map="auto",
    )
    data = load_alpha(Path(args.dataset))[: args.limit]
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "predictions.jsonl").open("w") as f:
        for item in data:
            messages = [{"role": "user", "content": build_prompt(item)}]
            text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            inputs = tok(text, return_tensors="pt").to(model.device)
            with torch.no_grad():
                gen = model.generate(
                    **inputs,
                    do_sample=False,
                    temperature=None,
                    top_p=None,
                    max_new_tokens=args.max_new_tokens,
                    pad_token_id=tok.eos_token_id,
                )
            response = tok.decode(gen[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True)
            pred = normalize_answer(response)
            f.write(
                json.dumps(
                    {
                        "question_id": item["question_id"],
                        "type": item["type"],
                        "difficulty": variable_count(item),
                        "gold": item["answer"],
                        "prediction": pred,
                        "response": response,
                        "prompt": full_prompt(item),
                        "method": "coin_local_qwen",
                    }
                )
                + "\n"
            )
    print(f"Wrote {len(data)} local-LLM predictions to {out_dir / 'predictions.jsonl'}")


if __name__ == "__main__":
    main()

