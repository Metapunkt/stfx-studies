"""Compact, deterministic SVG rendering: ground rect + one run-length <path> per panel."""

from typing import List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape

import numpy as np

INDIGO = "#11182b"
CREAM = "#f2eee9"
HIGHLIGHT = "#d9a441"
LABEL_H = 18


def _runs_path(bits: np.ndarray, value: int = 1) -> str:
    parts: List[str] = []
    for y, row in enumerate(bits):
        x, n = 0, len(row)
        while x < n:
            if row[x] == value:
                s = x
                while x < n and row[x] == value:
                    x += 1
                parts.append(f"M{s} {y}h{x - s}v1h-{x - s}z")
            else:
                x += 1
    return "".join(parts)


def _panel(bits: np.ndarray, x: int, y: int, cell: int, palette: Tuple[str, str],
           label: str, highlight_rows: Sequence[int] = (), highlight_id: str = "") -> str:
    h, w = bits.shape
    out = [f'<g transform="translate({x} {y})">',
           f'<text x="0" y="13" font-family="sans-serif" font-size="12" fill="{palette[0]}">{escape(label)}</text>',
           f'<g transform="translate(0 {LABEL_H}) scale({cell})" shape-rendering="crispEdges">',
           f'<rect width="{w}" height="{h}" fill="{palette[0]}"/>',
           f'<path fill="{palette[1]}" d="{_runs_path(bits)}"/>']
    for i, r in enumerate(highlight_rows):
        hid = f' id="{highlight_id}"' if (i == 0 and highlight_id) else ""
        out.append(f'<rect{hid} class="highlight" data-row="{r}" x="0" y="{r}" width="{w}" height="1" '
                   f'fill="none" stroke="{HIGHLIGHT}" stroke-width="{max(0.5, 1.5 / cell):g}"/>')
    out.append("</g></g>")
    return "".join(out)


def _doc(width: int, height: int, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}"><title>{escape(title)}</title>'
            f'<rect width="{width}" height="{height}" fill="#ffffff"/>{body}</svg>\n')


def render_field(bits: np.ndarray, *, cell: int = 2, palette=(INDIGO, CREAM), label: str = "F",
                 highlight_row: Optional[int] = None) -> str:
    h, w = bits.shape
    hl = [highlight_row] if highlight_row is not None else []
    body = _panel(bits, 0, 0, cell, palette, label, hl, "C1-highlight" if hl else "")
    return _doc(w * cell, h * cell + LABEL_H, body, label)


def render_pair(study, *, cell: int = 2, gap: int = 16, highlight: bool = True) -> str:
    h, w = study.field.shape
    hl = [study.closure_row] if highlight else []
    pw = w * cell
    body = (_panel(study.field, 0, 0, cell, study.palette, "F", hl, "C1-highlight" if hl else "")
            + _panel(study.mirror, pw + gap, 0, cell, study.palette, "mirror F", hl))
    return _doc(2 * pw + gap, h * cell + LABEL_H, body, "F and mirror F")


def _bands(rows: Sequence[np.ndarray], total_h: int) -> np.ndarray:
    band = max(1, total_h // max(1, len(rows)))
    out = np.zeros((total_h, len(rows[0])), dtype=np.uint8)
    for i, r in enumerate(rows):
        out[i * band:(i + 1) * band] = r
    return out


def render_grid(study, *, cell: int = 2, gap: int = 16) -> str:
    h, w = study.field.shape
    r = study.closure_row
    twins_view = _bands([study.field[r]] + [study.field[t] for t in study.twin_rows], h)
    comp_view = _bands([study.field[r], study.mirror[r]], h)
    pw, ph = w * cell, h * cell + LABEL_H
    body = "".join([
        _panel(study.field, 0, 0, cell, study.palette, f"F (C1 = row {r})", [r], "C1-highlight"),
        _panel(study.mirror, pw + gap, 0, cell, study.palette, "mirror F", [r]),
        _panel(twins_view, 0, ph + gap, cell, study.palette,
               "C1, then its row twins " + ", ".join(str(t) for t in study.twin_rows)),
        _panel(comp_view, pw + gap, ph + gap, cell, study.palette, "C1 vs its complement (mirror row)"),
    ])
    return _doc(2 * pw + gap, 2 * ph + gap, body, "Ibeji 2x2 study")
