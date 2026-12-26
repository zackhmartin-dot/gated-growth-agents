#!/usr/bin/env python3
"""Say which CRM fields can be believed. Filled in is not the same as right.

Usage: python3 field_health.py records.csv --fields industry,title [--checked checked.csv]

checked.csv holds a hand check: field, checked, correct.
A field is TRUSTED only when it is well filled AND the hand check holds up,
allowing for a small sample. Without a hand check the best verdict is UNPROVEN.
Exit codes: 0 = judged, 2 = blocked.
"""
import argparse
import csv
import math
import sys
from collections import Counter

FILLER = {"", "n/a", "na", "none", "null", "unknown", "test", "tbd", "-", ".", "other", "x"}
Z80 = 1.2816


def low_end(k, n):
    """Lower end of an 80 percent Wilson interval."""
    p, z = k / n, Z80
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def judge(values, checked, min_fill=0.8, min_right=0.8):
    clean = [v.strip().lower() for v in values]
    real = [v for v in clean if v not in FILLER]
    filled, usable = sum(1 for v in clean if v) / len(clean), len(real) / len(clean)
    top, n = Counter(real).most_common(1)[0] if real else ("", 0)
    same = n / len(real) if real else 0
    notes = []
    if filled - usable >= 0.05:
        notes.append(f"{filled - usable:.0%} is filler such as 'other' or 'n/a'")
    if same > 0.7 and len(real) >= 10:
        notes.append(f"{same:.0%} share one value ('{top}'). Possibly a default")
    if usable < min_fill:
        return filled, usable, "DO NOT USE", notes
    if not checked:
        return filled, usable, "UNPROVEN", notes + ["no hand check"]
    right, total = checked
    notes.append(f"{right} of {total} right by hand")
    if right / total < min_right:
        return filled, usable, "DO NOT USE", notes
    if low_end(right, total) < min_right:
        return filled, usable, "UNPROVEN", notes + ["check more records"]
    return filled, usable, "TRUSTED", notes


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("csv")
    p.add_argument("--fields", required=True)
    p.add_argument("--checked")
    a = p.parse_args(argv)
    fields = [f.strip() for f in a.fields.split(",") if f.strip()]
    checked = {}
    try:
        with open(a.csv, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = set(fields) - set(reader.fieldnames or [])
            rows = list(reader)
        if missing or not rows or not fields:
            raise ValueError("missing field: " + ", ".join(sorted(missing)) if missing else "no records or no fields")
        if a.checked:
            with open(a.checked, newline="", encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    right, total = int(r["correct"]), int(r["checked"])
                    if not 0 <= right <= total or total == 0:
                        raise ValueError(f"hand check for {r['field']} is not possible")
                    checked[r["field"]] = (right, total)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"GATE: BLOCKED\n- {e}")
        return 2
    print(f"GATE: PASS. {len(rows)} records.\n\n| Field | Filled | Real values | Verdict | Notes |\n|---|---:|---:|---|---|")
    for f in fields:
        filled, usable, v, notes = judge([r[f] or "" for r in rows], checked.get(f))
        print(f"| {f} | {filled:.0%} | {usable:.0%} | {v} | {'; '.join(notes)} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
