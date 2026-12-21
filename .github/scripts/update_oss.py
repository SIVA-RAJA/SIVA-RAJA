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
    "| Repository | Contribution | Type | Pull Request |",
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
    if re.match(r"^(fix|bugfix|hotfix)(\(|:|\s)", text) or any(
        k in text for k in ("bug", "fix ", "crash", "typo", "error")
    ):
        return "Bug Fix"
    if re.match(r"^feat(\(|:|\s)", text) or any(
        k in text for k in ("feature", "implement", "support ")
    ):
        return "Feature"
    if re.match(r"^docs?(\(|:|\s)", text) or any(
        k in text for k in ("documentation", "readme", "docs")
    ):
        return "Docs"
    if re.match(r"^perf(\(|:|\s)", text) or any(
        k in text for k in ("performance", "optimiz")
    ):
        return "Performance"
    if re.match(r"^refactor(\(|:|\s)", text) or "refactor" in text:
        return "Refactor"
    if re.match(r"^tests?(\(|:|\s)", text) or "unit test" in text:
        return "Tests"
    return "Contribution"


def clean_title(title: str) -> str:
    title = re.sub(r"\s+", " ", title).strip()
    return title.replace("|", "\\|")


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

    existing_rows: list[str] = []
    seen_urls: set[str] = set()
    for line in existing_block.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        if line.startswith("| Repository") or line.startswith("| :---"):
            continue
        url = extract_pr_url(line)
        if url:
            seen_urls.add(url)
        existing_rows.append(line)

    query = f"is:pr+is:merged+author:{USERNAME}+-user:{USERNAME}"
    api_url = f"https://api.github.com/search/issues?q={query}&sort=created&order=desc&per_page=100"

    try:
        data = github_get(api_url)
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"Skipping OSS update (API unavailable): {exc}")
        return

    new_rows: list[str] = []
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
        title = clean_title(item.get("title", ""))
        row = (
            f"| [**{repo_slug}**]({repo_url}) | {title} | "
            f"{pr_type} | [`#{pr_num}` · Merged]({pr_url}) |"
        )
        new_rows.append(row)
        seen_urls.add(pr_url)

    all_rows = new_rows + existing_rows
    new_block = "\n\n" + "\n".join(TABLE_HEADER + all_rows) + "\n\n"
    updated = content[:start_idx] + new_block + content[end_idx:]

    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")
        print(f"Updated README.md with {len(new_rows)} new PR(s).")
    else:
        print("OSS table already up to date.")


if __name__ == "__main__":
    main()
