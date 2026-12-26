---
name: plan-backsolver
description: Work backward from a revenue goal to the deals, opportunities, leads, spend, sales capacity and dates it requires, with worst, base and best cases. Use when setting a quarterly or annual target, when asked "can we hit this number", "how much pipeline do we need" or "how much budget do we need". Shows which inputs are assumptions.
---

# Plan Backsolver

## Purpose

Find out whether a goal can be reached before anyone builds a plan around it. Most plans that fail break in one of three places: the budget, the sales team's time, or the calendar.

## Inputs

A JSON file. Copy `examples/data/plan.json`. Each rate needs a low, base and high value and a `source`. Write "assumption" where there is no evidence. The gate names those in its result.

If a rate is missing, ask for the last four quarters. If none exist, use a range the user agrees to and label it an assumption.

## Method

1. Run the gate:
   `python3 -I "${CLAUDE_SKILL_DIR}/scripts/backsolve.py" <plan.json>`
2. Read the breaks first. If more than one appears, start with the one money cannot fix, usually time or capacity.
3. Look at worst against best. If the budget fits only the best case, the goal is a hope.
4. Offer three ways to close the gap: lower the goal, raise the weakest rate, or change the date. Give the size of change each would need, and rerun the gate for each. Never estimate it by eye.
5. Name the one assumption that matters most and the cheapest way to replace it with a fact.

## Output format

```
ANSWER: the plan <closes | does not close>, because <break>
CASES: table as printed
WAYS TO CLOSE IT: three options, each rerun
WEAKEST INPUT: <assumption>, and how to test it by <date>
```

## Worked example (fictional data, real output)

In `examples/outputs/plan-backsolver.txt`, the budget covers the base case with room to spare. The plan still fails: it needs 167 opportunities and five reps can work 150. More ad spend would make that worse.

## Rules

- The worst case stacks every bad value together. It is a stress test, not a likely outcome.
- The model counts new pipeline only. Subtract revenue expected from open deals and renewals first, and say you did.
- Never quote the base case alone.

## Before you answer

- Did you show all three cases?
- Is every assumption named?
- Was each fix rerun through the gate?

## Use something else when

The plan is already running and the question is one channel: `budget-referee`. You need to choose between tests: `kill-date-keeper`.
