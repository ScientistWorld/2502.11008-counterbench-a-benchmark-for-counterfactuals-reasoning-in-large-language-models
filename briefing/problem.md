# Problem Definition

## Research Question

Can a system built around a language model answer **deterministic counterfactual questions** from causal rules stated in text, using only those rules and no world knowledge?

Each question describes a small, closed, hypothetical world. Events have made-up names (e.g. "Ziklo", "Quoothe"), so prior knowledge is no help. Each non-root event is a Boolean function (`AND`, `OR`, `NOT` and identity) of other events. The rules are stated in natural language. The question then fixes some events hypothetically, sometimes also states an observed fact, and asks whether a target event would occur. The answer is `yes` or `no` and is fully determined by the stated rules.

There are four query families, as in CounterBench (the paper's benchmark):

| family | what is asked |
|---|---|
| basic | one hypothetical change ("Would Y occur if not X instead of X?") |
| conditional | a hypothetical change plus an observed event whose value has to be taken into account |
| joint | two hypothetical changes made at the same time |
| nested | a hypothetical change made under a prior assumption |

Causal graphs have 5 to 12 events. The rules are listed either from causes to effects or in a shuffled order.

## Why It Matters

Counterfactual reasoning ("what would have happened if ...") is the top rung of causal reasoning. The paper shows that most language models answer such questions at near-chance accuracy when the questions cannot be answered from common sense. A system that reliably follows formal causal structure stated in text is a prerequisite for trustworthy causal decision support.

## Inputs and Outputs

A method is a program `scripts/methods/<name>.sh <input.jsonl> <output.jsonl>`.
- Each input row is `{"question_id", "given_info", "question"}`: the scenario with its rules and any observation, then the question.
- Each output row is `{"question_id", "answer": "yes" | "no"}`. Extra fields are ignored.

## Data Available to a Method Developer

- `eval/train/train_set.json`: 416 labeled questions (all four families, 5-12 events, causal and shuffled order, balanced answers), worded with a public phrasing pool.
- `data/downloads/data_balanced_alpha_V1.json` and `meta_model_alpha_V1.json`: the paper's released CounterBench alpha set (1,000 labeled questions, 5-9 events, rules in causal order).
- `data/downloads/Qwen2.5-7B-Instruct/`: the local language model that methods use.

The ranked test is a hidden set of 832 questions with the same structure. They are worded with phrasings and event names that appear nowhere in the workspace, so a method must read the rules as written rather than match known templates.

## Success Criteria

A good system answers balanced yes/no counterfactual questions far above chance (50%):
- in every query family;
- on larger graphs as well as small ones;
- whether or not the rules are listed in causal order;
- on wordings it has not seen.
