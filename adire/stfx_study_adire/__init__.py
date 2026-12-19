"""stfx_study_adire: non-canonical SVG visual study of an STFX field (adire palette)."""

from .study import AdireStudy, load_study, EXAMPLE_PATH
from .svg import INDIGO, CREAM, render_pair, render_grid, render_field

__all__ = ["AdireStudy", "load_study", "EXAMPLE_PATH", "INDIGO", "CREAM",
           "render_pair", "render_grid", "render_field"]
__version__ = "0.1.0"
