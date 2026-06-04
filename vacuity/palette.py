"""Single source of truth for severity and confidence colour codes (+ CLI glyphs).

Both the LaTeX report (``report_tex.py``) and the terminal CLI (``cli.py``) import
from here, so a severity or a confidence band is coloured identically everywhere and
there is exactly **one** place to change a colour.
"""

from __future__ import annotations

from .findings import Severity

# --- severity: (HTML hex, LaTeX colour-name, terminal glyph) per level ----------
SEVERITY = {
    "CRITICAL": ("B00020", "critRed",    "✖ CRIT"),
    "HIGH":     ("C8500A", "highOrange", "▲ HIGH"),
    "MEDIUM":   ("9A7B00", "medAmber",   "● MED "),
    "LOW":      ("555555", "lowGray",    "· LOW "),
    "INFO":     ("777777", "infoGray",   "  info"),
}

# --- confidence: one banding rule, one (hex, LaTeX colour-name) per band ---------
CONFIDENCE = {
    "high":   ("1B7F3B", "confHigh"),
    "medium": ("9A7B00", "confMed"),
    "low":    ("888888", "confLow"),
}

# --- report accent + typography colours ------------------------------------------
# leanink/fileink colour the \leanid and \filename macros; linknavy/linkurl colour
# hyperref links so cross-references and the table of contents are visibly clickable.
ACCENT = {
    "okGreen": "1B7F3B", "panelbg": "F4F4F6",
    "leanink": "263A8C", "fileink": "2C6E72",
    "linknavy": "1A3D7C", "linkurl": "7A2E8A",
}


def confidence_band(c: float | None) -> str:
    """Map a 0..1 confidence to a band. ``high`` >= 0.8, ``medium`` >= 0.5, else ``low``."""
    if c is None:
        return "medium"
    if c >= 0.8:
        return "high"
    if c >= 0.5:
        return "medium"
    return "low"


def sev_tex(label: str) -> str:
    return SEVERITY.get(label, SEVERITY["LOW"])[1]


def conf_tex(band: str) -> str:
    return CONFIDENCE.get(band, CONFIDENCE["medium"])[1]


def glyph(severity: Severity) -> str:
    return SEVERITY.get(severity.label, SEVERITY["INFO"])[2]


def latex_color_defs() -> str:
    """All ``\\definecolor`` lines (severity + confidence + accents) for the preamble."""
    lines = [rf"\definecolor{{{name}}}{{HTML}}{{{hexv}}}"
             for (hexv, name, _glyph) in SEVERITY.values()]
    lines += [rf"\definecolor{{{name}}}{{HTML}}{{{hexv}}}"
              for (hexv, name) in CONFIDENCE.values()]
    lines += [rf"\definecolor{{{name}}}{{HTML}}{{{hexv}}}" for name, hexv in ACCENT.items()]
    return "\n".join(lines)
