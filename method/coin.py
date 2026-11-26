"""CoIn (Counterfactual Inference) prompting on a local LLM -- the paper's method.

Reconstructed from the paper (Section 4, Algorithm 1, Appendix A.1 / Figure 5):
  * Phase 1, counterfactual information extraction: the model relabels events
    (X, V1.., Y), writes the causal graph as "var1 -> var2" edges, collects only
    the directly given values (observed / hypothetical), and writes each event's
    relation with AND / OR / NOT.
  * Phase 2, counterfactual reasoning algorithm: the model searches over
    events ("Trying a promising first operation ... cannot be inferred
    directly"), adds every inferable value to the known set, keeps exploring
    until the target is found ("found it!"), then backtracks through the chain
    and re-validates each intermediate step before concluding.
The paper's Figure 5 demonstration (the Ziklo/Lumbo question with its search
and backtracking trace) is given as an in-context example, followed by the
target question with the same step instructions. Decoding is greedy
(temperature 0), as in the paper.

Usage: python -m method.coin <input.jsonl> <output.jsonl>
"""

from __future__ import annotations

import re
import sys

from baseline.llm_runner import ChatLLM, coin_flip, log_responses, read_rows, write_rows

MAX_NEW_TOKENS = 1536

DEMO_QUESTION = (
    "Imagine a self-contained, hypothetical world with only the following conditions, and without any "
    "unmentioned factors or causal relationships: Ziklo has a direct effect on not Blaf, Blaf has a direct "
    "effect on Trune, Trune has a direct effect on not Vork, Vork or Trune has a direct effect on Sline, "
    "Sline has a direct effect on Frim, not Frim and Trune has a direct effect on Qado, and Qado has a direct "
    "effect on Lumbo. We know that Ziklo causes not Blaf, Blaf causes Trune, Trune causes not Vork, Vork or "
    "Trune causes Sline, Sline causes Frim, not Frim and Trune causes Qado, and Qado causes Lumbo. Would "
    "Lumbo occur if not Ziklo instead of Ziklo?"
)

DEMO_STEPS = (
    "Step 1. Extract the causal graph: Identify the causal graph that depicts the relationships in the "
    "scenario. Let X = Ziklo; V1 = Blaf; V2 = Trune; V3 = Vork; V4 = Sline; V5 = Frim; V6 = Qado; Y = Lumbo. "
    "The diagram should simply consist of edges denoted in \"var1 -> var2\" format, separated by commas. If "
    "you get V1 -> Not V2 for example, you need to replace into V1 -> V2.\n"
    "Step 2. Collect the information: Collect all the directly given information into given values set. 1 "
    "means given observed in question or observed. 0 means given not in question. Do not assume or infer "
    "other variables values by relations. Then, describe relations about how multiple variables influence "
    "another variable; it can result in AND, OR, or NOT.\n"
    "Step 3. Infer the Y by information step by step.\n"
    "Step 4. Based on the result from the Step3, derive the final answer. There is an identifiable answer."
)

