#!/usr/bin/env python3
"""Advance Conway's Game of Life by 1 generation and render dark/light SVGs."""

from __future__ import annotations

import json
from pathlib import Path

ASSETS_DIR = Path("assets")
STATE_PATH = ASSETS_DIR / "life_state.json"
WIDTH = 64
HEIGHT = 12


def initial_grid() -> list[list[int]]:
    grid = [[0] * WIDTH for _ in range(HEIGHT)]
    # Gosper-inspired glider + oscillators spaced across the 64x12 toroidal grid
    patterns = [
        # Glider at (2, 2)
        [(2, 3), (3, 4), (4, 2), (4, 3), (4, 4)],
        # Lightweight spaceship (LWSS) at (2, 18)
        [(2, 19), (2, 22), (3, 23), (4, 19), (4, 23), (5, 20), (5, 21), (5, 22), (5, 23)],
        # R-pentomino at (4, 36)
        [(4, 37), (4, 38), (5, 36), (5, 37), (6, 37)],
        # Beacon at (3, 52)
        [(3, 52), (3, 53), (4, 52), (5, 55), (6, 54), (6, 55)],
    ]
    for cells in patterns:
        for r, c in cells:
            grid[r % HEIGHT][c % WIDTH] = 1
    return grid


def step_grid(grid: list[list[int]]) -> list[list[int]]:
    nxt = [[0] * WIDTH for _ in range(HEIGHT)]
    for r in range(HEIGHT):
        for c in range(WIDTH):
            neighbors = 0
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    neighbors += grid[(r + dr) % HEIGHT][(c + dc) % WIDTH]
            if grid[r][c] == 1:
                nxt[r][c] = 1 if neighbors in (2, 3) else 0
            else:
                nxt[r][c] = 1 if neighbors == 3 else 0
    return nxt


def render_svg(grid: list[list[int]], generation: int, theme: str) -> str:
    if theme == "dark":
        bg = "#0d1117"
        border = "#21262d"
        dead = "#161b22"
        alive = "#3fb950"
        text = "#8b949e"
    else:
        bg = "#ffffff"
        border = "#e1e4e8"
        dead = "#f0f2f4"
        alive = "#1a7f37"
        text = "#57606a"

    cell = 10
    gap = 2
    pad_x = 16
    pad_y = 14
    svg_w = pad_x * 2 + WIDTH * (cell + gap) - gap
    svg_h = pad_y * 2 + HEIGHT * (cell + gap) - gap + 18

    rects: list[str] = []
    alive_count = 0
    for r in range(HEIGHT):
        for c in range(WIDTH):
            x = pad_x + c * (cell + gap)
            y = pad_y + r * (cell + gap)
            is_alive = grid[r][c] == 1
            if is_alive:
                alive_count += 1
            fill = alive if is_alive else dead
            rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{fill}"/>')

    label_y = svg_h - 10
    rects_str = "\n    ".join(rects)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}" role="img" aria-label="Conway's Game of Life generation {generation}">
  <rect width="{svg_w}" height="{svg_h}" rx="6" fill="{bg}" stroke="{border}" stroke-width="1"/>
  <g>
    {rects_str}
  </g>
  <text x="{pad_x}" y="{label_y}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11" fill="{text}">./run_life.sh · gen #{generation} · alive {alive_count}</text>
  <text x="{svg_w - pad_x}" y="{label_y}" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11" fill="{text}">Conway's Game of Life (1 tick/day)</text>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if STATE_PATH.exists():
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        grid = state["grid"]
        generation = int(state["generation"]) + 1
        grid = step_grid(grid)
        # Re-seed if grid ever reaches total extinction
        if sum(sum(row) for row in grid) == 0:
            grid = initial_grid()
    else:
        grid = initial_grid()
        generation = 1

    STATE_PATH.write_text(
        json.dumps({"generation": generation, "grid": grid}), encoding="utf-8"
    )
    (ASSETS_DIR / "life-dark.svg").write_text(
        render_svg(grid, generation, "dark"), encoding="utf-8"
    )
    (ASSETS_DIR / "life-light.svg").write_text(
        render_svg(grid, generation, "light"), encoding="utf-8"
    )
    print(f"Rendered Conway's Game of Life generation #{generation}")


if __name__ == "__main__":
    main()
