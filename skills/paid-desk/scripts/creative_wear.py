#!/usr/bin/env python3
"""Compare each ad with its own first weeks and flag wear that is unlikely to be chance.

Usage: python3 creative_wear.py ads.csv [--drop 0.20] [--min-clicks 30]

Columns: ad, then impressions, clicks, spend, conversions for two windows,
prefixed first_ and recent_ (for example first_clicks, recent_clicks).
Exit codes: 0 = judged, 2 = blocked.
"""
import argparse
import csv
import math
import sys

FIELDS = [f"{w}_{m}" for w in ("first", "recent") for m in ("impressions", "clicks", "spend", "conversions")]
Z95 = 1.645  # one-sided 95 percent


def drop_z(c1, n1, c2, n2):
    """z score for the click rate being lower now than at the start."""
    pooled = (c1 + c2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    return (c1 / n1 - c2 / n2) / se if se else 0.0


def judge(r, drop, min_clicks):
    n1, c1, n2, c2 = (r[k] for k in ("first_impressions", "first_clicks", "recent_impressions", "recent_clicks"))
    # Judge on clicks the ad SHOULD have had by now, so an ad that has died is not excused for having few.
    if c1 < min_clicks or n2 * c1 / n1 < min_clicks:
        return "TOO EARLY", None
    change = (c2 / n2) / (c1 / n1) - 1
    sure = drop_z(c1, n1, c2, n2) > Z95
    if change <= -drop and sure:
        return "WORN", change
    if change < 0 and sure:
        return "WATCH", change
    return "FRESH", change


def load(path):
    rows, problems = [], []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = {"ad", *FIELDS} - set(reader.fieldnames or [])
        if missing:
            return [], [f"missing column: {c}" for c in sorted(missing)]
        for i, raw in enumerate(reader, 2):
            try:
                r = {k: float(raw[k]) for k in FIELDS}
                if any(not math.isfinite(v) or v < 0 for v in r.values()):
                    raise ValueError("values must be zero or more")
                for w in ("first", "recent"):
                    if r[f"{w}_impressions"] <= 0:
                        raise ValueError(f"no {w} impressions")
                    if r[f"{w}_clicks"] > r[f"{w}_impressions"]:
                        raise ValueError("more clicks than impressions")
            except (TypeError, ValueError) as e:
                problems.append(f"row {i} ({raw.get('ad') or 'no name'}): {e}")
                continue
            rows.append({"ad": raw["ad"], **r})
    return rows, problems or ([] if rows else ["no rows"])


def cost(spend, conv):
    return f"${spend / conv:,.0f}" if conv else "none"


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("csv")
    p.add_argument("--drop", type=float, default=0.20)
    p.add_argument("--min-clicks", type=int, default=30)
    a = p.parse_args(argv)
    rows, problems = load(a.csv)
    if problems:
        print("GATE: BLOCKED\n" + "\n".join(f"- {x}" for x in problems))
        return 2
    print("GATE: PASS. Sorted by recent spend.\n")
    print("| Ad | Verdict | Click rate change | Cost per result, first to recent | Recent spend |\n|---|---|---:|---:|---:|")
    for r in sorted(rows, key=lambda r: -r["recent_spend"]):
        v, ch = judge(r, a.drop, a.min_clicks)
        print(f"| {r['ad']} | {v} | {'too few clicks' if ch is None else f'{ch:+.0%}'} | "
              f"{cost(r['first_spend'], r['first_conversions'])} to {cost(r['recent_spend'], r['recent_conversions'])} | ${r['recent_spend']:,.0f} |")
    print("\nWear can also mean the audience is used up. Check headroom before replacing the ad.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
