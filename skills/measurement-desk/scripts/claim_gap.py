#!/usr/bin/env python3
"""Split the gap between ad platform conversions and CRM records into causes.

Usage: python3 claim_gap.py gap.csv [--tolerance 0.05]

Columns: channel, platform, crm, repeats, spam, late, qualified.
unexplained = platform - crm - repeats - spam - late
The tolerance is yours to set. 5 percent is a starting guess, not a standard.
Exit codes: 0 = explained, 1 = a channel is over tolerance, 2 = blocked.
"""
import argparse
import csv
import sys

COLS = ("platform", "crm", "repeats", "spam", "late", "qualified")


def split(r, tolerance):
    left = r["platform"] - r["crm"] - r["repeats"] - r["spam"] - r["late"]
    share = left / r["platform"]
    if abs(share) <= tolerance:
        verdict = "EXPLAINED"
    else:
        verdict = "PLATFORM OVERCOUNTS" if left > 0 else "PLATFORM MISSES SOME"
    return left, share, verdict


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("csv")
    p.add_argument("--tolerance", type=float, default=0.05)
    a = p.parse_args(argv)
    rows, problems = [], []
    try:
        with open(a.csv, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = {"channel", *COLS} - set(reader.fieldnames or [])
            problems += [f"missing column: {c}" for c in sorted(missing)]
            for raw in [] if missing else reader:
                try:
                    r = {c: int(raw[c]) for c in COLS}
                except (TypeError, ValueError):
                    problems.append(f"{raw['channel']}: a count is blank or not a whole number. Unknown is not zero.")
                    continue
                if min(r.values()) < 0 or r["platform"] == 0 or r["qualified"] > r["crm"]:
                    problems.append(f"{raw['channel']}: counts are not possible")
                    continue
                rows.append((raw["channel"], r))
    except OSError as e:
        problems.append(str(e))
    if problems or not rows:
        print("GATE: BLOCKED\n" + "\n".join(f"- {x}" for x in problems or ["no rows"]))
        return 2
    results = [(c, r, *split(r, a.tolerance)) for c, r in rows]
    over = any(v != "EXPLAINED" for *_, v in results)
    print(f"GATE: {'GAP NOT EXPLAINED' if over else 'PASS'}. Tolerance {a.tolerance:.0%}.\n")
    print("| Channel | Platform | CRM | Repeats | Spam | Late | Unexplained | Verdict | Qualified share |\n|---|---:|---:|---:|---:|---:|---:|---|---:|")
    for c, r, left, share, v in results:
        q = f"{r['qualified'] / r['crm']:.0%}" if r["crm"] else "none"
        print(f"| {c} | {r['platform']} | {r['crm']} | {r['repeats']} | {r['spam']} | {r['late']} | {left} ({share:.0%}) | {v} | {q} |")
    return int(over)


if __name__ == "__main__":
    sys.exit(main())
