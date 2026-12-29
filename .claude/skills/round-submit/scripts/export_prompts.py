#!/usr/bin/env python3
"""Write prompts.txt from this folder's Claude Code transcripts, word for word."""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

# Context added by the editor or app, not typed by the user.
ADDED = re.compile(
    r"<(system-reminder|ide_opened_file|ide_selection|ide_diagnostics)\b[^>]*>.*?</\1>",
    re.S,
)


def text_of(content):
    if isinstance(content, str):
        return content
    parts = []
    for block in content or []:
        if block.get("type") == "text":
            parts.append(block["text"])
        elif block.get("type") in ("image", "document"):
            parts.append(f"[{block['type']} attached]")
    return "\n".join(parts)


def prompt_in(entry):
    if entry.get("isMeta") or entry.get("isSidechain") or entry.get("isCompactSummary"):
        return None
    if (entry.get("origin") or {}).get("kind", "human") != "human":
        return None
    if entry.get("type") == "user" and "toolUseResult" not in entry:
        content = entry["message"]["content"]
        if isinstance(content, list) and any(b.get("type") == "tool_result" for b in content):
            return None
        text = text_of(content)
    elif (entry.get("attachment") or {}).get("type") == "queued_command":
        # A message sent while Claude was still working.
        attachment = entry["attachment"]
        if (attachment.get("origin") or {}).get("kind", "human") != "human":
            return None
        if attachment.get("commandMode", "prompt") != "prompt":
            return None
        text = text_of(attachment.get("prompt"))
    else:
        return None
    text = ADDED.sub("", text).strip()
    if text.startswith(("<local-command-", "[Request interrupted")):
        return None
    command = re.search(r"<command-name>(.*?)</command-name>", text, re.S)
    if command:
        args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
        text = f"{command[1].strip()} {args[1].strip() if args else ''}".strip()
    return text or None


def when(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--since", required=True, type=when, help="ISO time; earlier prompts are left out")
    ap.add_argument("--out", default="prompts.txt", type=Path)
    ap.add_argument("--force", action="store_true", help="overwrite an existing file")
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[4]
    folder = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root))
    if args.out.exists() and not args.force:
        sys.exit(f"{args.out} exists; use --force to overwrite it")

    found, skipped = {}, 0
    for path in folder.glob("*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                skipped += 1
                continue
            text = prompt_in(entry)
            if text and entry.get("timestamp") and when(entry["timestamp"]) >= args.since:
                # A resumed session can repeat an entry, so key on its id.
                found[entry.get("uuid")] = (when(entry["timestamp"]), text)
    if skipped:
        print(f"warning: {skipped} unreadable transcript lines", file=sys.stderr)
    if not found:
        sys.exit(f"no prompts found in {folder} since {args.since}")
    prompts = [text for _, text in sorted(found.values())]
    args.out.write_text(
        "\n\n".join(f"=== PROMPT {i} ===\n{t}" for i, t in enumerate(prompts, 1)) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {len(prompts)} prompts to {args.out}")


if __name__ == "__main__":
    main()
