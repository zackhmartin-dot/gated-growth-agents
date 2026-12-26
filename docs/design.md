# Design notes

## Rules as code, where code can hold them

A sentence like "do not scale without enough data" depends on the model remembering it. A script that exits with an error does not. So each skill keeps the judgment, and hands the part with a right answer to a gate.

| Rule | How it is held | How firm |
|---|---|---|
| Unknown is not zero | Gate blocks on a blank count | Firm once the gate runs |
| Do not judge fresh data | Gate drops periods younger than the conversion lag | Firm once the gate runs |
| The author does not approve | Separate agents. The checker has no edit tool | Fairly firm. It has a shell, so it is not airtight |
| No sending or spending | Hook denies matching connector calls | Good against accidents, weak against odd tool names |
| Name the decision first | Instruction in `growth-desk` | Soft. The model has to follow it |

The last column matters. A pack that calls every rule enforced is not being straight with you.

## Choices

**Jobs behind desks.** Every installed skill's description competes for the same request. Forty-five separate skills would blur together. So there are 13 descriptions to choose between, and each desk opens one job file at a time. The cost is one extra step to find the job.

**Nine gates, not forty-five.** Only questions with a checkable answer got a script. Positioning and voice are judgment, and a script that scored them would be pretending.

**The last dollars, not the average.** Ad platforms tend to spend on the easiest buyers first, so an average can look healthy after the channel has run out of them. `budget-referee` compares the latest two finished periods. This is a simple estimate. Anything else that changed between them is mixed in, so the skill lowers its verdict when something did.

**80 percent ranges.** These are working decisions with a review date, not published research. 80 percent keeps the ranges useful at normal lead volumes. Change `Z80` if you disagree.

**One range per channel.** A confirmed trap needs the two ranges not to overlap. That is stricter than a direct test of the difference, so some real traps will show as possible.

**The original deadline is kept.** A moved kill date is the clearest sign of a test nobody wants to end.

**Tags in the draft.** Matching numbers without tags would let any 32% in the ledger vouch for any 32% in the text.

## Known gaps

- `claim-trace` does not check direction. "Rose 32%" passes when the ledger says it fell 32%. A test records this, and the skill makes a reader check it.
- Numbers written as words are not seen.
- The guard reads names. It cannot see what a script does once it is running, and it does not cover browser actions.
- `plan-backsolver` treats its rates as independent. In practice, pushing lead volume up often pulls quality down.
- The gates trust the file they are given. They catch impossible data, not wrong data.

## A bug worth keeping

A test for channels with zero qualified leads failed on the first run. Rounding left the lower bound a hair above zero, so the top of the cost range printed as an enormous number instead of "none yet". The fix is in `wilson()`. It is the reason the zero case has its own test.

## Credits

The starting point was a widely shared LinkedIn playbook of role-based marketing agents that used approval steps and a separate reviewer. Those ideas are common in software and audit work. This pack covers the same ground, with its own names, methods, gates and wording. The range formula is the Wilson score interval, a standard method.
