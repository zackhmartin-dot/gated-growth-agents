# fit-and-timing-score

**Settles:** Who should sales call first?  
**Run by:** `analyst`  
**Rhythm:** On every new lead

## Needs

A rules file with fit points, timing points and disqualifiers, and a lead list with event dates.

## Steps

1. Agree the rules with sales before scoring anyone. Write them in the file, not in a prompt.
2. Run `lead_score.py`. The same lead and date always give the same score.
3. Read disqualifiers first. They beat any score.
4. Test it: score ten customers and ten bad fits. If they overlap, fix the rules.
5. Recheck quarterly against who actually bought.

## Deliver

Ranked list with points shown, disqualified leads with the reason, and the backtest.

## Stop if

The backtest cannot tell customers from bad fits.

## Example (fictional)

"Harbor Co: fit 45, timing 20 of 40 after 14 days, total 65. Call this week."