DEMO_ANSWER = """Step 1) Extract the causal graph: Identify the causal graph that depicts the relationships in the scenario. Let X = Ziklo; V1 = Blaf; V2 = Trune; V3 = Vork; V4 = Sline; V5 = Frim; V6 = Qado; Y = Lumbo. The causal graph is X->V1, V1->V2, V2->V3, V2->V4, V3->V4, V4->V5, V5->V6, V2->V6, V6->Y.
Step 2) Collect the information: All given values: X = 0 (not X); Relations: V1: NOT X, V2: V1, V3: NOT V2, V4: V2 OR V3, V5: V4, V6: V2 AND NOT V5, Y: V6.
Step 3) Trying a promising first operation:
1. Y = V6 = 0 or 1 (cannot be inferred directly)
Trying another promising first operation:
2. V1 = NOT X = 1
- Y = V6 = 0 or 1 (cannot be inferred directly)
-- V6 = V2 AND NOT V5 = 0 or 1 (cannot be inferred directly)
--- V5 = V4 = 0 or 1 (cannot be inferred directly)
- V2 = V1 = 1
-- V5 = V4 = 0 or 1 (cannot be inferred directly)
-- V3 = NOT V2 = 0
--- Y = V6 = 0 or 1 (cannot be inferred directly)
--- V4 = V3 OR V2 = 1
---- V5 = V4 = 1
----- V6 = V2 AND NOT V5 = 0
------ Y = V6 = 0 found it!
Backtracking the solution:
Step 3a: V1 = NOT X = 1
Step 3b: V2 = V1 = 1
Step 3c: V3 = NOT V2 = 0
Step 3d: V4 = V3 OR V2 = 1
Step 3e: V5 = V4 = 1
Step 3f: V6 = V2 AND NOT V5 = 0
Step 3g: Y = V6 = 0
Step 4) Since the result for the Y is 0, the overall answer to the question is no."""

TARGET_STEPS = (
    "Step 1) Extract the causal graph: Identify the causal graph that depicts the relationships in the "
    "scenario. The diagram should simply consist of edges denoted in \"var1 -> var2\" format, separated by "
    "commas. If you get V1 -> Not V2 for example, you need to replace into V1 -> V2.\n"
    "Step 2) Gather all relevant data: Collect the information: Collect all the directly given information "
    "into given values set. 1 means given observed in question or observed. 0 means given not in question. "
    "Do not assume or infer other variables values by relations. Then, describe relations about how multiple "
    "variables influence another variable.\n"
    "Step 3) Adopt the following algorithm to get the result: Infer the Y by information step by step.\n"
    "Step 4) Conclude the final answer: Based on the result from the Step3, derive the final answer. There is "
    "an identifiable answer. Answer step by step."
)


def question_text(row: dict) -> str:
    return f"{row['given_info'].strip()} {row['question'].strip()}"


def build_chat(row: dict, demo_answer: str = DEMO_ANSWER, target_steps: str = TARGET_STEPS) -> list[dict]:
    return [
        {"role": "user", "content": f"{DEMO_QUESTION}\n{DEMO_STEPS}"},
        {"role": "assistant", "content": demo_answer},
        {"role": "user", "content": f"{question_text(row)}\n{target_steps}"},
    ]


def extract_answer(response: str) -> str | None:
    """Read the final answer from a CoIn response (Step 4), else from the target value."""
    text = response.lower().replace("*", "")
    m = re.findall(r"answer to the question is\s*:?\s*\"?(yes|no)\b", text)
    if m:
        return m[-1]
    step4 = text.rfind("step 4")
    if step4 >= 0:
        m = re.findall(r"\b(yes|no)\b", text[step4:])
        if m:
            return m[-1]
        m = re.findall(r"result for (?:the )?y is\s*(0|1)\b", text[step4:])
        if m:
            return "yes" if m[-1] == "1" else "no"
    m = re.findall(r"\by\s*=\s*(?:[a-z0-9 ]+=\s*)?(0|1)\b(?!\s*or)", text)
    if m:
        return "yes" if m[-1] == "1" else "no"
    return None


def answer_rows(rows: list[dict], responses: list[str], method: str) -> list[dict]:
    out = []
    for row, resp in zip(rows, responses):
        ans = extract_answer(resp)
        out.append({"question_id": row["question_id"], "answer": ans or coin_flip(row["question_id"]),
                    "extracted": ans is not None, "response": resp})
    log_responses(method, out)
    return out


def main() -> None:
    inp, outp = sys.argv[1], sys.argv[2]
    rows = read_rows(inp)
    llm = ChatLLM()
    responses = llm.generate([build_chat(r) for r in rows], MAX_NEW_TOKENS)
    write_rows(outp, answer_rows(rows, responses, "coin"))


if __name__ == "__main__":
    main()
