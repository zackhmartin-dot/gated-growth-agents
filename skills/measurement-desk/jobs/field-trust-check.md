# field-trust-check

**Settles:** Which CRM fields can we believe?  
**Run by:** `analyst`  
**Rhythm:** Quarterly, before any profile or scoring work

## Needs

An export of records, the fields to judge, and a sample checked by hand.

## Steps

1. List which reports and jobs use each field. Check those first.
2. Run `field_health.py` for blanks, filler values and suspicious sameness.
3. Check at least ten random records by hand against a real source. Feed the result back in.
4. A full field can still be wrong. Never call one trusted on fill rate alone.
5. For bad fields, fix how the data gets in before cleaning what is there.

## Deliver

Verdict per field: trusted, unproven or do not use, with the jobs that depend on it.

## Stop if

Nobody has checked any records by hand.

## Example (fictional)

"Industry: 96% filled, and 61% of it says 'Other'. Do not use."
