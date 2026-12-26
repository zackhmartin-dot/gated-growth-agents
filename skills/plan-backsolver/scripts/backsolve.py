#!/usr/bin/env python3
"""Work backward from a revenue goal to the leads, spend and dates it needs.

Usage: python3 backsolve.py plan.json

Each rate needs low, base, high and a source. Use "assumption" as the source
when there is no evidence. The script reports three cases and says whether the
plan fits the budget, the sales team and the calendar.

Exit codes: 0 = plan closes in the base case, 1 = it does not, 2 = blocked.
"""
import json
import math
import sys
from datetime import date, timedelta

RATES = ("win_rate", "qualified_to_opportunity", "lead_to_qualified")
RANGED = RATES + ("cost_per_lead",)
SINGLE = ("revenue_goal", "average_deal", "budget", "sales_cycle_days",
          "opportunities_per_rep", "reps")


def check(plan):
    problems = []
    for k in SINGLE:
        v = plan.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
            problems.append(f"{k} is missing or not a positive number")
    for k in ("start", "end"):
        try:
            date.fromisoformat(plan.get(k, ""))
        except (ValueError, TypeError):
            problems.append(f"{k} is missing or not a YYYY-MM-DD date")
    for k in RANGED:
        r = plan.get(k)
        if not isinstance(r, dict):
            problems.append(f"{k} is missing")
            continue
        vals = [r.get(x) for x in ("low", "base", "high")]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0 for v in vals):
            problems.append(f"{k} needs positive low, base and high values")
        elif not vals[0] <= vals[1] <= vals[2]:
            problems.append(f"{k} must run low, base, high")
        elif k in RATES and vals[2] > 1:
            problems.append(f"{k} is a rate, so it cannot be over 1")
        if not str(r.get("source", "")).strip():
            problems.append(f"{k} has no source. Write 'assumption' if there is none.")
    if not problems and plan["end"] <= plan["start"]:
        problems.append("end must be after start")
    return problems


def case(plan, which):
    rate = {"worst": "low", "base": "base", "best": "high"}[which]
    cost = {"worst": "high", "base": "base", "best": "low"}[which]
    deals = math.ceil(plan["revenue_goal"] / plan["average_deal"])
    opps = math.ceil(deals / plan["win_rate"][rate])
    qual = math.ceil(opps / plan["qualified_to_opportunity"][rate])
    leads = math.ceil(qual / plan["lead_to_qualified"][rate])
    return {"case": which, "deals": deals, "opps": opps, "qualified": qual, "leads": leads,
            "spend": leads * plan["cost_per_lead"][cost]}


def verdict(plan):
    cases = [case(plan, w) for w in ("worst", "base", "best")]
    capacity = plan["reps"] * plan["opportunities_per_rep"]
    start, end = date.fromisoformat(plan["start"]), date.fromisoformat(plan["end"])
    last_day = end - timedelta(days=int(plan["sales_cycle_days"]))
    base = cases[1]
    breaks = []
    if base["spend"] > plan["budget"]:
        breaks.append(f"budget is short by ${base['spend'] - plan['budget']:,.0f}")
    if base["opps"] > capacity:
        breaks.append(f"sales can work {capacity:,.0f} opportunities, the plan needs {base['opps']:,}")
    if last_day <= start:
        breaks.append("the sales cycle is longer than the time left")
    return cases, capacity, last_day, breaks


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    try:
        with open(argv[0], encoding="utf-8") as f:
            plan = json.load(f)
        if not isinstance(plan, dict):
            raise ValueError("plan must be an object")
    except (OSError, ValueError) as e:
        print(f"GATE: BLOCKED\n- cannot read plan: {e}")
        return 2
    problems = check(plan)
    if problems:
        print("GATE: BLOCKED")
        for x in problems:
            print(f"- {x}")
        return 2
    cases, capacity, last_day, breaks = verdict(plan)
    guesses = [k for k in RANGED if str(plan[k]["source"]).strip().lower().startswith("assum")]
    print("PLAN CLOSES (base case)" if not breaks else "PLAN DOES NOT CLOSE (base case)")
    for b in breaks:
        print(f"- {b}")
    print("\n| Case | Deals | Opportunities | Qualified | Leads | Spend |")
    print("|---|---:|---:|---:|---:|---:|")
    for c in cases:
        print(f"| {c['case']} | {c['deals']:,} | {c['opps']:,} | {c['qualified']:,} | {c['leads']:,} | ${c['spend']:,.0f} |")
    print(f"\nBudget ${plan['budget']:,.0f}. Sales capacity {capacity:,.0f} opportunities.")
    print(f"Last day a new opportunity can still close in time: {last_day}.")
    if guesses:
        print(f"Rests on assumptions: {', '.join(guesses)}. Treat this as a scenario, not a forecast.")
    return 1 if breaks else 0


if __name__ == "__main__":
    sys.exit(main())
