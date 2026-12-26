#!/usr/bin/env python3
"""Score leads from a written rules file. The same lead, rules and date always give the same score.

Usage: python3 lead_score.py leads.csv rules.json --as-of 2026-11-30

Leads need a lead column, the fields named in the rules, and event + event_date.
Timing points halve every half_life_days. A disqualifier beats any score.
Exit codes: 0 = scored, 2 = blocked.
"""
import argparse
import csv
import json
import sys
from datetime import date


def score(lead, rules, as_of):
    val = lambda f: (lead.get(f) or "").strip().lower()
    out = [d["reason"] for d in rules["disqualify"] if val(d["field"]) in [x.lower() for x in d["in"]]]
    fit = sum(r["points"] for r in rules["fit"] if val(r["field"]) in [x.lower() for x in r["in"]])
    timing, unknown = 0.0, [r["field"] for r in rules["fit"] if not val(r["field"])]
    rule = next((t for t in rules["timing"] if t["event"].lower() == val("event")), None)
    if val("event") and not rule:
        raise ValueError(f"{lead['lead']}: event '{lead['event']}' is not in the rules")
    if rule:
        try:
            age = (as_of - date.fromisoformat(val("event_date"))).days
        except ValueError:
            raise ValueError(f"{lead['lead']}: event has no valid date") from None
        if age < 0:
            raise ValueError(f"{lead['lead']}: event is in the future")
        timing = rule["points"] * 0.5 ** (age / rule["half_life_days"])
    return {"lead": lead["lead"], "fit": fit, "timing": round(timing, 1), "total": round(fit + timing, 1),
            "out": out, "unknown": unknown}


def check(rules):
    problems = [f"rules are missing '{k}'" for k in ("fit", "timing", "disqualify") if not isinstance(rules.get(k), list)]
    if not problems:
        if not rules["disqualify"]:
            problems.append("no disqualifiers. Name at least one reason a lead is out.")
        if any(t.get("half_life_days", 0) <= 0 for t in rules["timing"]):
            problems.append("each timing rule needs half_life_days above zero")
    return problems


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("csv")
    p.add_argument("rules")
    p.add_argument("--as-of", type=date.fromisoformat, required=True)
    a = p.parse_args(argv)
    try:
        with open(a.rules, encoding="utf-8") as f:
            rules = json.load(f)
        problems = check(rules)
        if problems:
            raise ValueError("; ".join(problems))
        with open(a.csv, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            used = {"lead", "event", "event_date"} | {r["field"] for r in rules["fit"] + rules["disqualify"]}
            missing = used - set(reader.fieldnames or [])
            if missing:
                raise ValueError("missing column: " + ", ".join(sorted(missing)))
            results = [score(r, rules, a.as_of) for r in reader]
        if not results:
            raise ValueError("no leads")
    except (OSError, ValueError, KeyError, AttributeError) as e:
        print(f"GATE: BLOCKED\n- {e}")
        return 2
    print(f"GATE: PASS. {len(results)} leads scored as of {a.as_of}.\n")
    print("| Lead | Total | Fit | Timing | Note |\n|---|---:|---:|---:|---|")
    for r in sorted(results, key=lambda r: (bool(r["out"]), -r["total"], r["lead"])):
        note = "OUT: " + "; ".join(r["out"]) if r["out"] else ("unknown: " + ", ".join(r["unknown"]) if r["unknown"] else "")
        print(f"| {r['lead']} | {'out' if r['out'] else r['total']} | {r['fit']} | {r['timing']} | {note} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
