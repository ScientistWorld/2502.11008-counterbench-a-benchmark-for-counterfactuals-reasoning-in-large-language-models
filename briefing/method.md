# Paper's Method

## Key Contribution

The paper introduces CounterBench, a benchmark of deterministic counterfactual questions with nonsense event names, and CoIn (Counterfactual Inference), a prompting paradigm for LLMs.

## Approach (CoIn)

CoIn is a single prompt with one in-context demonstration (the paper's Figure 5), decoded greedily (temperature 0). It has two phases:

1. **Counterfactual information extraction.**
   - Relabel the events (X, V1, ..., Y).
   - Write the causal graph as `var1 -> var2` edges.
   - Collect only the directly given values: hypothetical or observed, 1 = occurs, 0 = does not.
   - Write each event's relation with `AND` / `OR` / `NOT`.
2. **Counterfactual reasoning algorithm** (the paper's Algorithm 1).
   - Repeatedly pick an event and try to infer it from the known values ("cannot be inferred directly" means move on to another event).
   - Add every inferred value to the known set, until the target Y is found ("found it!").
   - Then backtrack through the chain and re-validate every intermediate step ("Backtracking the solution: Step 3a ...").
   - Finally conclude yes or no from Y's value.

The paper scores responses as Yes, No or Incomprehensible.

## This Reproduction

- `method/coin.py` (registered as `scripts/methods/coin.sh`) runs the CoIn prompt on a local open model, Qwen2.5-7B-Instruct, with greedy decoding.
  - It uses the paper's Figure 5 demonstration verbatim and the paper's step instructions for the target question.
  - The answer reader follows the paper's Yes / No / Incomprehensible protocol: the explicit final answer, else Y's value, else the response's concluding statement about the asked event.
  - An unreadable response gets a deterministic coin flip.
- `baseline/standard_llm.py` (`standard`) is the paper's Standard strategy on the same model: answer directly, starting with "Yes" or "No".
- `baseline/random_baseline.py` (`random`) is a deterministic coin per question.

The paper's closed API models (GPT-4o mini etc.) are replaced by one local 7B model. The paper's procedure (prompt structure, demonstration, greedy decoding, answer classes) is unchanged.

## Main Claims

1. CoIn substantially improves LLM accuracy over standard prompting, CausalCoT and a solver baseline (GPT-4o mini: 50.0 → 80.6).
2. It improves all four query types.
3. Accuracy decreases as the causal graph grows (5 → 9 variables).
4. It generalises to CLADDER (not reproduced here).
