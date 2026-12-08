#!/usr/bin/env python3
"""Refresh src/data/bash-history.json for the /bash-history page.

Run locally (never in CI): python3 -I scripts/export-bash-history.py

Reads three local sources:
  ~/.bash_history                                   my own interactive shell
  ~/.claude/projects/**/*.jsonl                     Bash tool calls made by Claude Code
  ~/.claude-server-commander/claude_tool_call.log   shell calls made by Claude Desktop

Any command that might be sensitive is DROPPED whole (never masked): secrets,
tokens, env assignments, emails, IPs, ssh, curl with headers/data, opaque blobs,
URLs with query strings, the PII list in .pii-patterns, and the private word
list in .history-deny (both git-ignored). When in doubt, it's out.
"""
import json, os, re, glob
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "src/data/bash-history.json")


def lines(path):
    try:
        return [l.strip() for l in open(path) if l.strip() and not l.lstrip().startswith("#")]
    except FileNotFoundError:
        return []


PII = [p.lower() for p in lines(os.path.join(ROOT, ".pii-patterns"))] + ["+91", "tel:"]
DENY = [re.compile(p, re.I) for p in lines(os.path.join(ROOT, ".history-deny"))]

SECRET = re.compile(
    r"(?i)(token|secret|passw|pwd=|api[_-]?key|apikey|bearer|authoriz|credential|private[_-]?key|"
    r"\bsk-|ghp_|gho_|github_pat|AKIA|xox[abp]-|-----BEGIN|\.env\b|cookie|session[_-]?id|"
    r"client[_-]?id|jwt|\botp\b|\.pem\b|id_rsa|id_ed25519|\.ssh|keyring|gpg|login\b|signin|oauth|"
    r"\.credentials|auth (status|whoami)|whoami)")
DROP = [
    re.compile(r"^\s*(export|set|unset|env)\b"),
    re.compile(r"\b\w+=['\"]?[A-Za-z0-9_\-./+]{12,}"),
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    re.compile(r"\b(?!127\.0\.0\.1|0\.0\.0\.0)\d{1,3}(\.\d{1,3}){3}\b"),
    re.compile(r"\b(ssh|scp|sshpass|rsync|sftp|ssh-keygen|ssh-add)\b"),
    re.compile(r"curl\b.*\s(-H|--header|-d|--data|-u|--user|-F|--form)\b"),
    re.compile(r"[A-Za-z0-9+/_=-]{32,}"),
    re.compile(r"\b(?=[A-Za-z0-9]*\d)(?=[A-Za-z0-9]*[A-Z])(?=[A-Za-z0-9]*[a-z])[A-Za-z0-9]{20,}\b"),
    re.compile(r"(?i)https?://\S*[?&]\S*="),
]
HEREDOC_BODY = re.compile(r"^(EOF|PYEOF|[A-Z][A-Za-z-]+:\s|[A-Z][a-z]+=|\[Desktop Entry\]|#)")


def clean(cmd):
    cmd = cmd.replace(HOME, "~").strip()
    if not cmd or HEREDOC_BODY.match(cmd):
        return None
    low = cmd.lower()
    if any(p in low for p in PII) or SECRET.search(cmd):
        return None
    if any(r.search(cmd) for r in DENY) or any(r.search(cmd) for r in DROP):
        return None
    return cmd if len(cmd) <= 300 else cmd[:300] + " …"


def flatten(cmd):
    """One display line per command; heredoc bodies are cut (they hold file contents)."""
    if "<<" in cmd:
        return cmd.split("\n")[0]
    return cmd.replace("\n", " ⏎ ")


raw = {"bash": 0, "claudeCode": 0, "claudeDesktop": 0}
bash, code, desk = [], [], []

for line in open(os.path.join(HOME, ".bash_history"), errors="replace"):
    line = line.rstrip("\n")
    if not line.strip():
        continue
    raw["bash"] += 1
    c = clean(line)
    if c:
        if bash and bash[-1][0] == c:
            bash[-1][1] += 1          # collapse consecutive repeats into a count
        else:
            bash.append([c, 1])

for f in sorted(glob.glob(os.path.join(HOME, ".claude/projects/**/*.jsonl"), recursive=True)):
    for line in open(f, errors="replace"):
        try:
            o = json.loads(line)
        except Exception:
            continue
        msg = o.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, list):
            continue
        for b in content:
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash":
                raw["claudeCode"] += 1
                c = clean(flatten((b.get("input") or {}).get("command", "")))
                if c:
                    code.append({"t": o.get("timestamp"), "c": c})

dc = os.path.join(HOME, ".claude-server-commander/claude_tool_call.log")
if os.path.exists(dc):
    for line in open(dc, errors="replace"):
        m = re.match(r"(\S+) \| (start_process|interact_with_process)\s*\| Arguments: (\{.*\})\s*$", line)
        if not m:
            continue
        try:
            a = json.loads(m.group(3))
        except Exception:
            continue
        cmd = a.get("command") or a.get("input") or ""
        if not isinstance(cmd, str) or not cmd:
            continue
        raw["claudeDesktop"] += 1
        c = clean(flatten(cmd))
        if c:
            desk.append({"t": m.group(1), "c": c})

code.sort(key=lambda x: x["t"] or "")
desk.sort(key=lambda x: x["t"] or "")
data = {
    "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    "raw": raw,
    "bash": bash,
    "claudeCode": code,
    "claudeDesktop": desk,
}
json.dump(data, open(OUT, "w"), ensure_ascii=False, indent=1)
print(f"wrote {os.path.relpath(OUT, ROOT)}: bash {sum(n for _, n in bash)}/{raw['bash']}, "
      f"claude code {len(code)}/{raw['claudeCode']}, claude desktop {len(desk)}/{raw['claudeDesktop']}")
