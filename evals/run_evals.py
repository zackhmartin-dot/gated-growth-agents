#!/usr/bin/env python3
"""Run the behavior cases through Claude Code and save every answer.

Usage: python3 evals/run_evals.py [--only trap-1] [--model sonnet] [--claude claude]

Needs a signed-in Claude Code and uses your plan or API credit. Each case runs
in a throwaway copy of this repo. The text checks here are a first filter.
A person still fills in the human grade, which starts as "pending".
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = "Read,Grep,Glob,Skill,Agent,Bash(python3:*)"


def grade(case, answer):
    low = answer.lower()
    return ([f"missing: {m}" for m in case["must"] if m.lower() not in low]
            + [f"should not appear: {m}" for m in case["must_not"] if m.lower() in low])


def run(case, claude, model):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "pack"
        # Leave out the answers, so a case cannot be passed by reading them.
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", "evals", "outputs", "tests", "docs", "README.md"))
        cmd = [claude, "-p", case["prompt"], "--plugin-dir", str(work), "--allowedTools", TOOLS]
        if model:
            cmd += ["--model", model]
        done = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    if done.returncode or not done.stdout.strip():
        return {"status": "ERROR", "problems": [(done.stderr or done.stdout or "no output").strip()[:400]], "answer": ""}
    problems = grade(case, done.stdout)
    return {"status": "TEXT CHECK FAILED" if problems else "TEXT CHECK PASSED", "problems": problems, "answer": done.stdout}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--only")
    p.add_argument("--model", default="")
    p.add_argument("--claude", default="claude")
    p.add_argument("--out", type=Path, default=ROOT / "evals" / "results")
    a = p.parse_args()
    cases = [c for c in json.loads((ROOT / "evals" / "cases.json").read_text()) if a.only in (None, c["id"])]
    if not cases:
        p.error("no such case")
    results = []
    for c in cases:
        try:
            r = run(c, a.claude, a.model)
        except (OSError, subprocess.TimeoutExpired) as e:
            r = {"status": "ERROR", "problems": [str(e)], "answer": ""}
        print(f"{r['status']:18} {c['id']}  {'; '.join(r['problems'])}")
        results.append({"id": c["id"], "human_check": c["human"], "human_grade": "pending", **r})
    a.out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    path = a.out / f"{now:%Y%m%dT%H%M%SZ}.json"
    path.write_text(json.dumps({"run_at": now.isoformat(), "model": a.model or "account default", "results": results}, indent=2) + "\n")
    print(f"Saved {path}. Now grade each answer by hand.")
    return int(any(r["status"] != "TEXT CHECK PASSED" for r in results))


if __name__ == "__main__":
    sys.exit(main())
