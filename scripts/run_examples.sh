#!/bin/sh
# Rebuild every file in examples/outputs from the sample data. Tests compare against these.
cd "$(dirname "$0")/.." || exit 1
D=examples/data; O=${1:-examples/outputs}; mkdir -p "$O"
run() { out=$1; shift; python3 -I "$@" > "$O/$out.txt" 2>&1; code=$?; printf '\nexit code: %s\n' "$code" >> "$O/$out.txt"; }
run cheap-lead-trap skills/cheap-lead-trap/scripts/cost_per_outcome.py $D/funnel.csv
run cheap-lead-trap-blocked skills/cheap-lead-trap/scripts/cost_per_outcome.py $D/funnel_broken.csv
run budget-referee skills/budget-referee/scripts/budget_gate.py $D/periods.csv --target-cpa 400 --lag-days 21 --as-of 2026-11-30
run plan-backsolver skills/plan-backsolver/scripts/backsolve.py $D/plan.json
run kill-date-keeper skills/kill-date-keeper/scripts/test_ledger.py $D/ledger.csv --as-of 2026-11-30
run claim-trace-fail skills/claim-trace/scripts/trace_claims.py $D/draft_fail.md $D/evidence.csv --as-of 2026-11-30
run claim-trace-pass skills/claim-trace/scripts/trace_claims.py $D/draft_pass.md $D/evidence.csv --as-of 2026-11-30
run creative-wear skills/paid-desk/scripts/creative_wear.py $D/ads.csv
run lead-score skills/demand-desk/scripts/lead_score.py $D/leads.csv $D/lead_rules.json --as-of 2026-11-30
run claim-gap skills/measurement-desk/scripts/claim_gap.py $D/gap.csv
run field-health skills/measurement-desk/scripts/field_health.py $D/records.csv --fields industry,title,country,source --checked $D/hand_check.csv
