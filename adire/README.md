# adire/ — a non-canonical visual study

> **Non-canonical.** This is a visual study, not part of STFX's canonical kernel, language, or spec. It renders output from the canonical tools and defines nothing new.

`stfx-study-adire` runs the bundled script `stfx_study_adire/examples/v1_adire_d3.stfx` through `stfx-lang`, materialises the 256×256 field `F` with `stfx-core`, and writes deterministic SVGs in the Àdìrẹ palette from Appendix E-B (`#11182b` indigo ground, `#f2eee9` cream resist):

- `adire_field.svg`: `F`, with closure row **C1 (row 177)** outlined.
- `adire_pair.svg`: `F` beside `mirror F` (its exact bitwise complement), with C1 outlined.
- `adire_ibeji_grid.svg`: a labelled 2×2 grid of `F`, `mirror F`, C1 stacked with its four row twins, and C1 beside its complement row.

Each panel is a ground `<rect>` plus one run-length `<path>`, so files stay small and crisp. Only the Python standard library plus `stfx-core` and `stfx-lang` (and their `numpy` dependency) are used; there is no Pillow or matplotlib. Generated SVGs are not committed.

## Use

```bash
pip install -e <path-to-Metapunkt/stfx> -e <path-to-Metapunkt/stfx>/lang
pip install -e adire pytest
stfx-study-adire -o adire-out --cell 2      # or: python -m stfx_study_adire
pytest adire/tests -v
```

Options: `--cell N` (pixels per cell), `--script PATH`, `--no-highlight`.
