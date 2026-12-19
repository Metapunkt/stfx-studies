"""Run the bundled .stfx script through stfx-lang and materialise F for rendering."""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple, Union

import numpy as np
from stfx_core import address_to_index, expand_seed_matrix
from stfx_lang import run_file

EXAMPLE_PATH = Path(__file__).parent / "examples" / "v1_adire_d3.stfx"
INDIGO_DEFAULT = "#11182b"
CREAM_DEFAULT = "#f2eee9"


@dataclass(frozen=True)
class AdireStudy:
    field: np.ndarray           # F as 0/1 bits
    mirror: np.ndarray          # mirror F (bitwise complement)
    closure_row: int            # row index of C1
    twin_rows: Tuple[int, ...]  # row indices of the Ibeji twins of C1
    palette: Tuple[str, str]    # (bit 0 colour, bit 1 colour)
    title: str


def load_study(path: Union[str, Path] = EXAMPLE_PATH, field_name: str = "F",
               closure_name: str = "C1") -> AdireStudy:
    result = run_file(path, emit_log=False)
    spec = result.fields[field_name]
    field = np.asarray(expand_seed_matrix(spec.seed_matrix.tolist(), spec.depth), dtype=np.uint8)
    if field.shape != spec.shape:
        raise ValueError(f"materialised shape {field.shape} != declared {spec.shape}")
    closure = result.closures[closure_name]
    row = int(closure.row_index)
    if not np.array_equal(field[row], np.asarray(closure.bits, dtype=np.uint8)):
        raise ValueError("materialised field disagrees with stfx-lang closure bits")
    twins: List[int] = []
    tw = result.twins.get(closure_name)
    if tw is not None:
        twins = [address_to_index(a, base=spec.rows) for a in tw.twin_addresses]
    palette = (INDIGO_DEFAULT, CREAM_DEFAULT)
    for rnd in result.renders:
        if rnd.target == closure_name and 0 in rnd.palette and 1 in rnd.palette:
            palette = (rnd.palette[0], rnd.palette[1])
    return AdireStudy(field=field, mirror=(1 - field).astype(np.uint8), closure_row=row,
                      twin_rows=tuple(twins), palette=palette,
                      title=result.script.metadata.title or "")
