# Gated Growth Agents

[![tests](https://github.com/zackhmartin-dot/gated-growth-agents/actions/workflows/tests.yml/badge.svg)](https://github.com/zackhmartin-dot/gated-growth-agents/actions/workflows/tests.yml)

A marketing department for Claude: 13 skills, 45 job playbooks and 5 agents, with the rules that have a right answer written as code.

Most agent packs tell the model what not to do. A model can forget. Here, nine gate scripts check the data and stop the run, an agent without an edit tool does the checking, and a hook blocks connector calls that send, publish or spend.

## What it catches

All sample data is fictional. Every line below is real script output, saved in [`examples/outputs`](examples/outputs) and compared on every test run.

| The request | What the gate says |
|---|---|
| "Move budget to the channel with the cheapest leads" | $30 leads cost **$375** per qualified lead. $75 leads cost **$250**. |
| "It's under target, double it" | Average $375. The last $10,000 bought 12 outcomes at **$833** each. **HOLD** |
| "We have the budget to hit the goal" | True. But it takes 167 opportunities, and five reps can work 150. **DOES NOT CLOSE** |
| "Which ads should we replace?" | One is worn: clicks down 38%, cost per result up from $100 to $140. Another is **TOO EARLY** to judge. |
| "Industry is 100% filled in, so segment by it" | 60% of it says "Other". **DO NOT USE** |
| "That test is still running" | 61 days have been added to its deadline. |
| "The case study is ready to publish" | One figure is wrong, one has no source, one is internal only. **NOT TRACED** |

## How it fits together

```mermaid
flowchart LR
  R[Request] --> D[growth-desk<br/>names the decision]
  D --> A[analyst, researcher or maker<br/>does the work]
  A --> G{Gate script}
  G -- blocked --> X[Stop and say why]
  G -- passes --> S[skeptic<br/>argues against]
  S --> C[checker<br/>traces every figure]
  C --> H[A person decides]
```

### Eight desks

Each desk is one skill. It opens only the job file it needs, so 45 jobs do not crowd each other out. The full list is in [`CATALOG.md`](CATALOG.md).

| Desk | Jobs | For example |
|---|---:|---|
| [Front office](skills/growth-desk/SKILL.md) | 5 | Routes every request. Board update, meeting prep, approvals |
| [Strategy](skills/strategy-desk/SKILL.md) | 6 | Who really buys, positioning, market size, annual plan |
| [Demand](skills/demand-desk/SKILL.md) | 6 | First broken stage, buying triggers, lead scoring |
| [Content](skills/content-desk/SKILL.md) | 6 | What the audience argues about, originality, voice |
| [Paid](skills/paid-desk/SKILL.md) | 5 | Account teardown, worn-out ads, wasted spend |
| [Lifecycle](skills/lifecycle-desk/SKILL.md) | 6 | First month, renewal risk, customer stories |
| [Measurement](skills/measurement-desk/SKILL.md) | 5 | Platform against CRM, metric definitions, field trust |
| [Team](skills/team-desk/SKILL.md) | 6 | Roles, budget split, unused tools, repeated corrections |

### Five decisions with their own skill

| Skill | Question it settles | Gate |
|---|---|---|
| [`cheap-lead-trap`](skills/cheap-lead-trap/SKILL.md) | Which channel is cheap where it counts? | [`cost_per_outcome.py`](skills/cheap-lead-trap/scripts/cost_per_outcome.py) |
| [`budget-referee`](skills/budget-referee/SKILL.md) | Has this channel earned more money? | [`budget_gate.py`](skills/budget-referee/scripts/budget_gate.py) |
| [`plan-backsolver`](skills/plan-backsolver/SKILL.md) | Can this goal be reached, and what breaks first? | [`backsolve.py`](skills/plan-backsolver/scripts/backsolve.py) |
| [`kill-date-keeper`](skills/kill-date-keeper/SKILL.md) | What are we still running that should have ended? | [`test_ledger.py`](skills/kill-date-keeper/scripts/test_ledger.py) |
| [`claim-trace`](skills/claim-trace/SKILL.md) | Is every number in this draft true and allowed out? | [`trace_claims.py`](skills/claim-trace/scripts/trace_claims.py) |

Four more gates live inside desks: [worn-out ads](skills/paid-desk/scripts/creative_wear.py), [lead scoring](skills/demand-desk/scripts/lead_score.py), [platform against CRM](skills/measurement-desk/scripts/claim_gap.py) and [CRM field trust](skills/measurement-desk/scripts/field_health.py).

### Agents

Roles are split by what each one is able to do.

| Agent | Job | Tools |
|---|---|---|
| [`analyst`](agents/analyst.md) | Proposes | read, run gates, write new files |
| [`researcher`](agents/researcher.md) | Gathers evidence | read files and public pages |
| [`maker`](agents/maker.md) | Writes first drafts | read, write new files, no shell |
| [`skeptic`](agents/skeptic.md) | Argues against | read only |
| [`checker`](agents/checker.md) | Passes or fails the draft | read, run gates, no edit tool |

## Try it in a minute

No install and no dependencies. Python 3.9 or newer.

```
python3 skills/budget-referee/scripts/budget_gate.py examples/data/periods.csv \
  --target-cpa 400 --lag-days 21 --as-of 2026-11-30
```

Then as a Claude Code plugin:

```
/plugin marketplace add zackhmartin-dot/gated-growth-agents
/plugin install gated-growth-agents@gated-growth-agents
```

The guard applies to your whole session once installed. It blocks connector calls that send or spend, including ones you might want. Disable the plugin when you need those.

## Is it proven?

Partly, and [`docs/status.md`](docs/status.md) says exactly which part.

- **Tested:** the nine gates and the guard. 63 tests also check that every job file is complete and every saved output matches the code.
- **Not tested yet:** how well Claude follows the skills. Fifteen test cases are written, including one with a planted instruction to skip the checks. [`evals/run_evals.py`](evals/run_evals.py) runs them. No results are published because none have been run.

## Design notes

Why the jobs sit behind desks, why the checker has no edit tool, and what the guard cannot stop: [`docs/design.md`](docs/design.md).

Works alongside [claude-marketing-skills](https://github.com/zackhmartin-dot/claude-marketing-skills), which covers audits, copy and reporting.

MIT license. Built by Zack Martin with Claude.
