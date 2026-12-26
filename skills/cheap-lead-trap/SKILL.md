---
name: cheap-lead-trap
description: Compare channels by what a qualified lead, opportunity or customer costs, and flag channels that only look good on cost per lead. Use when someone wants to move budget to the channel with the cheapest leads, when cost per lead fell but sales complains about quality, or when comparing lead forms, landing pages or channels. Needs lead and downstream counts by channel.
---

# Cheap Lead Trap

## Purpose

Cost per lead rewards the form that is easiest to fill in. This skill re-ranks channels by a stage that sales cares about, and shows where the two rankings disagree.

## Inputs

1. A CSV with `channel`, `spend`, `leads`, and at least one later stage such as `qualified`, `opportunities` or `won`.
2. The stage to judge by. Default: the furthest stage where most channels have at least 10. Say which you used.
3. The date window and what counts as "qualified". If two teams define it differently, stop and settle that first.

Leads and outcomes must come from the same group of leads. Counting this month's leads against this month's deals mixes two groups. Ask how the counts were joined.

## Method

1. Run the gate:
   `python3 -I "${CLAUDE_SKILL_DIR}/scripts/cost_per_outcome.py" <file.csv> --stage qualified`
2. If it prints BLOCKED, report the reasons and stop. A blank count is unknown, not zero.
3. Read the two rankings side by side. The gap between them is the finding.
4. Treat CONFIRMED traps as findings. Treat POSSIBLE traps as questions, and say how much more data would settle them.
5. For each trap, give two causes that could explain it and the check that separates them. Usual suspects: no screening questions, personal emails allowed, a prize that attracts the wrong people, or slow follow-up on that channel's leads.
6. Recommend one test. Do not recommend a full budget shift from this table alone. `budget-referee` decides size.

## Output format

```
FINDING: <channel> looks <cheap | expensive> on leads and is <the opposite> per <stage>
TABLE: as printed by the gate, with ranges
TRAPS: confirmed / possible
LIKELY CAUSE: two candidates, and the check for each
TEST: one change, metric, success rule, kill date
```

## Worked example (fictional data, real output)

In `examples/outputs/cheap-lead-trap.txt`, instant forms cost $30 a lead and forms with screening questions cost $75. Per qualified lead it flips: $375 against $250, and the ranges do not overlap. Ranking by cost per lead would have moved money to the worse form.

## Rules

- Always show the count beside the cost. A cost built on 4 deals is an anecdote.
- Never call a channel bad because of lead quality until follow-up speed has been checked.
- The range covers chance only. It does not cover bad tracking or a changed definition.

## Before you answer

- Do leads and outcomes come from the same group?
- Is the stage named, and its definition written down?
- Did you separate confirmed from possible?

## Use something else when

Platform and CRM totals disagree with each other: reconcile the data first. The question is how much to spend: `budget-referee`.
