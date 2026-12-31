"""
OVERLAY STUDIO - design system (single source of visual truth)
NOTE FOR FUTURE AI / DEVELOPERS (Rule 4):
All colors, type, spacing, and component styles live here. UI modules import
from this file — never hardcode hex values elsewhere. Palette per
docs/05-design-direction.md ("night workbench" + craft-floor rules).
"""

# ---------------------------------------------------------------- palette
CANVAS      = "#101218"   # app background
SURFACE     = "#161923"   # cards, panels
SURFACE_2   = "#1d212e"   # elevated: hover, popovers
INSET       = "#0b0d13"   # inputs, preview wells (darker = inset)
FG          = "#f2f3f7"   # primary text
FG_2        = "#9aa0b2"   # secondary text
FG_3        = "#5d6375"   # muted text
BORDER      = "#262a38"   # standard border (solid, not rgba — Qt QSS quirk)
BORDER_HI   = "#3a4054"   # emphasized border
ACCENT      = "#e8b64c"   # brass/amber — the ONE accent (creation, primary)
ACCENT_DIM  = "#a5823a"
ON          = "#4ade80"   # running / enabled
SUCCESS     = "#2ecc71"   # validation / operation success
ERROR       = "#f87171"   # errors

# Per-overlay identity colors (used in preview frames + category chips)
THEME_COLORS = {
    "christmas-ground": "#7db4d8",
    "coding-ground":    "#00c46a",
    "halloween-ground": "#c98a3d",
    "minecraft-ground": "#7aa944",
    "newyear-ground":   "#d4a946",
    "spring-ground":    "#93c464",
}

# ---------------------------------------------------------------- type scale (ratio ~1.25, base 13)
F_DISPLAY  = ("Segoe UI", 24, 700)
F_H1       = ("Segoe UI", 19, 700)
F_H2       = ("Segoe UI", 15, 600)
F_BODY     = ("Segoe UI", 13, 400)
F_BODY_MED = ("Segoe UI", 13, 600)
F_CAPTION  = ("Segoe UI", 11, 500)
F_MICRO    = ("Segoe UI", 10, 600)
F_MONO     = ("Consolas", 12, 400)

# ---------------------------------------------------------------- spacing scale (4px base)
S1, S2, S3, S4, S5, S6, S8 = 4, 8, 12, 16, 20, 24, 32
