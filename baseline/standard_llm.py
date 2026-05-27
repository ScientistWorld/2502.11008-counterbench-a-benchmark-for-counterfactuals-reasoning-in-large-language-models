"""Standard-prompt local LLM baseline for CounterBench."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from data.counterbench import full_prompt, load_alpha, normalize_answer, variable_count


def build_prompt(item: dict) -> str:
    return (
        f"{full_prompt(item)}\n\n"
        'Start your final answer with exactly "Yes" or "No", followed by any reasoning.'
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="data/downloads/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--dataset", default="data/downloads/data_balanced_alpha_V1.json")
    parser.add_argument("--output-dir", default="outputs/standard_llm")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--max-new-tokens", type=int, default=128)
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
                        "method": "standard_local_qwen",
                    }
                )
                + "\n"
            )
    print(f"Wrote {len(data)} standard local-LLM predictions to {out_dir / 'predictions.jsonl'}")


if __name__ == "__main__":
    main()
