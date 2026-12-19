# stfx-studies

Non-canonical toy implementations, conceptual probes, and sketches around **STFX (Seed To Field Expansion)**.

STFX is Ayodele Arigbabu's artistic-research formalism, inspired by Moyo Okediji's *Artrithmetic*. The canonical specs, kernel (`stfx-core`), language (`stfx-lang`), and mapper live in **[Metapunkt/stfx](https://github.com/Metapunkt/stfx)**. Nothing here is canonical: these studies may simplify or diverge from the canonical XNOR-Kronecker / Ìbejì algebra, and they live here so `Metapunkt/stfx` stays strictly canonical.

## Contents

### `noughts-and-crosses/`

A small reference harness (package `stfx-harness-noc`) showing the five STFX stages (**Seed → Declared rules → Field → Closure → Audited trace**) on a tiny, fully enumerable domain: noughts and crosses (tic-tac-toe).

- Expands legal board states under declared rulesets (`FORWARD`, `RESEED`, and `MEMORY` for "forward remembrance") with explicit exclusion rules (`X0`–`X3`).
- Records the chosen path plus every excluded branch and its rule ID, with an independent JSON trace auditor.
- Includes an optional bridge to Open Closure (`oc_bridge.py`).

It does **not** implement the canonical algebra. Its internal Python package is imported as `stfx` for historical reasons; it is unrelated to `stfx-core`.

Run the demo and tests (Python 3.9+):

```bash
cd noughts-and-crosses
python -m venv .venv && source .venv/bin/activate
pip install -e . pytest
python demo.py
pytest tests -v
```

See [`noughts-and-crosses/README.md`](noughts-and-crosses/README.md) for details.

### `adire/`

A **non-canonical visual study** (package `stfx-study-adire`). It runs `v1_adire_d3.stfx` through `stfx-lang` and writes deterministic SVGs of the 256×256 field `F`, `mirror F`, and a labelled 2×2 Ìbejì grid in the E-B Àdìrẹ palette, with closure row C1 (row 177) outlined. SVG only; it needs `stfx-core` and `stfx-lang` from `Metapunkt/stfx`. See [`adire/README.md`](adire/README.md).

## Licence

MIT. See [LICENSE](LICENSE).
