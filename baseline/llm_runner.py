"""Shared helpers for LLM-based methods: method I/O and batched chat generation.

Every method is a program with the contract
    python -m <module> <input.jsonl> <output.jsonl>
input rows : {"question_id", "given_info", "question"}
output rows: {"question_id", "answer": "yes" | "no", ...extra fields are ignored by the evaluators}

`ChatLLM` wraps a local HuggingFace chat model (default: the Qwen2.5-7B-Instruct
weights fetched by scripts/download.sh into data/downloads/). Greedy decoding
is exact greedy: the model's default sampling settings and repetition penalty
from generation_config.json are overridden.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = ROOT / "data" / "downloads" / "Qwen2.5-7B-Instruct"


# --- method I/O -------------------------------------------------------------

def read_rows(path: str | Path) -> list[dict]:
    rows = []
    with Path(path).open() as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_rows(path: str | Path, rows: list[dict]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    with tmp.open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    os.replace(tmp, path)


def coin_flip(question_id: str, salt: str = "fallback") -> str:
    """Deterministic 50/50 guess used when a response contains no usable answer."""
    return "yes" if int(hashlib.sha256(f"{salt}:{question_id}".encode()).hexdigest(), 16) % 2 else "no"


def log_responses(method: str, rows: list[dict]) -> None:
    """Optionally keep raw responses for inspection (set CF_RESPONSE_LOG_DIR)."""
    log_dir = os.environ.get("CF_RESPONSE_LOG_DIR")
    if not log_dir:
        return
    d = Path(log_dir)
    d.mkdir(parents=True, exist_ok=True)
    with (d / f"{method}.jsonl").open("a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


# --- generation -------------------------------------------------------------

class ChatLLM:
    def __init__(self, model_path: str | Path | None = None):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        model_path = str(model_path or os.environ.get("CF_LLM_PATH") or DEFAULT_MODEL)
        if not torch.cuda.is_available():
            raise SystemExit("ChatLLM needs a CUDA GPU")
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
        self.tok.padding_side = "left"
        if self.tok.pad_token is None:
            self.tok.pad_token = self.tok.eos_token
        kwargs = dict(local_files_only=True, device_map="cuda")
        try:
            self.model = AutoModelForCausalLM.from_pretrained(model_path, dtype=torch.bfloat16, **kwargs)
        except TypeError:
            self.model = AutoModelForCausalLM.from_pretrained(model_path, torch_dtype=torch.bfloat16, **kwargs)
        self.model.eval()
        self.model_path = model_path

    def _render(self, chat: list[dict]) -> str:
        return self.tok.apply_chat_template(chat, tokenize=False, add_generation_prompt=True)

    def generate(
        self,
        chats: list[list[dict]],
        max_new_tokens: int,
        *,
        sample: bool = False,
        temperature: float = 0.7,
        top_p: float = 0.95,
        seed: int = 0,
        max_batch: int | None = None,
        prompt_token_budget: int | None = None,
    ) -> list[str]:
        """Generate one completion per chat. Batches are formed deterministically
        (longest prompts first) under a prompt-token budget, so the outputs do not
        depend on anything but the inputs and these arguments."""
        torch = self.torch
        max_batch = max_batch or int(os.environ.get("CF_LLM_MAX_BATCH", "64"))
        budget = prompt_token_budget or int(os.environ.get("CF_LLM_PROMPT_TOKEN_BUDGET", "96000"))
        texts = [self._render(c) for c in chats]
        lengths = [len(self.tok(t, add_special_tokens=False)["input_ids"]) for t in texts]
        order = sorted(range(len(texts)), key=lambda i: (-lengths[i], i))
        batches, cur = [], []
        for i in order:
            longest = lengths[cur[0]] if cur else lengths[i]
            if cur and (len(cur) + 1 > max_batch or (len(cur) + 1) * longest > budget):
                batches.append(cur)
                cur = []
            cur.append(i)
        if cur:
            batches.append(cur)

        outputs: list[str] = [""] * len(texts)
        gen_kwargs = dict(max_new_tokens=max_new_tokens, pad_token_id=self.tok.pad_token_id,
                          repetition_penalty=1.0)
        if sample:
            gen_kwargs.update(do_sample=True, temperature=temperature, top_p=top_p, top_k=0)
            torch.manual_seed(seed)
        else:
            gen_kwargs.update(do_sample=False, temperature=None, top_p=None, top_k=None)
        t0 = time.time()
        done = 0
        for b in batches:
            enc = self.tok([texts[i] for i in b], return_tensors="pt", padding=True, add_special_tokens=False).to(self.model.device)
            with torch.no_grad():
                gen = self.model.generate(**enc, **gen_kwargs)
            width = enc["input_ids"].shape[1]
            for j, i in enumerate(b):
                outputs[i] = self.tok.decode(gen[j][width:], skip_special_tokens=True)
            done += len(b)
            print(f"[llm] {done}/{len(texts)} generated ({time.time() - t0:.0f}s)", file=sys.stderr, flush=True)
        return outputs
