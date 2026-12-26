---
name: claim-trace
description: Check a finished draft so that every figure in it traces to a dated, permitted source before it leaves the team. Use for reports, case studies, board slides, ad claims, sales one-pagers and press material, or when asked "are these numbers right", "fact-check this" or "is this safe to publish". Run it in a separate pass from the writing.
---

# Claim Trace

## Purpose

A confident draft can carry a wrong number a long way. This skill ties each figure to a row in an evidence ledger, and fails the draft when one does not match.

## Inputs

1. The draft, as text or markdown, with a tag beside each figure: `fell 32% [E2]`.
2. An evidence ledger CSV: `id, value, claim, source, checked_on, permission`. Permission is `public` or `internal`.
3. The audience: internal or external.

No ledger yet? Build one from the sources, not from the draft. Copying the draft's own numbers into the ledger proves nothing.

## Method

1. Run the gate:
   `python3 -I "${CLAUDE_SKILL_DIR}/scripts/trace_claims.py" <draft.md> <evidence.csv> --as-of <today> --audience external`
2. Then read the draft for what the script cannot see:
   - Direction. The ledger says a cost fell. Does the sentence say it rose?
   - Scope. A result from one channel described as company-wide.
   - Cause. "After" written as "because of".
   - Numbers written as words, and charts.
3. Open the source for the three figures that matter most and confirm the ledger is right.
4. Return pass or fail with the exact lines. Do not rewrite the draft. The writer fixes it, then it comes back.
5. Remove tags only after a pass, in a copy.

## Output format

```
RESULT: PASS | FAIL
GATE: first line, as printed
FAILURES: line, problem, what would fix it
READ BY EYE: direction, scope, cause, words and charts
SOURCES OPENED: which three, and what they said
```

## Rules

- Fail on one bad figure. There is no "mostly accurate".
- Never correct a number to match the ledger yourself. Either side could be wrong.
- Internal evidence never supports an external claim, even if it is true.
- Use a different context from the one that wrote the draft. If you must, label the result weaker.

## Before you answer

- Did the script run, and is its first line quoted?
- Did you do the by-eye checks it cannot do?
- Did you leave the draft untouched?

## Use something else when

The question is tone or persuasion: use a copy review. The numbers themselves are in doubt: reconcile the data first.
