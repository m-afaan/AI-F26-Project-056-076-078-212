"""About SmartShield View — Project Overview, Stack, Team, and Disclaimer."""

from __future__ import annotations

import tkinter as tk

from app.components.icons import IconRegistry
from app.components.widgets import Card, ScrollableFrame
from app.theme import (
    ACCENT_CYAN,
    ACCENT_PRIMARY,
    BG_APP,
    BG_SURFACE,
    BG_SURFACE_ALT,
    BORDER_SUBTLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_H2,
    FONT_H3,
    FONT_MONO_SM,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_TINY,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from core.risk_assessment import DISCLAIMER_TEXT

TEAM_MEMBERS = [
    ("Saim Altaf", "24014119-056", "Project Setup, GUI Architecture, URL Validation & Feature Extraction"),
    ("Muhammad Afaan", "24014119-076", "GUI Components, Dashboard Analytics & URL Validation"),
    ("Sheraz Ahmad Baryar", "24014119-078", "Rule-Based Detection Engine, Dataset Preparation & Random Forest ML"),
    ("Muzaffar Mehmood", "24014119-212", "Hybrid Risk Assessment, SQLite History, Threat API & Integration"),
]

TECH_STACK = [
    ("Programming Language", "Python 3"),
    ("Graphical User Interface", "Tkinter, ttk, Pillow (PIL)"),
    ("Machine Learning", "Scikit-learn (Random Forest Classifier), Joblib"),
    ("Data Processing", "Pandas, NumPy"),
    ("URL Parsing & Rules", "urllib.parse, re, ipaddress"),
    ("Local Storage", "SQLite3 (Parameterized Queries)"),
    ("Optional Threat Intel", "Requests, python-dotenv (Disabled by Default)"),
    ("Automated Testing", "Pytest"),
]


class AboutView(tk.Frame):
    """Displays academic project overview, objectives, technologies, and team roster."""

    def __init__(self, parent: tk.Widget, icons: IconRegistry) -> None:
        super().__init__(parent, bg=BG_APP)
        self.icons = icons

        scroll = ScrollableFrame(self, bg=BG_APP)
        scroll.pack(fill="both", expand=True)
        root = scroll.inner

        # ── Product Identity Card ───────────────────────────────────────────
        hero = Card(root, accent_color=ACCENT_PRIMARY, padx=22, pady=18)
        hero.pack(fill="x", padx=24, pady=(18, 14))

        h_row = tk.Frame(hero.body, bg=BG_SURFACE)
        h_row.pack(fill="x")
        tk.Label(h_row, image=self.icons.get_logo(44), bg=BG_SURFACE).pack(side="left", padx=(0, 14))

        txt = tk.Frame(h_row, bg=BG_SURFACE)
        txt.pack(side="left", fill="x", expand=True)
        tk.Label(txt, text="SmartShield", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=FONT_H2, anchor="w").pack(fill="x")
        tk.Label(
            txt,
            text="Intelligent Phishing & URL Threat Detection Agent  |  Version 1.0",
            bg=BG_SURFACE,
            fg=ACCENT_CYAN,
            font=FONT_SMALL_BOLD,
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        tk.Label(
            hero.body,
            text=(
                "SmartShield is an intelligent Python-based desktop security agent that analyzes "
                "suspicious URLs using explainable heuristic rules, a trained Random Forest machine "
                "learning classifier, and optional external threat intelligence. Rather than displaying "
                "an opaque safe/unsafe label, SmartShield explains every detected indicator and provides "
                "actionable safety recommendations."
            ),
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            font=FONT_BODY,
            wraplength=880,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(12, 0))

        # ── Two Columns: Team Table + Technology Stack ──────────────────────
        cols = tk.Frame(root, bg=BG_APP)
        cols.pack(fill="x", padx=24, pady=(0, 14))
        cols.columnconfigure(0, weight=12, uniform="ab")
        cols.columnconfigure(1, weight=10, uniform="ab")

        # Team Card
        team_card = Card(cols, padx=18, pady=16)
        team_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        tk.Label(team_card.body, text="Development Team (BS Computer Science)", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=FONT_H3, anchor="w").pack(fill="x", pady=(0, 10))

        for name, roll, role in TEAM_MEMBERS:
            row = tk.Frame(team_card.body, bg=BG_SURFACE_ALT, padx=12, pady=9)
            row.pack(fill="x", pady=(0, 7))
            top = tk.Frame(row, bg=BG_SURFACE_ALT)
            top.pack(fill="x")
            tk.Label(top, text=name, bg=BG_SURFACE_ALT, fg=TEXT_PRIMARY, font=FONT_BODY_BOLD).pack(side="left")
            tk.Label(top, text=roll, bg=BG_SURFACE_ALT, fg=ACCENT_CYAN, font=FONT_MONO_SM).pack(side="right")
            tk.Label(row, text=role, bg=BG_SURFACE_ALT, fg=TEXT_SECONDARY, font=FONT_TINY, anchor="w").pack(fill="x", pady=(3, 0))

        # Tech Stack Card
        tech_card = Card(cols, padx=18, pady=16)
        tech_card.grid(row=0, column=1, sticky="nsew")
        tk.Label(tech_card.body, text="Core Technology Stack", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=FONT_H3, anchor="w").pack(fill="x", pady=(0, 10))

        for k, v in TECH_STACK:
            r = tk.Frame(tech_card.body, bg=BG_SURFACE_ALT, padx=10, pady=6)
            r.pack(fill="x", pady=(0, 5))
            tk.Label(r, text=k, bg=BG_SURFACE_ALT, fg=TEXT_MUTED, font=FONT_TINY, anchor="w").pack(fill="x")
            tk.Label(r, text=v, bg=BG_SURFACE_ALT, fg=TEXT_PRIMARY, font=FONT_SMALL, anchor="w").pack(fill="x")

        # ── Disclaimer Card ─────────────────────────────────────────────────
        disc = Card(root, bg=BG_SURFACE_ALT, padx=18, pady=14)
        disc.pack(fill="x", padx=24, pady=(0, 22))
        tk.Label(disc.body, text="Security & Academic Disclaimer", bg=BG_SURFACE_ALT, fg=TEXT_PRIMARY, font=FONT_SMALL_BOLD, anchor="w").pack(fill="x")
        tk.Label(
            disc.body,
            text=DISCLAIMER_TEXT,
            bg=BG_SURFACE_ALT,
            fg=TEXT_SECONDARY,
            font=FONT_SMALL,
            wraplength=880,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(4, 0))
