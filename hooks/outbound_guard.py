#!/usr/bin/env python3
"""PreToolUse hook: stop connector calls that send, publish or spend.

Reads the hook payload on stdin. Prints a decision, or nothing to stay out of the way.
  deny  connector calls that send, publish, pay, delete, or change a live campaign
  ask   connector calls that pause something, and shell commands that push or post
If the payload cannot be read, exits 2, which blocks the call.

This is a seat belt, not a sandbox. It reads tool names and obvious shell
patterns. A tool with an unusual name can get past it.
"""
import json
import re
import sys

READS = {"get", "list", "search", "read", "fetch", "query", "describe", "find", "preview", "count"}
OUTBOUND = {"send", "publish", "post", "reply", "forward", "submit", "share", "invite", "launch",
            "activate", "enable", "resume", "pay", "purchase", "buy", "charge", "refund",
            "transfer", "delete", "trash", "remove"}
# Words that are rarely an innocent noun. Seen in a read-named tool, they still earn a question.
HARD = {"send", "publish", "pay", "purchase", "buy", "launch", "activate", "delete"}
WRITES = {"create", "update", "set", "edit", "change", "increase", "add", "duplicate"}
LIVE = {"campaign", "campaigns", "ad", "ads", "adset", "adsets", "adgroup", "budget", "bid", "bids"}
STOPS = {"pause", "stop", "disable"}
SHELL = re.compile(
    r"\bgit\s+(?:-\S+\s+\S+\s+)*push\b|\bgh\s+(?:pr|issue|release|gist)\s+(?:create|comment|merge)\b"
    r"|\b(?:npm|twine)\s+(?:publish|upload)\b|\b(?:sendmail|mailx?|mutt)\s"
    r"|\bcurl\b[^|;&\n]*(?:\s-X\s*(?:POST|PUT|PATCH|DELETE)|\s--request[ =](?:POST|PUT|PATCH|DELETE)|\s-d\b|\s--data|\s-F\b|\s-T\b)",
    re.I)


def words(tool):
    action = tool.split("__")[-1]
    action = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", action)
    return [w for w in re.split(r"[^a-z0-9]+", action.lower()) if w]


def decide(tool, tool_input):
    """Return (decision, reason) or None."""
    if tool == "Bash":
        command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
        if SHELL.search(str(command)):
            return "ask", "This command sends something outside this computer. A person decides."
        return None
    if not tool.startswith("mcp__"):
        return None
    w = words(tool)
    # Vendors often put their own name first (acme_get_report), so look at the first two words.
    hits = set(w)
    if any(x in READS for x in w[:2]):
        if hits & HARD:
            return "ask", f"{tool} is named like a read but may also act. A person decides."
        return None
    if hits & OUTBOUND:
        return "deny", f"{tool} sends, publishes, spends or deletes. Prepare a draft and let a person do it."
    if hits & STOPS:
        return "ask", f"{tool} stops something that is live. Show the current state, then a person decides."
    if hits & WRITES and hits & LIVE:
        return "deny", f"{tool} changes a live campaign. Show old and new values and let a person do it."
    return None


def main():
    try:
        payload = json.load(sys.stdin)
        tool = payload["tool_name"]
        if not isinstance(tool, str):
            raise TypeError("tool_name must be text")
        result = decide(tool, payload.get("tool_input"))
    except (ValueError, KeyError, TypeError) as e:
        print(f"outbound guard could not read the call, so it was blocked: {e}", file=sys.stderr)
        return 2
    if result:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": result[0],
            "permissionDecisionReason": result[1]}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
