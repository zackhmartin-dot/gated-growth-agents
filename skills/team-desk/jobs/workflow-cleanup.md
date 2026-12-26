# workflow-cleanup

**Settles:** Which of our automations are not worth running?  
**Run by:** `analyst`  
**Rhythm:** Monthly

## Needs

Each automation's last ten runs, who receives the output, and what they did with it.

## Steps

1. Count runs that produced nothing, repeated the last one, or failed.
2. Ask who would notice if it stopped. Then find out who notices when it breaks.
3. Look for two that do the same work.
4. Suggest keep, merge, slow down or stop. Report only.
5. Check that each one says so when it cannot reach a source.

## Deliver

Table of automation, useful runs out of ten, reader, and suggestion.

## Stop if

You are asked to review and change it in the same run.

## Example (fictional)

"Weekly mentions digest: 8 of 10 runs empty. Move it to monthly."
