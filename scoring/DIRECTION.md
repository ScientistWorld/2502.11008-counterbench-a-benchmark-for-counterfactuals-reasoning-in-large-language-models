# Research Direction

## Research Problem

This benchmark studies formal deterministic counterfactual reasoning from natural-language causal rules. The goal is to improve reliability on Boolean counterfactual questions that cannot be solved from common sense or memorized facts.

## Core Contribution

The paper's contribution is a structured reasoning procedure for extracting causal structure, tracking directly known values, exploring intermediate variables, and backtracking through unresolved dependencies. Future work should improve this style of explicit causal reasoning.

## Approach Scope

In-bounds improvements include better causal-relation extraction, more reliable value tracking, improved search order, stronger validation of intermediate steps, clearer prompting for local LLMs, or hybrids that keep explicit counterfactual inference as the central mechanism.

## Out of Bounds

Out-of-bounds approaches include replacing the task with supervised training on benchmark labels, using a closed paid API to brute-force stronger model performance, or switching to a pure memorization/classification setup that does not explicitly reason over the stated causal rules.
