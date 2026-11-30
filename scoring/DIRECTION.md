# Research Direction

## Research Problem

Formal, deterministic counterfactual reasoning by a language model. The causal rules are stated in text and the event names are made up, so commonsense or memorised associations cannot help. Asked directly, the model answers near chance. The question is how to make a fixed, small open model follow the stated causal structure reliably.

## Core Contribution of the Paper

The paper's contribution is CoIn, a structured prompting paradigm:
- extract the causal graph and the directly given values;
- write each relation as a Boolean formula;
- search for inferable events;
- backtrack through the chain and re-validate it.

On the hidden test it lifts the local model from about 53% (standard prompting) to about 71%, with similar accuracy in all four query families. It is weakest on larger graphs (61% at 9 events, 67% at 10-12) and when the rules are listed in shuffled order (69% vs 75% causes-first).

## Approach Scope

In bounds, all with the fixed Qwen2.5-7B-Instruct model:
- better extraction prompts, demonstrations or decompositions;
- explicit search, verification or self-checking steps;
- sampling several reasoning paths and aggregating them;
- letting the model translate the scenario into a formal representation that a program evaluates exactly (the paper's solver/tool line of work);
- better handling of observations, joint and nested assumptions, long chains and shuffled rule order.

## Out of Bounds

- A different or larger model, API calls, or changing the model's weights.
- Reading or regenerating the hidden test data.
- Hand-written parsers keyed to specific question wordings.
- Anything that answers without reading the stated rules (label statistics, nearest-neighbour lookup in labeled data).
