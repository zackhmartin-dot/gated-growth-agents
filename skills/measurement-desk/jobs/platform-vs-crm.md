# platform-vs-crm

**Settles:** Why do the ad platform and the CRM disagree?  
**Run by:** `analyst`  
**Rhythm:** Weekly, before using any platform number

## Needs

Platform conversions and CRM records for the same dates, plus counts of duplicates, spam and late arrivals.

## Steps

1. Match the dates, time zone and definition of a conversion first.
2. Run `claim_gap.py`. It splits the gap into parts and shows what is left unexplained.
3. Trace ten unexplained records by hand.
4. Report qualified leads beside the total. A gap in quality costs more than a gap in count.
5. Decide which system settles arguments, and write it down.

## Deliver

The gap table, the unexplained share, and what is safe to decide now.

## Stop if

The unexplained part is over the agreed tolerance.

## Example (fictional)

"Platform 420, CRM 331. Repeats 41, spam 22, late 19. Unexplained 7, or 2%. Usable."
