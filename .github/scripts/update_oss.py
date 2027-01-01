#!/usr/bin/env python3
"""Auto-update the Open Source Contributions table in README.md."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "SIVA-RAJA")
README_PATH = Path("README.md")
START_MARKER = "<!-- OSS_TABLE_START -->"
END_MARKER = "<!-- OSS_TABLE_END -->"

TABLE_HEADER = [
    "| S.no | Repository | Contribution | Pull Request |",
    "| :--- | :--- | :--- | :--- |",
]


def github_get(url: str) -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-updater",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def classify_pr(title: str, labels: list[str]) -> str:
    text = f"{title} {' '.join(labels)}".lower()
    if any(k in text for k in ("i18n", "l10n", "translat", "localiz", "locale", "tamil")):
        return "Localization"
    if re.match(r"^security(\(|:|\s)", text) or any(
        k in text for k in ("security", "vulnerabilit", "cve-", "xss", "csrf")
    ):
        return "Security"
    if re.match(r"^(fix|bugfix|hotfix)(\(|:|\s)", text) or any(
        k in text for k in ("crash", "typo", "error", "regression")
    ) or re.search(r"\b(bug(fix)?|fix(ed|es|ing)?)\b", text):
        return "Bug Fix"
    if re.match(r"^feat(ure)?(\(|:|\s)", text) or any(
        k in text for k in ("feature", "implement", "support ")
    ):
        return "Feature"
    if re.match(r"^docs?(\(|:|\s)", text) or any(
        k in text for k in ("documentation", "readme")
    ) or re.search(r"\bdocs?\b", text):
        return "Docs"
    if re.match(r"^tests?(\(|:|\s)", text) or any(
        k in text for k in ("pytest", "jest", "vitest", "cypress", "coverage")
    ) or re.search(r"\btests?\b", text):
        return "Tests"
    if re.match(r"^perf(\(|:|\s)", text) or any(
        k in text for k in ("performance", "optimiz")
    ):
        return "Performance"
    if re.match(r"^refactor(\(|:|\s)", text) or any(
        k in text for k in ("refactor", "cleanup", "clean up")
    ):
        return "Refactor"
    if re.match(r"^style(\(|:|\s)", text) or any(
        k in text for k in ("formatting", "lint", "prettier", "eslint")
    ):
        return "Style"
    if re.match(r"^(ci|build|deps)(\(|:|\s)", text) or any(
        k in text for k in ("workflow", "github actions", "pipeline", "dependenc", "dockerfile")
    ):
        return "CI / Build"
    if re.match(r"^chore(\(|:|\s)", text) or re.search(r"\bchore\b", text):
        return "Chore"
    return "Contribution"


def parse_row_cells(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", stripped)]


def extract_pr_url(row: str) -> str | None:
    match = re.search(r"\((https://github\.com/[^/]+/[^/]+/pull/\d+)\)", row)
    return match.group(1) if match else None


def main() -> None:
    content = README_PATH.read_text(encoding="utf-8")
    if START_MARKER not in content or END_MARKER not in content:
        raise SystemExit("OSS_TABLE markers not found in README.md")

    start_idx = content.index(START_MARKER) + len(START_MARKER)
    end_idx = content.index(END_MARKER)
    existing_block = content[start_idx:end_idx].strip()

    existing_rows: list[tuple[str, str, str]] = []
    seen_urls: set[str] = set()
    for line in existing_block.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = parse_row_cells(line)
        if not cells:
            continue
        first_lower = cells[0].lower()
        if first_lower in {"s.no", "repository"} or re.fullmatch(r":?-+:?", cells[0]):
            continue
        if len(cells) < 4:
            continue
        url = extract_pr_url(line)
        if url:
            seen_urls.add(url)
        if re.fullmatch(r"\d+\.?", cells[0]):
            repo_cell, contribution_cell, pr_cell = cells[1], cells[2], cells[3]
        else:
            # Legacy format: Repository | Contribution | Type | Pull Request
            repo_cell, contribution_cell, pr_cell = cells[0], cells[2], cells[3]
        existing_rows.append((repo_cell, contribution_cell, pr_cell))

    query = f"is:pr+is:merged+author:{USERNAME}+-user:{USERNAME}"
    api_url = f"https://api.github.com/search/issues?q={query}&sort=created&order=desc&per_page=100"

    try:
        data = github_get(api_url)
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"Skipping OSS update (API unavailable): {exc}")
        return

    new_rows: list[tuple[str, str, str]] = []
    for item in data.get("items", []):
        pr_url = item.get("html_url", "")
        if not pr_url or pr_url in seen_urls:
            continue
        repo_match = re.match(r"https://github\.com/([^/]+/[^/]+)/pull/(\d+)", pr_url)
        if not repo_match:
            continue
        repo_slug, pr_num = repo_match.groups()
        repo_url = f"https://github.com/{repo_slug}"
        labels = [lbl.get("name", "") for lbl in item.get("labels", [])]
        pr_type = classify_pr(item.get("title", ""), labels)
        new_rows.append(
            (
                f"[**{repo_slug}**]({repo_url})",
                pr_type,
                f"[`#{pr_num}` · Merged]({pr_url})",
            )
        )
        seen_urls.add(pr_url)

    all_rows = new_rows + existing_rows
    total = len(all_rows)
    formatted_rows = [
        f"| {total - idx}. | {repo} | {contribution} | {pr} |"
        for idx, (repo, contribution, pr) in enumerate(all_rows)
    ]
    new_block = "\n\n" + "\n".join(TABLE_HEADER + formatted_rows) + "\n\n"
    updated = content[:start_idx] + new_block + content[end_idx:]

    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")
        print(f"Updated README.md with {len(new_rows)} new PR(s).")
    else:
        print("OSS table already up to date.")


if __name__ == "__main__":
    main()
