# Experiment Overview

All three experiments score the same hidden test: 832 deterministic counterfactual questions, balanced yes/no. They are worded with phrasings and event names that appear nowhere outside the hidden test. Every number is an exact-answer accuracy recomputed by the evaluator from the method's yes/no answers.

## counterfactual_by_type (weight 0.5)

Establishes whether a system can answer counterfactual questions from stated rules at all, and whether it does so in every query family:
- basic: one hypothetical change;
- conditional: a hypothetical change plus an observed fact;
- joint: two simultaneous changes;
- nested: a change made under a prior assumption.

The paper's central comparison is overall accuracy against chance and against asking the model directly. `min_type_accuracy` is a constraint: gains in the overall number must not come from giving up a family.

## counterfactual_by_size (weight 0.3)

Establishes how accuracy holds up as the causal graph grows. It covers the paper's sizes (5-9 events) and a bucket of larger graphs (10-12 events) that goes beyond the paper, where the paper's own approach is weakest. `min_size_accuracy` is a constraint: the worst size bucket must not be neglected.

## rule_order (weight 0.2)

Establishes whether a system follows the causal structure rather than the order in which the text happens to list it. The same kinds of questions are given with the rules listed causes-first or in a random order. A system that only reads the text top to bottom does well on the first and not the second.
