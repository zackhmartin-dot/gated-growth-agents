#!/usr/bin/env python3
"""Rank channels by cost per lead and by cost per real outcome, and flag where they disagree.

Usage:
  python3 cost_per_outcome.py funnel.csv [--stage qualified] [--min-count 10]

CSV columns: channel, spend, leads, and one column per later stage
(for example qualified, opportunities, won). Every count must be present.
A blank cell is treated as unknown, never as zero.

Exit codes: 0 = usable, 2 = blocked.
"""
import argparse
import csv
import math
import sys

Z80 = 1.2816  # two-sided 80 percent interval


def wilson(k, n, z=Z80):
    """Wilson interval for a proportion. Behaves at small counts, unlike the normal one."""
    if n <= 0:
        raise ValueError("n must be positive")
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    # Pin the ends exactly. Rounding left a sliver above zero, which printed as an absurd cost.
    return (0.0 if k == 0 else mid - half), (1.0 if k == n else mid + half)


def number(raw, where, problems):
    text = (raw or "").strip().replace("$", "").replace(",", "")
    if not text:
        problems.append(f"{where} is blank. Unknown is not zero.")
        return None
    try:
        value = float(text)
    except ValueError:
        problems.append(f"{where} is not a number: {raw!r}")
        return None
    if not math.isfinite(value) or value < 0:
        problems.append(f"{where} must be zero or more")
        return None
    return value


def load(path, stage):
    problems, rows, seen = [], [], set()
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = {"channel", "spend", "leads", stage} - set(reader.fieldnames or [])
        if missing:
            return [], [f"missing column: {c}" for c in sorted(missing)]
        for i, r in enumerate(reader, 2):
            name = (r["channel"] or "").strip()
            if not name:
                problems.append(f"row {i}: channel is blank")
                continue
            if name in seen:
                problems.append(f"row {i}: {name} appears twice. Combine or split it first.")
                continue
            seen.add(name)
            spend = number(r["spend"], f"{name} spend", problems)
            leads = number(r["leads"], f"{name} leads", problems)
            out = number(r[stage], f"{name} {stage}", problems)
            if None in (spend, leads, out):
                continue
            if leads == 0:
                problems.append(f"{name} has no leads, so no cost per lead exists")
                continue
            if out > leads:
                problems.append(f"{name} has more {stage} than leads. Check the join.")
                continue
            rows.append({"channel": name, "spend": spend, "leads": leads, "out": out})
    if not rows and not problems:
        problems.append("no rows")
    return rows, problems


def analyse(rows, min_count):
    for r in rows:
        lo, hi = wilson(r["out"], r["leads"])
        r["cpl"] = r["spend"] / r["leads"]
        r["cpo"] = r["spend"] / r["out"] if r["out"] else math.inf
        r["cpo_low"] = r["spend"] / (r["leads"] * hi)
        r["cpo_high"] = r["spend"] / (r["leads"] * lo) if lo > 0 else math.inf
        r["enough"] = r["out"] >= min_count
    traps = []
    for a in rows:
        for b in rows:
            if a["cpl"] < b["cpl"] and a["cpo"] > b["cpo"]:
                solid = a["enough"] and b["enough"] and a["cpo_low"] > b["cpo_high"]
                traps.append((a["channel"], b["channel"], "CONFIRMED" if solid else "POSSIBLE"))
    return traps


def money(x):
    return "none yet" if math.isinf(x) else f"${x:,.0f}"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv")
    p.add_argument("--stage", default="qualified")
    p.add_argument("--min-count", type=int, default=10)
    a = p.parse_args(argv)
    rows, problems = load(a.csv, a.stage)
    if problems:
        print("GATE: BLOCKED")
        for x in problems:
            print(f"- {x}")
        return 2
    traps = analyse(rows, a.min_count)
    print("GATE: PASS")
    print(f"\n| Channel | Spend | Leads | {a.stage} | Cost per lead | Cost per {a.stage} | 80% range | Enough data |")
    print("|---|---:|---:|---:|---:|---:|---:|---|")
    for r in sorted(rows, key=lambda r: r["cpo"]):
        print(f"| {r['channel']} | {money(r['spend'])} | {r['leads']:,.0f} | {r['out']:,.0f} | "
              f"{money(r['cpl'])} | {money(r['cpo'])} | {money(r['cpo_low'])} to {money(r['cpo_high'])} | "
              f"{'yes' if r['enough'] else 'no, under ' + str(a.min_count)} |")
    print("\nCheap lead traps")
    if not traps:
        print("- None. The two rankings agree.")
    for cheap, better, label in traps:
        print(f"- {label}: {cheap} has cheaper leads than {better}, but costs more per {a.stage}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
