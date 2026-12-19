"""Write the adire study SVGs to an output directory."""

import argparse
import hashlib
from pathlib import Path
from typing import Optional, Sequence

from .study import EXAMPLE_PATH, load_study
from .svg import render_field, render_grid, render_pair


def build_outputs(script=EXAMPLE_PATH, cell: int = 2, highlight: bool = True):
    s = load_study(script)
    return {
        "adire_field.svg": render_field(s.field, cell=cell, palette=s.palette, label="F",
                                        highlight_row=s.closure_row if highlight else None),
        "adire_pair.svg": render_pair(s, cell=cell, highlight=highlight),
        "adire_ibeji_grid.svg": render_grid(s, cell=cell),
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="stfx-study-adire",
                                description="Render the adire visual study (non-canonical) as SVG.")
    p.add_argument("-o", "--out", default="adire-out", help="output directory")
    p.add_argument("--script", default=str(EXAMPLE_PATH), help=".stfx script to render")
    p.add_argument("--cell", type=int, default=2, help="pixels per field cell")
    p.add_argument("--no-highlight", action="store_true", help="omit the C1 row highlight")
    a = p.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, svg in build_outputs(a.script, a.cell, not a.no_highlight).items():
        data = svg.encode("utf-8")
        (out / name).write_bytes(data)
        print(f"{out / name}  {len(data)} bytes  sha256 {hashlib.sha256(data).hexdigest()[:16]}")
    return 0
