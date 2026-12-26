#!/usr/bin/env python3
"""Check a test ledger for bets that nobody has agreed how to end.

Usage: python3 test_ledger.py ledger.csv --as-of 2026-11-30

Columns: id, owner, hypothesis, metric, success_rule, start, kill_date,
original_kill_date, status (planned, running, decided), decision
(keep, stop, inconclusive), decided_on.

Exit codes: 0 = clean, 1 = decisions needed, 2 = the file cannot be read.
"""
import argparse
import csv
import re
import sys
from datetime import date

COLUMNS = ("id", "owner", "hypothesis", "metric", "success_rule", "start", "kill_date",
           "original_kill_date", "status", "decision", "decided_on")
DECISIONS = {"keep", "stop", "inconclusive"}


def parse(text):
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def review(row, as_of):
    r = {k: (row.get(k) or "").strip() for k in COLUMNS}
    issues = [f"no {k.replace('_', ' ')}" for k in ("owner", "hypothesis", "metric", "success_rule") if not r[k]]
    if r["success_rule"] and not re.search(r"\d", r["success_rule"]):
        issues.append("success rule has no number in it")
    status = r["status"].lower()
    if status not in {"planned", "running", "decided"}:
        issues.append(f"unknown status: {r['status'] or 'blank'}")
    kill, first, start = parse(r["kill_date"]), parse(r["original_kill_date"]), parse(r["start"])
    if not kill:
        issues.append("no valid kill date")
    if not first:
        issues.append("no original kill date, so a moved deadline cannot be seen")
    if status != "planned" and not start:
        issues.append("no valid start date")
    if kill and start and kill <= start:
        issues.append("kill date is not after the start")
    if kill and first and kill > first:
        issues.append(f"kill date moved {(kill - first).days} days later")
    if status == "decided":
        if r["decision"].lower() not in DECISIONS:
            issues.append("marked decided with no decision")
        if not parse(r["decided_on"]):
            issues.append("no valid decision date")
    elif kill and kill < as_of:
        issues.append(f"{(as_of - kill).days} days past its kill date with no decision")
    return r, issues


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv")
    p.add_argument("--as-of", type=date.fromisoformat, required=True)
    a = p.parse_args(argv)
    try:
        with open(a.csv, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = set(COLUMNS) - set(reader.fieldnames or [])
            rows = list(reader)
    except OSError as e:
        print(f"GATE: BLOCKED\n- {e}")
        return 2
    if missing or not rows:
        print("GATE: BLOCKED")
        for c in sorted(missing):
            print(f"- missing column: {c}")
        if not rows:
            print("- no rows")
        return 2
    seen, bad = set(), []
    for row in rows:
        r, issues = review(row, a.as_of)
        if not r["id"]:
            issues.append("no id")
        elif r["id"] in seen:
            issues.append("id is used twice")
        seen.add(r["id"])
        if issues:
            bad.append((r["id"] or "(blank)", issues))
    print(f"{'CLEAN' if not bad else 'DECISIONS NEEDED'}: {len(rows)} tests, {len(bad)} with problems, as of {a.as_of}")
    for name, issues in bad:
        print(f"- {name}: " + "; ".join(issues))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
