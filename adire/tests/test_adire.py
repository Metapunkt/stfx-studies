import hashlib
import xml.etree.ElementTree as ET

import numpy as np
import pytest
from stfx_lang import check_script, parse_script, run_file

from stfx_study_adire import CREAM, EXAMPLE_PATH, INDIGO, load_study, render_grid, render_pair
from stfx_study_adire.cli import build_outputs, main

NS = "{http://www.w3.org/2000/svg}"


@pytest.fixture(scope="module")
def study():
    return load_study()


def test_example_parses_validates_and_runs():
    text = EXAMPLE_PATH.read_text(encoding="utf-8")
    assert check_script(parse_script(text, filename=str(EXAMPLE_PATH))) == []
    res = run_file(EXAMPLE_PATH)
    assert res.fields["F"].shape == (256, 256)
    assert res.closures["C1"].row_index == 177


def test_study_shape_and_closure(study):
    assert study.field.shape == (256, 256)
    assert study.closure_row == 177
    assert study.palette == (INDIGO, CREAM)
    assert len(study.twin_rows) == 4


def test_mirror_is_exact_bitwise_complement(study):
    assert np.array_equal(study.field ^ study.mirror, np.ones((256, 256), dtype=np.uint8))
    assert set(np.unique(study.field).tolist()) <= {0, 1}


def test_deterministic_bytes():
    a = {k: hashlib.sha256(v.encode()).hexdigest() for k, v in build_outputs().items()}
    b = {k: hashlib.sha256(v.encode()).hexdigest() for k, v in build_outputs().items()}
    assert a == b and len(a) == 3


@pytest.mark.parametrize("cell", [1, 2, 3])
def test_pair_svg_structure(study, cell):
    svg = render_pair(study, cell=cell)
    root = ET.fromstring(svg)
    assert root.tag == NS + "svg"
    assert int(root.get("width")) == 2 * 256 * cell + 16
    assert int(root.get("height")) == 256 * cell + 18
    assert INDIGO in svg and CREAM in svg
    hl = [e for e in root.iter(NS + "rect") if e.get("class") == "highlight"]
    assert hl and all(e.get("data-row") == "177" for e in hl)
    assert any(e.get("id") == "C1-highlight" for e in hl)


def test_pair_without_highlight(study):
    assert "highlight" not in render_pair(study, highlight=False)


def test_grid_svg_structure(study):
    root = ET.fromstring(render_grid(study))
    texts = [t.text for t in root.iter(NS + "text")]
    assert len(texts) == 4 and "mirror F" in texts
    assert sum(1 for _ in root.iter(NS + "path")) == 4


def _decode(d):
    grid = np.zeros((256, 256), dtype=np.uint8)
    for seg in d.split("M")[1:]:
        xy, rest = seg.split("h", 1)
        x, y = map(int, xy.split())
        w = int(rest.split("v")[0])
        grid[y, x:x + w] = 1
    return grid


def test_path_runs_reconstruct_field_and_mirror(study):
    paths = list(ET.fromstring(render_pair(study, highlight=False)).iter(NS + "path"))
    assert np.array_equal(_decode(paths[0].get("d")), study.field)
    assert np.array_equal(_decode(paths[1].get("d")), study.mirror)


def test_svg_is_compact(study):
    assert len(render_pair(study).encode()) < 400_000


def test_cli_writes_outputs(tmp_path):
    assert main(["-o", str(tmp_path)]) == 0
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == ["adire_field.svg", "adire_ibeji_grid.svg", "adire_pair.svg"]
    for p in tmp_path.iterdir():
        ET.fromstring(p.read_bytes())
