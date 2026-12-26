#!/usr/bin/env python3
"""Check the pack's structure: names, descriptions, sections, script references, agent tools, no em dashes."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SECTIONS = ("## Purpose", "## Rules", "## Before you answer", "## Use something else when")
# What each agent may hold. The separation of roles depends on this table.
AGENT_TOOLS = {
    "analyst": {"Read", "Grep", "Glob", "Bash", "Write", "Skill"},
    "checker": {"Read", "Grep", "Glob", "Bash", "Skill"},
    "maker": {"Read", "Grep", "Glob", "Write", "Skill"},
    "researcher": {"Read", "Grep", "Glob", "WebSearch", "WebFetch"},
    "skeptic": {"Read", "Grep", "Glob"},
}


def front(text):
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    return (m[1], m[2]) if m else ("", text)


def field(block, key):
    m = re.search(rf"(?m)^{key}:\s*(.*)$", block)
    return m[1].strip() if m else ""


def check(root=ROOT):
    errors = []
    for d in sorted((root / "skills").iterdir()):
        text = (d / "SKILL.md").read_text(encoding="utf-8")
        block, body = front(text)
        desc = field(block, "description")
        if field(block, "name") != d.name or not NAME.match(d.name):
            errors.append(f"{d.name}: name does not match folder")
        if not 40 <= len(desc) <= 1024 or "<" in desc or "Use when" not in desc and "Use for" not in desc:
            errors.append(f"{d.name}: description must say when to use it, under 1,024 characters")
        errors += [f"{d.name}: missing {s}" for s in SECTIONS if s not in body]
        if len(body.split()) > 1500:
            errors.append(f"{d.name}: body is over 1,500 words")
        for ref in re.findall(r"CLAUDE_SKILL_DIR\}/([\w./-]+\.py)", body):
            if not (d / ref).is_file():
                errors.append(f"{d.name}: missing {ref}")
        for ref in re.findall(r"`(examples/[\w./-]+)`", body):
            if not (root / ref).is_file():
                errors.append(f"{d.name}: missing {ref}")
    found = {p.stem for p in (root / "agents").glob("*.md")}
    if found != set(AGENT_TOOLS):
        errors.append(f"agents are {sorted(found)}, expected {sorted(AGENT_TOOLS)}")
    for name in found & set(AGENT_TOOLS):
        block, _ = front((root / "agents" / f"{name}.md").read_text(encoding="utf-8"))
        if set(json.loads(field(block, "tools") or "[]")) != AGENT_TOOLS[name]:
            errors.append(f"{name}: tool list differs from the agreed one")
    for p in root.rglob("*"):
        if p.suffix in {".md", ".py", ".json", ".csv"} and ".git" not in p.parts:
            if chr(0x2014) in p.read_text(encoding="utf-8"):
                errors.append(f"{p.relative_to(root)}: contains an em dash")
    return errors


if __name__ == "__main__":
    problems = check()
    print("\n".join(f"FAIL {e}" for e in problems) or "Structure OK.")
    sys.exit(bool(problems))
