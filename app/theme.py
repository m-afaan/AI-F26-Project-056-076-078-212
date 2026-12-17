"""SmartShield Visual Design System — Colors, Typography, and TTK Styling."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk

# ── Core Palette (Endpoint Security Dark Theme) ─────────────────────────────
BG_APP = "#0F141B"          # Main workspace background (deep charcoal-navy)
BG_SIDEBAR = "#0B0F15"      # Darker navigation rail
BG_SURFACE = "#161D27"      # Primary card / panel surface
BG_SURFACE_ALT = "#1C2532"  # Elevated / hover / table header surface
BG_INPUT = "#111720"        # Recessed input field background

BORDER_SUBTLE = "#243041"   # Subtle hairline card borders
BORDER_STRONG = "#334155"   # Active / control borders

ACCENT_PRIMARY = "#2563EB"  # Enterprise blue
ACCENT_HOVER = "#1D4ED8"    # Darker blue hover
ACCENT_SOFT = "#172554"     # Muted blue tint for active states
ACCENT_CYAN = "#0EA5E9"     # Technical cyan secondary accent

RISK_LOW = "#10B981"
RISK_LOW_BG = "#0D2620"
RISK_MED = "#F59E0B"
RISK_MED_BG = "#2B2110"
RISK_HIGH = "#EF4444"
RISK_HIGH_BG = "#2C1418"

TEXT_PRIMARY = "#F1F5F9"
TEXT_SECONDARY = "#94A3B8"
TEXT_MUTED = "#64748B"

# ── Typography ──────────────────────────────────────────────────────────────
FONT_FAMILY = "Segoe UI" if sys.platform == "win32" else "Helvetica"
FONT_MONO = "Consolas" if sys.platform == "win32" else "Courier"

FONT_TITLE = (FONT_FAMILY, 16, "bold")
FONT_H2 = (FONT_FAMILY, 12, "bold")
FONT_H3 = (FONT_FAMILY, 10, "bold")
FONT_BODY = (FONT_FAMILY, 10)
FONT_BODY_BOLD = (FONT_FAMILY, 10, "bold")
FONT_SMALL = (FONT_FAMILY, 9)
FONT_SMALL_BOLD = (FONT_FAMILY, 9, "bold")
FONT_TINY = (FONT_FAMILY, 8)
FONT_KPI = (FONT_FAMILY, 22, "bold")
FONT_MONO_SM = (FONT_MONO, 9)
FONT_MONO_MD = (FONT_MONO, 10)


def risk_color(category: str) -> tuple[str, str]:
    """Return (foreground_hex, background_tint_hex) for a risk category."""
    cat = (category or "").strip().lower()
    if cat == "high":
        return RISK_HIGH, RISK_HIGH_BG
    if cat == "medium":
        return RISK_MED, RISK_MED_BG
    if cat == "low":
        return RISK_LOW, RISK_LOW_BG
    return TEXT_SECONDARY, BG_SURFACE_ALT


def configure_ttk_styles(root: tk.Tk) -> None:
    """Configure clean dark ttk styles for Treeview, Combobox, Scrollbar, Progressbar."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    # Treeview
    style.configure(
        "SmartShield.Treeview",
        background=BG_SURFACE,
        foreground=TEXT_PRIMARY,
        fieldbackground=BG_SURFACE,
        bordercolor=BORDER_SUBTLE,
        borderwidth=0,
        rowheight=34,
        font=FONT_SMALL,
    )
    style.map(
        "SmartShield.Treeview",
        background=[("selected", ACCENT_SOFT)],
        foreground=[("selected", TEXT_PRIMARY)],
    )
    style.configure(
        "SmartShield.Treeview.Heading",
        background=BG_SURFACE_ALT,
        foreground=TEXT_SECONDARY,
        bordercolor=BORDER_SUBTLE,
        borderwidth=0,
        relief="flat",
        font=FONT_SMALL_BOLD,
        padding=(10, 8),
    )
    style.map(
        "SmartShield.Treeview.Heading",
        background=[("active", "#232F40")],
        foreground=[("active", TEXT_PRIMARY)],
    )

    # Scrollbar
    style.configure(
        "Dark.Vertical.TScrollbar",
        background=BG_SURFACE_ALT,
        troughcolor=BG_APP,
        bordercolor=BG_APP,
        arrowcolor=TEXT_MUTED,
        gripcount=0,
        width=10,
    )
    style.map(
        "Dark.Vertical.TScrollbar",
        background=[("active", BORDER_STRONG)],
    )

    # Combobox
    style.configure(
        "Dark.TCombobox",
        fieldbackground=BG_INPUT,
        background=BG_SURFACE_ALT,
        foreground=TEXT_PRIMARY,
        arrowcolor=TEXT_SECONDARY,
        bordercolor=BORDER_SUBTLE,
        lightcolor=BORDER_SUBTLE,
        darkcolor=BORDER_SUBTLE,
        padding=6,
        font=FONT_SMALL,
    )
    style.map(
        "Dark.TCombobox",
        fieldbackground=[("readonly", BG_INPUT)],
        foreground=[("readonly", TEXT_PRIMARY)],
        selectbackground=[("readonly", BG_INPUT)],
        selectforeground=[("readonly", TEXT_PRIMARY)],
    )

    # Progressbar
    style.configure(
        "Accent.Horizontal.TProgressbar",
        background=ACCENT_CYAN,
        troughcolor=BG_INPUT,
        bordercolor=BG_INPUT,
        lightcolor=ACCENT_CYAN,
        darkcolor=ACCENT_CYAN,
        thickness=4,
    )
