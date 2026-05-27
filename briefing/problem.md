# Problem Definition

## Research Question

Can a language-model-based system answer deterministic counterfactual questions from explicitly stated causal rules, without relying on world knowledge or memorized associations?

The task input is a short hypothetical world containing Boolean causal relations among nonsensical variables, optional observations, and a counterfactual query. The output is a binary `yes` or `no` answer indicating whether the target event occurs under the stated hypothetical intervention.

## Why It Matters

Counterfactual reasoning is central to causal decision-making, but many language models struggle when the problem requires following formal causal structure rather than surface plausibility. A good benchmark isolates that ability with unfamiliar names and deterministic rules.

## Success Criteria

A successful system should answer balanced `yes`/`no` counterfactual questions substantially above random chance across basic, conditional, joint, and nested query types, while covering the full benchmark rather than abstaining on hard cases.
