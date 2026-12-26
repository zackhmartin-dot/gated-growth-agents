#!/usr/bin/env python3
"""Trace every number in a draft back to an evidence ledger.

Usage:
  python3 trace_claims.py draft.md evidence.csv --as-of 2026-11-30 --audience external

Write a tag beside each figure: "Cost per qualified lead fell 32% [E2]."
Ledger columns: id, value, claim, source, checked_on, permission (public, internal).
A figure passes only if a tag in the SAME sentence points to a row holding that value.

Not checked here: direction ("fell" or "rose"), numbers written as words, and whether
the source itself is right. A reader has to check those.

Exit codes: 0 = every number traced, 1 = failures, 2 = blocked.
"""
import argparse
import csv
import re
import sys
from datetime import date

TAG = re.compile(r"\[(E\d+)\]")
FIGURE = re.compile(r"(?<![\w.])(?P<cur>[$€£]?)(?P<num>\d[\d,]*(?:\.\d+)?)\s?(?P<suf>%|percent\b|million\b|billion\b|[xX]\b|[kKmMbB]\b)?")
SCALE = {"k": 1e3, "m": 1e6, "million": 1e6, "b": 1e9, "billion": 1e9}
RISKY = re.compile(r"\b(guarantee[ds]?|best[- ]in[- ]class|industry[- ]leading|world[- ]class|always|never fails|proven to)\b", re.I)


def figures(text):
    """Return (label, unit, value) for each number."""
    found = []
    for m in FIGURE.finditer(text):
        value = float(m["num"].replace(",", ""))
        suf = (m["suf"] or "").lower()
        unit = m["cur"] or {"%": "%", "percent": "%", "x": "x"}.get(suf, "")
        found.append((m[0].strip(), unit, round(value * SCALE.get(suf, 1), 6)))
    return found


# Dates are not claims: 2026-11-30, November 2026, in 2026.
DATES = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (?:\d{1,2}, )?(?:19|20)\d{2}\b"
                   r"|\b(?:in|since|during|by|until) (?:19|20)\d{2}\b(?! ?(?:%|x\b|[a-z]))", re.I)


def sentences(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"(?m)^\s*(?:#+|[-*]|\d+[.)])\s+", "", text)
    # A tag that follows the full stop still belongs to the sentence before it.
    text = re.sub(r"([.!?])((?:\s*\[E\d+\])+)", r"\2\1", text)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def load(path):
    problems, ledger = [], {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = {"id", "value", "claim", "source", "checked_on", "permission"} - set(reader.fieldnames or [])
        if missing:
            return {}, [f"ledger is missing column: {c}" for c in sorted(missing)]
        for r in reader:
            r = {k: (v or "").strip() for k, v in r.items() if k}
            eid = r["id"]
            if not re.fullmatch(r"E\d+", eid) or eid in ledger:
                problems.append(f"bad or repeated ledger id: {eid or 'blank'}")
                continue
            if not r["source"]:
                problems.append(f"{eid} has no source")
            if r["permission"] not in {"public", "internal"}:
                problems.append(f"{eid} permission must be public or internal")
            try:
                r["checked"] = date.fromisoformat(r["checked_on"])
            except ValueError:
                problems.append(f"{eid} has no valid checked_on date")
                continue
            r["figs"] = {(u, v) for _, u, v in figures(r["value"])}
            ledger[eid] = r
    return ledger, problems


def trace(draft, ledger, as_of, max_age, audience):
    fails, used, count = [], set(), 0
    for s in sentences(draft):
        tags = TAG.findall(s)
        plain = DATES.sub("", re.sub(r"\s*\[E\d+\]", "", s))
        short = plain if len(plain) <= 90 else plain[:87] + "..."
        for t in tags:
            if t not in ledger:
                fails.append(f"{t} is not in the ledger: {short}")
                continue
            if t in used:
                continue
            used.add(t)
            row = ledger[t]
            age = (as_of - row["checked"]).days
            if age > max_age or age < 0:
                fails.append(f"{t} was checked {row['checked']}, outside the {max_age}-day window")
            if audience == "external" and row["permission"] != "public":
                fails.append(f"{t} is internal and cannot go to an outside reader")
        allowed = set().union(*(ledger[t]["figs"] for t in tags if t in ledger)) if tags else set()
        for label, unit, value in figures(plain):
            count += 1
            if not tags:
                fails.append(f"'{label}' has no evidence tag: {short}")
            elif (unit, value) not in allowed:
                fails.append(f"'{label}' does not match {', '.join(tags)}: {short}")
        for m in RISKY.finditer(plain):
            if not tags:
                fails.append(f"'{m[0]}' is a claim with no evidence: {short}")
    return fails, used, count


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("draft")
    p.add_argument("ledger")
    p.add_argument("--as-of", type=date.fromisoformat, required=True)
    p.add_argument("--max-age-days", type=int, default=90)
    p.add_argument("--audience", choices=("internal", "external"), default="external")
    a = p.parse_args(argv)
    try:
        with open(a.draft, encoding="utf-8") as f:
            draft = f.read()
        ledger, problems = load(a.ledger)
    except (OSError, UnicodeDecodeError) as e:
        print(f"GATE: BLOCKED\n- {e}")
        return 2
    if not draft.strip():
        problems.append("draft is empty")
    if problems:
        print("GATE: BLOCKED")
        for x in problems:
            print(f"- {x}")
        return 2
    fails, used, count = trace(draft, ledger, a.as_of, a.max_age_days, a.audience)
    print(f"{'TRACED' if not fails else 'NOT TRACED'}: {count} figures, {len(used)} evidence rows used, {len(fails)} failures")
    for x in fails:
        print(f"- {x}")
    if not fails:
        print("This proves each figure matches the ledger. It does not prove the ledger is right.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
