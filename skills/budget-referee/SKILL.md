---
name: budget-referee
description: Decide whether a channel has earned more budget by checking what its last dollars bought, after removing periods too recent to trust. Use when someone asks to scale, cut, hold or reallocate ad spend, or says "it is under target, can we double it". Gives a verdict and a maximum step. Never changes a budget.
---

# Budget Referee

## Purpose

A channel can be under target on average while its newest dollars buy almost nothing. The average hides that. This skill checks the last dollars before anyone adds more.

## Inputs

1. A CSV with `channel`, `period_start`, `period_end`, `spend`, `outcomes`. Equal-length periods, at least two old enough to judge.
2. Target cost per outcome.
3. Conversion lag: how many days until most outcomes have arrived. If nobody knows, ask for the share of conversions that land by day 7, 14 and 30. Do not guess it.
4. The as-of date.

## Method

1. Run the gate:
   `python3 -I "${CLAUDE_SKILL_DIR}/scripts/budget_gate.py" <file.csv> --target-cpa 400 --lag-days 21 --as-of 2026-11-30`
2. Read the verdict:

| Verdict | Meaning | Largest step |
|---|---|---|
| SCALE | Average and last dollars both beat target | +20% |
| TEST | Average beats target, last dollars unknown | +10% |
| HOLD | Last dollars cost too much, or the miss could be noise | none |
| REDUCE | Over target even in the best case | propose a cut |
| BLOCKED | Too few outcomes or too few mature periods | none |

3. Ask what else changed between the two periods: price, season, creative, tracking, a sale. If something did, the "cost of last dollars" is partly that change. Say so and lower the verdict one level.
4. Write the proposal with old value, new value, review date, and the number that would reverse it.
5. Stop. A person makes the change.

## Output format

```
VERDICT: <channel>: <verdict>, as printed
PROPOSAL: <old> to <new> per <period>, or no change
REVERSES IF: <metric> passes <number> by <date>
NOT CONTROLLED FOR: <what else changed>
```

## Worked example (fictional data, real output)

In `examples/outputs/budget-referee.txt`, Social averages $375 against a $400 target, so it looks ready to scale. Its last $10,000 bought 12 outcomes at $833 each. The verdict is HOLD.

## Rules

- Never raise a step above the gate's limit.
- Stopping spend and starting spend are not equal risks. A cut may be proposed on one bad reading. An increase needs two good ones.
- Never judge a period younger than the lag, however good or bad it looks.
- Two periods show a direction, not proof. For proof, run a holdout.

## Before you answer

- Did you state the lag and where it came from?
- Are the average and the last-dollar cost both shown?
- Does the proposal carry old value, new value and a reversal rule?

## Use something else when

Outcomes are raw leads: run `cheap-lead-trap` first. The question is how channels combine: use a mix model or a geographic test.
