"""ASSONAM brand palette shared by backend-generated emails and documents.

CSS custom properties are not reliable in email clients, so backend templates
use these constants and inline styles. Keep this module the single source of
truth for the brand blue; success, warning and danger keep their own meaning.
"""

from __future__ import annotations

# Light theme
PRIMARY = "#1E3A8A"
PRIMARY_STRONG = "#162B66"
ON_PRIMARY = "#FFFFFF"
LOGO_BLUE = "#2446C7"
ACCENT_YELLOW = "#F5C227"
SUCCESS = "#0B6444"
SUCCESS_BG = "#E3F6EC"
BG = "#F5F7F7"
SURFACE = "#FFFFFF"
SURFACE_TINT = "#EEF1F9"
TEXT = "#152224"
TEXT_MUTED = "#52636B"
TEXT_SOFT = "#67777E"
BORDER = "#D9E0E2"
BORDER_STRONG = "#AEB9C4"

# Dark theme
DARK_BG = "#10131F"
DARK_SURFACE = "#181D2E"
DARK_SURFACE_TINT = "#222940"
DARK_BORDER = "#333C5C"
DARK_TEXT = "#EEF5F4"
DARK_TEXT_MUTED = "#C0CBDB"
DARK_PRIMARY = "#9DB4FF"
DARK_PRIMARY_STRONG = "#C4D2FF"
DARK_ON_PRIMARY = "#0F1A3D"
DARK_SUCCESS = "#7FE0B0"
DARK_SUCCESS_BG = "#153D2E"
