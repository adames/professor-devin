#!/usr/bin/env python3
"""Print the terminal otter as an SVG. Pass --dark for light pixels on dark pages."""

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "dojo"))

from dojo import OTTER_LARGE_UNICODE  # noqa: E402

INK = {"light": "#1b1b1f", "dark": "#e6edf3"}
HALF_BLOCK_PIXELS = {" ": "00", "▀": "10", "▄": "01", "█": "11"}


def render_otter_svg(art, theme="light"):
    width = max(map(len, art))
    height = len(art) * 2
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}"',
        f'     width="{2 * width}" height="{2 * height}" shape-rendering="crispEdges">',
        "  <title>PROF DEVIN above a stack of books, next to an otter with a laptop</title>",
        f'  <g fill="{INK[theme]}">',
    ]
    for row, line in enumerate(art):
        cells = [HALF_BLOCK_PIXELS[char] for char in line]
        for half in range(2):
            pixels = "".join(cell[half] for cell in cells)
            y = 2 * row + half
            for run in re.finditer("1+", pixels):
                lines.append(f'    <rect x="{run.start()}" y="{y}" width="{len(run[0])}" height="1"/>')
    lines.extend(["  </g>", "</svg>"])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    theme = "dark" if "--dark" in sys.argv[1:] else "light"
    sys.stdout.write(render_otter_svg(OTTER_LARGE_UNICODE, theme))
