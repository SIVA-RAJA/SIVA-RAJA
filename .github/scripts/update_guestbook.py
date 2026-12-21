#!/usr/bin/env python3
"""Append a sanitized visitor ping from a GitHub Issue to pings.log and README.md."""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path

PINGS_LOG = Path("pings.log")
README_PATH = Path("README.md")
START_MARKER = "<!-- PINGS_START -->"
END_MARKER = "<!-- PINGS_END -->"
MAX_LINES = 3


def extract_message(body: str, title: str) -> str:
    # GitHub Issue Form renders sections like: ### Message\n\n<value>
    match = re.search(r"###\s*Message\s*\n+(.+)", body, re.DOTALL | re.IGNORECASE)
    raw = match.group(1) if match else body
    if not raw.strip():
        raw = re.sub(r"^\[ping\]\s*", "", title, flags=re.IGNORECASE)

    # Strip HTML tags, markdown links/images, backticks, and collapse whitespace
    cleaned = re.sub(r"<[^>]+>", "", raw)
    cleaned = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", cleaned)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cleaned)
    cleaned = cleaned.replace("`", "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:100]


def main() -> None:
    author = os.environ.get("ISSUE_AUTHOR", "visitor").strip()
    author = re.sub(r"[^A-Za-z0-9_-]", "", author) or "visitor"
    body = os.environ.get("ISSUE_BODY", "")
    title = os.environ.get("ISSUE_TITLE", "")

    message = extract_message(body, title)
    if not message:
        print("Empty ping message; skipping.")
        return

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entry = f"[{date_str}] @{author}: {message}"

    existing = []
    if PINGS_LOG.exists():
        existing = [
            ln.rstrip("\n")
            for ln in PINGS_LOG.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
    existing.append(entry)
    PINGS_LOG.write_text("\n".join(existing) + "\n", encoding="utf-8")

    readme = README_PATH.read_text(encoding="utf-8")
    if START_MARKER not in readme or END_MARKER not in readme:
        raise SystemExit("PINGS markers not found in README.md")

    start_idx = readme.index(START_MARKER) + len(START_MARKER)
    end_idx = readme.index(END_MARKER)

    tail_lines = existing[-MAX_LINES:]
    block = "\n```text\n" + "\n".join(tail_lines) + "\n```\n"
    updated = readme[:start_idx] + block + readme[end_idx:]
    README_PATH.write_text(updated, encoding="utf-8")
    print(f"Logged ping from @{author}")


if __name__ == "__main__":
    main()
