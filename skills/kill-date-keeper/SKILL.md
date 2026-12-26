---
name: kill-date-keeper
description: Keep a ledger of tests, campaigns and side projects, and force a keep, stop or inconclusive decision on each by an agreed date. Use when starting a test, reviewing what is running, or when asked "what are we still doing and why", "did that test work" or "clean up our experiments". Catches quietly extended deadlines and success rules with no number.
---

# Kill Date Keeper

## Purpose

Tests rarely fail. They linger. This skill makes each bet state how it ends before it starts, then holds it to that.

## Inputs

A ledger CSV. Copy `examples/data/ledger.csv`. Columns: `id, owner, hypothesis, metric, success_rule, start, kill_date, original_kill_date, status, decision, decided_on`.

## Method

**Adding a bet**
1. Ask for owner, hypothesis, metric, success rule with a number, and kill date. One batch, no more.
2. Set `original_kill_date` equal to `kill_date`. It never changes again.
3. If the success rule has no number, do not add the bet. Offer a rule with one.

**Reviewing**
1. Run the gate:
   `python3 -I "${CLAUDE_SKILL_DIR}/scripts/test_ledger.py" <ledger.csv> --as-of <today>`
2. Take overdue bets first, most money or hours at stake on top.
3. For each, compare the result with the success rule exactly as written. Met: keep. Missed: stop. Not enough data: inconclusive, with the reason.
4. Extending is allowed once, in the open. The original date stays visible, and the reason goes in the notes you report.
5. Write the proposed ledger changes to a new file and show them. The owner decides.

## Output format

```
DECIDE NOW: <id>, days late, result against rule, proposed call
MISSING AN ENDING: <id>, what it lacks
MOVED DEADLINES: <id>, original and current date
FREED UP: hours or budget released if the proposals are accepted
```

## Rules

- "Learned a lot" is not a decision. The options are keep, stop and inconclusive.
- Never rewrite a success rule after seeing the result.
- Inconclusive is an honest answer. Say what sample would have settled it.
- Never edit the original ledger without approval.

## Before you answer

- Did each overdue bet get one proposed call?
- Was each result judged against the rule as first written?
- Are moved deadlines shown with both dates?

## Use something else when

The test needs designing, with a sample size: use an experiment brief first, then log it here.
