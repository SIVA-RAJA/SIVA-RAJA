#!/usr/bin/env python3
"""Generate dark & light monochrome terminal-style system card SVGs."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "SIVA-RAJA")
ASSETS_DIR = Path("assets")


def github_get(url: str) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-system-card",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_stats() -> dict:
    stats = {
        "repos": "—",
        "stars": "—",
        "merged_prs": "3+",
        "followers": "—",
        "languages": ["Python", "Django", "PostgreSQL"],
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }
    try:
        user = github_get(f"https://api.github.com/users/{USERNAME}")
        stats["repos"] = str(user.get("public_repos", "—"))
        stats["followers"] = str(user.get("followers", "—"))

        repos = github_get(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner"
        )
        total_stars = 0
        lang_counts: dict[str, int] = {}
        for repo in repos:
            if repo.get("fork"):
                continue
            total_stars += int(repo.get("stargazers_count", 0))
            lang = repo.get("language")
            if lang:
                lang_counts[lang] = lang_counts.get(lang, 0) + 1
        stats["stars"] = str(total_stars)
        if lang_counts:
            top = sorted(lang_counts.items(), key=lambda x: (-x[1], x[0]))[:4]
            stats["languages"] = [name for name, _ in top]

        prs = github_get(
            f"https://api.github.com/search/issues?q=is:pr+is:merged+author:{USERNAME}+-user:{USERNAME}&per_page=1"
        )
        stats["merged_prs"] = str(prs.get("total_count", "3"))
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        print(f"Using fallback stats (API unavailable): {exc}")
    return stats


def render_svg(stats: dict, theme: str) -> str:
    if theme == "dark":
        bg = "#0d1117"
        panel = "#161b22"
        border = "#30363d"
        fg = "#c9d1d9"
        muted = "#8b949e"
        accent = "#3fb950"
        key_col = "#79c0ff"
    else:
        bg = "#ffffff"
        panel = "#f6f8fa"
        border = "#d0d7de"
        fg = "#24292f"
        muted = "#57606a"
        accent = "#1a7f37"
        key_col = "#0969da"

    langs = escape(" · ".join(stats["languages"]))
    repos = escape(stats["repos"])
    stars = escape(stats["stars"])
    prs = escape(stats["merged_prs"])
    followers = escape(stats["followers"])
    updated = escape(stats["updated"])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="820" height="196" viewBox="0 0 820 196" role="img" aria-label="SIVA-RAJA system status card">
  <rect width="820" height="196" rx="8" fill="{bg}" stroke="{border}" stroke-width="1"/>
  <rect x="1" y="1" width="818" height="30" rx="7" fill="{panel}"/>
  <line x1="0" y1="31" x2="820" y2="31" stroke="{border}" stroke-width="1"/>
  <circle cx="18" cy="16" r="4.5" fill="{border}"/>
  <circle cx="34" cy="16" r="4.5" fill="{border}"/>
  <circle cx="50" cy="16" r="4.5" fill="{accent}"/>
  <text x="70" y="20" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12" fill="{muted}">{escape(USERNAME.lower())}@github — neofetch --telemetry</text>
  <text x="802" y="20" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11" fill="{muted}">sync {updated}</text>

  <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="13">
    <text x="24" y="60" fill="{accent}" font-weight="600">● SYSTEM ONLINE</text>
    <text x="24" y="84" fill="{muted}">HOST</text>
    <text x="120" y="84" fill="{fg}">github.com/{escape(USERNAME)}</text>

    <text x="24" y="108" fill="{muted}">STACK</text>
    <text x="120" y="108" fill="{fg}">{langs}</text>

    <text x="24" y="132" fill="{muted}">KERNEL</text>
    <text x="120" y="132" fill="{fg}">Linux · Python · Django/DRF · PostgreSQL</text>

    <text x="24" y="156" fill="{muted}">LOCALE</text>
    <text x="120" y="156" fill="{fg}">en_US · ta_IN (தமிழ்)</text>

    <line x1="485" y1="46" x2="485" y2="176" stroke="{border}" stroke-width="1"/>

    <text x="510" y="60" fill="{key_col}" font-weight="600">TELEMETRY</text>

    <text x="510" y="86" fill="{muted}">PUBLIC REPOS</text>
    <text x="796" y="86" text-anchor="end" fill="{fg}" font-weight="600">{repos}</text>

    <text x="510" y="110" fill="{muted}">UPSTREAM MERGED PRS</text>
    <text x="796" y="110" text-anchor="end" fill="{accent}" font-weight="600">{prs}</text>

    <text x="510" y="134" fill="{muted}">STARS EARNED</text>
    <text x="796" y="134" text-anchor="end" fill="{fg}" font-weight="600">{stars}</text>

    <text x="510" y="158" fill="{muted}">FOLLOWERS</text>
    <text x="796" y="158" text-anchor="end" fill="{fg}" font-weight="600">{followers}</text>
  </g>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    stats = fetch_stats()
    (ASSETS_DIR / "system-card-dark.svg").write_text(
        render_svg(stats, "dark"), encoding="utf-8"
    )
    (ASSETS_DIR / "system-card-light.svg").write_text(
        render_svg(stats, "light"), encoding="utf-8"
    )
    print("Generated assets/system-card-dark.svg and assets/system-card-light.svg")


if __name__ == "__main__":
    main()
