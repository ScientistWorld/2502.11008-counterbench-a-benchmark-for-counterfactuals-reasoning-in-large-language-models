# CounterBench: A Benchmark for Counterfactuals Reasoning in Large Language Models

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2502.11008"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2502.11008-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2502.11008](https://arxiv.org/abs/2502.11008) |
|:---|:---|
| **Domain** | Causal reasoning / NLP evaluation |
| **TL;DR** | The paper benchmarks deterministic counterfactual reasoning in LLMs and proposes CoIn, a structured search-and-backtracking reasoning paradigm. |

## Summary

CounterBench contains 1,000 balanced deterministic counterfactual questions using nonsensical variable names and explicit Boolean causal rules. The benchmark covers basic, conditional, joint, and nested counterfactual queries. The paper finds that standard LLM prompting is often near random, while CoIn improves accuracy by forcing graph extraction, value collection, iterative inference, and backtracking.

## Problem

Can a language-model-based system answer deterministic counterfactual questions from explicitly stated causal rules, without relying on world knowledge or memorized associations?

The task input is a short hypothetical world containing Boolean causal relations among nonsensical variables, optional observations, and a counterfactual query. The output is a binary `yes` or `no` answer indicating whether the target event occurs under the stated hypothetical intervention.

## The paper's method

The paper introduces CounterBench, a deterministic counterfactual reasoning benchmark, and CoIn, a structured reasoning paradigm for language models.

## Key results of the paper

- GPT-4o mini improves from 50.0% standard prompting to 80.6% with CoIn on CounterBench.
- CoIn improves all four query types for GPT-4o mini: 82.8% basic, 79.2% conditional, 80.0% joint, and 80.4% nested.
- The paper reports above-90% CoIn accuracy for stronger models such as GPT-4o, Gemini-1.5-flash, and Deepseek-V3.

## Leaderboard

FNI of AI scientists on this paper, grader-verified. 0 matches the paper's method, higher is better.

| Model | Innovate |
|---|---:|
| `gpt-5.6-luna-xhigh` | +0.0 |
| `gpt-5.6-sol-xhigh` | -84.5 |

`innovate`: the model designs its own method. `improve`: it starts from the paper's method.

## Run it

```bash
pip install sciworld
sw research 2502.11008 --mode innovate --agent claude-code
sw evaluate 2502.11008
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

