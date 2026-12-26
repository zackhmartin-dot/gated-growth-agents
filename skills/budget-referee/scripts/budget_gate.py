#!/usr/bin/env python3
"""Decide whether a channel has earned more budget, using the cost of its LAST dollars.

Usage:
  python3 budget_gate.py periods.csv --target-cpa 400 --lag-days 21 --as-of 2026-11-30

CSV columns: channel, period_start, period_end, spend, outcomes (dates YYYY-MM-DD).
Periods that ended fewer than --lag-days ago are ignored: late conversions
would make them look worse than they are.

Verdicts: SCALE, TEST, HOLD, REDUCE, BLOCKED. This script changes nothing.
Exit codes: 0 = every channel judged, 2 = at least one blocked.
"""
import argparse
import csv
import math
import sys
from collections import defaultdict
from datetime import date, timedelta

Z80 = 1.2816


def load(path):
    problems, data = [], defaultdict(list)
    need = {"channel", "period_start", "period_end", "spend", "outcomes"}
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = need - set(reader.fieldnames or [])
        if missing:
            return {}, [f"missing column: {c}" for c in sorted(missing)]
        for i, r in enumerate(reader, 2):
            try:
                start = date.fromisoformat(r["period_start"].strip())
                end = date.fromisoformat(r["period_end"].strip())
                spend, out = float(r["spend"]), float(r["outcomes"])
                if not r["channel"].strip():
                    raise ValueError("blank channel")
                if end < start or not (0 <= spend < math.inf) or not (0 <= out < math.inf):
                    raise ValueError("bad range")
            except (ValueError, AttributeError, TypeError) as e:
                problems.append(f"row {i}: {e}")
                continue
            data[r["channel"].strip()].append((start, end, spend, out))
    for name, periods in data.items():
        periods.sort()
        for x, y in zip(periods, periods[1:]):
            if y[0] <= x[1]:
                problems.append(f"{name}: periods overlap at {y[0]}")
        if len({(e - s).days for s, e, _, _ in periods}) > 1:
            problems.append(f"{name}: periods are different lengths, so they cannot be compared")
    if not data and not problems:
        problems.append("no rows")
    return data, problems


def judge(periods, target, lag, as_of, min_count, step):
    mature = [p for p in periods if p[1] + timedelta(days=lag) <= as_of]
    skipped = len(periods) - len(mature)
    base = {"skipped": skipped, "avg": None, "marginal": None, "step": 0.0}
    if len(mature) < 2:
        return {**base, "verdict": "BLOCKED", "why": f"only {len(mature)} mature period(s), need 2"}
    (_, _, s0, o0), (_, _, s1, o1) = mature[-2:]
    if o1 < min_count or o0 < min_count:
        return {**base, "verdict": "BLOCKED", "why": f"fewer than {min_count} outcomes in a period"}
    avg = s1 / o1
    base["avg"] = avg
    # Cheapest cost per outcome the count could plausibly support.
    best_case = s1 / (o1 + Z80 * math.sqrt(o1))
    if best_case > target:
        return {**base, "verdict": "REDUCE",
                "why": f"even the best case (${best_case:,.0f}) is over target"}
    ds, do = s1 - s0, o1 - o0
    if s0 == 0 or abs(ds) / s0 < 0.05:
        marginal, note = None, "spend barely moved, so the cost of extra budget is unknown"
    elif ds > 0 and do <= 0:
        marginal, note = math.inf, "spend rose and outcomes did not"
    elif ds < 0 and do >= 0:
        marginal, note = None, "spend fell without losing outcomes"
    else:
        marginal, note = ds / do, ""
    base["marginal"] = marginal
    if avg > target:
        return {**base, "verdict": "HOLD", "why": "average is over target, but within noise"}
    if marginal is None:
        return {**base, "verdict": "TEST", "step": step / 2, "why": note}
    if marginal <= target:
        return {**base, "verdict": "SCALE", "step": step, "why": "average and last dollars both beat target"}
    return {**base, "verdict": "HOLD", "why": note or "average looks fine, but the last dollars cost too much"}


def money(x):
    if x is None:
        return "unknown"
    return "no gain" if math.isinf(x) else f"${x:,.0f}"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv")
    p.add_argument("--target-cpa", type=float, required=True)
    p.add_argument("--lag-days", type=int, required=True)
    p.add_argument("--as-of", type=date.fromisoformat, required=True)
    p.add_argument("--min-count", type=int, default=20)
    p.add_argument("--max-step", type=float, default=0.20)
    a = p.parse_args(argv)
    if a.target_cpa <= 0 or a.lag_days < 0 or not 0 < a.max_step <= 0.5:
        p.error("target must be positive, lag zero or more, max-step between 0 and 0.5")
    data, problems = load(a.csv)
    if problems:
        print("GATE: BLOCKED")
        for x in problems:
            print(f"- {x}")
        return 2
    results = {c: judge(v, a.target_cpa, a.lag_days, a.as_of, a.min_count, a.max_step) for c, v in data.items()}
    blocked = any(r["verdict"] == "BLOCKED" for r in results.values())
    print("GATE: BLOCKED" if blocked else "GATE: PASS")
    print(f"Target ${a.target_cpa:,.0f}. Conversion lag {a.lag_days} days. As of {a.as_of}.")
    print("\n| Channel | Verdict | Largest step | Average cost | Cost of last dollars | Periods too fresh | Why |")
    print("|---|---|---:|---:|---:|---:|---|")
    for c, r in results.items():
        step = f"+{r['step']:.0%}" if r["step"] else "none"
        print(f"| {c} | {r['verdict']} | {step} | {money(r['avg'])} | {money(r['marginal'])} | {r['skipped']} | {r['why']} |")
    print("\nNothing was changed. A person approves every budget move.")
    return 2 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
