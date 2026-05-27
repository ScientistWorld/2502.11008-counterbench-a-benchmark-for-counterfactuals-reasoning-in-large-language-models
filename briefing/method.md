# Paper's Method

## Key Contribution

The paper introduces CounterBench, a deterministic counterfactual reasoning benchmark, and CoIn, a structured reasoning paradigm for language models.

## Approach

CoIn asks the model to first extract the causal graph, then collect only directly given observed or intervened values. It converts the textual rules into Boolean relations using `AND`, `OR`, and `NOT`, searches through intermediate variables, backtracks when a target cannot be inferred directly, validates the inferred chain, and finally emits a binary answer.

This reproduction implements that CoIn computation directly in `method/coin_executor.py` and also includes `method/coin_llm.py`, an offline local-model prompt runner using the paper's CoIn prompt structure.

## Main Claims

The central claim is that structured counterfactual search and backtracking substantially improves answer accuracy over standard prompting, CausalCoT, and a solver-style baseline on CounterBench. Secondary claims include consistent gains across query types and graceful degradation as causal graphs become larger.
