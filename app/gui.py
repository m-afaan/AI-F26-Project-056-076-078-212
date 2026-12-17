"""Main Desktop Application Shell for SmartShield."""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from typing import Dict

from app.about import AboutView
from app.components.icons import IconRegistry
from app.components.widgets import ActionButton
from app.dashboard import DashboardView
from app.history import HistoryView
from app.scanner import ScannerView
from app.security_info import SecurityInfoView
from app.theme import (
    ACCENT_CYAN,
    ACCENT_PRIMARY,
    ACCENT_SOFT,
    BG_APP,
    BG_SIDEBAR,
    BG_SURFACE,
    BG_SURFACE_ALT,
    BORDER_SUBTLE,
    FONT_H2,
    FONT_H3,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_TINY,
    RISK_LOW,
    RISK_MED,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    configure_ttk_styles,
)
from core.risk_assessment import SmartShieldAnalyzer
from database.db_manager import DatabaseManager

NAV_ITEMS = [
    ("dashboard", "Dashboard", "Security posture & live scan analytics"),
    ("scanner", "URL Scanner", "Hybrid lexical, rule-based & ML inspection"),
    ("history", "Scan History", "Searchable local SQLite scan audit log"),
    ("security", "Security Information", "Random Forest model evaluation & scoring methodology"),
    ("about", "About SmartShield", "Project architecture, team & security disclaimer"),
]


class SmartShieldApp(tk.Tk):
    """Top-level Tkinter window hosting the SmartShield cybersecurity interface."""

    def __init__(self, db_path: str | None = None) -> None:
        # Enable crisp DPI awareness on Windows
        if sys.platform == "win32":
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                pass

        super().__init__()
        self.title("SmartShield — Intelligent Phishing & URL Threat Detection Agent")
        self.geometry("1360x840")
        self.minsize(1160, 720)
        self.configure(bg=BG_APP)

        configure_ttk_styles(self)
        self.icons = IconRegistry()
        try:
            self.iconphoto(True, self.icons.get_logo(32))
        except Exception:
            pass

        # Core backend services
        self.db = DatabaseManager(db_path=db_path)
        self.analyzer = SmartShieldAnalyzer()

        # Layout containers
        self._build_sidebar()
        self._build_main_area()

        # Instantiate views
        self.views: Dict[str, tk.Frame] = {
            "dashboard": DashboardView(
                self.content_area,
                db=self.db,
                analyzer=self.analyzer,
                on_open_scanner=lambda: self.show_view("scanner"),
                on_inspect_record=self.inspect_saved_scan,
            ),
            "scanner": ScannerView(
                self.content_area,
                db=self.db,
                analyzer=self.analyzer,
                on_scan_completed=self._refresh_data_views,
            ),
            "history": HistoryView(
                self.content_area,
                db=self.db,
                on_inspect_record=self.inspect_saved_scan,
                on_history_changed=self._refresh_data_views,
            ),
            "security": SecurityInfoView(self.content_area, analyzer=self.analyzer),
            "about": AboutView(self.content_area, icons=self.icons),
        }

        self.current_view = ""
        self.show_view("dashboard")

    def _build_sidebar(self) -> None:
        self.sidebar = tk.Frame(self, bg=BG_SIDEBAR, width=264)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Right divider line
        divider = tk.Frame(self, bg=BORDER_SUBTLE, width=1)
        divider.pack(side="left", fill="y")

        # Brand header
        brand = tk.Frame(self.sidebar, bg=BG_SIDEBAR, padx=18, pady=20)
        brand.pack(fill="x")
        tk.Label(brand, image=self.icons.get_logo(34), bg=BG_SIDEBAR).pack(side="left", padx=(0, 10))
        brand_txt = tk.Frame(brand, bg=BG_SIDEBAR)
        brand_txt.pack(side="left", fill="x")
        tk.Label(brand_txt, text="SmartShield", bg=BG_SIDEBAR, fg=TEXT_PRIMARY, font=FONT_H2, anchor="w").pack(fill="x")
        tk.Label(brand_txt, text="URL Threat Agent", bg=BG_SIDEBAR, fg=TEXT_MUTED, font=FONT_TINY, anchor="w").pack(fill="x")

        tk.Frame(self.sidebar, bg=BORDER_SUBTLE, height=1).pack(fill="x", padx=16, pady=(0, 14))

        tk.Label(
            self.sidebar,
            text="NAVIGATION",
            bg=BG_SIDEBAR,
            fg=TEXT_MUTED,
            font=FONT_TINY,
            anchor="w",
            padx=20,
        ).pack(fill="x", pady=(0, 6))

        # Navigation buttons
        self._nav_widgets: Dict[str, tuple[tk.Frame, tk.Frame, tk.Label, tk.Label]] = {}
        for key, label, _sub in NAV_ITEMS:
            row = tk.Frame(self.sidebar, bg=BG_SIDEBAR, cursor="hand2")
            row.pack(fill="x", padx=10, pady=2)

            indicator = tk.Frame(row, bg=BG_SIDEBAR, width=3)
            indicator.pack(side="left", fill="y")

            inner = tk.Frame(row, bg=BG_SIDEBAR, padx=10, pady=9)
            inner.pack(side="left", fill="x", expand=True)

            icon_lbl = tk.Label(inner, image=self.icons.get_nav(key, active=False), bg=BG_SIDEBAR)
            icon_lbl.pack(side="left", padx=(0, 10))

            text_lbl = tk.Label(inner, text=label, bg=BG_SIDEBAR, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD, anchor="w")
            text_lbl.pack(side="left", fill="x", expand=True)

            self._nav_widgets[key] = (row, indicator, icon_lbl, text_lbl)

            for widget in (row, inner, icon_lbl, text_lbl):
                widget.bind("<Button-1>", lambda _e, k=key: self.show_view(k))
                widget.bind("<Enter>", lambda _e, k=key: self._on_nav_hover(k, True))
                widget.bind("<Leave>", lambda _e, k=key: self._on_nav_hover(k, False))

        # Footer Engine Status
        footer = tk.Frame(self.sidebar, bg=BG_SURFACE, padx=14, pady=12)
        footer.pack(side="bottom", fill="x", padx=12, pady=14)

        tk.Label(footer, text="SYSTEM STATUS", bg=BG_SURFACE, fg=TEXT_MUTED, font=FONT_TINY, anchor="w").pack(fill="x", pady=(0, 6))

        ml_ok = self.analyzer.ml_engine.is_ready
        statuses = [
            ("Rule Engine", "14 Active", RISK_LOW),
            ("Random Forest", "Loaded" if ml_ok else "Fallback", RISK_LOW if ml_ok else RISK_MED),
            ("SQLite Storage", "Connected", RISK_LOW),
            (
                "Threat Intel API",
                "Configured" if self.analyzer.threat_client.is_configured else "Local Only",
                ACCENT_CYAN if self.analyzer.threat_client.is_configured else TEXT_MUTED,
            ),
        ]
        for k, v, col in statuses:
            r = tk.Frame(footer, bg=BG_SURFACE)
            r.pack(fill="x", pady=1)
            tk.Label(r, text=k, bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_TINY).pack(side="left")
            tk.Label(r, text=v, bg=BG_SURFACE, fg=col, font=FONT_TINY).pack(side="right")

    def _build_main_area(self) -> None:
        self.main_wrap = tk.Frame(self, bg=BG_APP)
        self.main_wrap.pack(side="left", fill="both", expand=True)

        # Compact Top Header Bar
        header = tk.Frame(self.main_wrap, bg=BG_SURFACE)
        header.pack(fill="x")

        title_box = tk.Frame(header, bg=BG_SURFACE)
        title_box.pack(side="left", padx=24, pady=12)
        self.lbl_page_title = tk.Label(title_box, text="Dashboard", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=FONT_H2, anchor="w")
        self.lbl_page_title.pack(fill="x")
        self.lbl_page_sub = tk.Label(title_box, text="", bg=BG_SURFACE, fg=TEXT_MUTED, font=FONT_TINY, anchor="w")
        self.lbl_page_sub.pack(fill="x")

        ActionButton(
            header,
            text="+ New URL Scan",
            command=lambda: self.show_view("scanner"),
            variant="secondary",
            padx=14,
            pady=6,
            font=FONT_TINY,
        ).pack(side="right", padx=24)

        tk.Frame(self.main_wrap, bg=BORDER_SUBTLE, height=1).pack(fill="x")

        self.content_area = tk.Frame(self.main_wrap, bg=BG_APP)
        self.content_area.pack(fill="both", expand=True)

    def _on_nav_hover(self, key: str, entering: bool) -> None:
        if key == self.current_view:
            return
        row, _ind, icon_lbl, text_lbl = self._nav_widgets[key]
        bg = BG_SURFACE_ALT if entering else BG_SIDEBAR
        row.configure(bg=bg)
        for child in row.winfo_children():
            if child != _ind:
                child.configure(bg=bg)
        icon_lbl.configure(bg=bg)
        text_lbl.configure(bg=bg, fg=TEXT_PRIMARY if entering else TEXT_SECONDARY)

    def show_view(self, key: str) -> None:
        if key not in self.views:
            return
        self.current_view = key

        for name, view in self.views.items():
            if name == key:
                view.pack(fill="both", expand=True)
            else:
                view.pack_forget()

        # Update header text
        for nav_key, title, subtitle in NAV_ITEMS:
            if nav_key == key:
                self.lbl_page_title.configure(text=title)
                self.lbl_page_sub.configure(text=subtitle)
                break

        # Update sidebar active highlights
        for nav_key, (row, ind, icon_lbl, text_lbl) in self._nav_widgets.items():
            active = nav_key == key
            bg = ACCENT_SOFT if active else BG_SIDEBAR
            ind_bg = ACCENT_PRIMARY if active else BG_SIDEBAR
            fg = TEXT_PRIMARY if active else TEXT_SECONDARY

            row.configure(bg=bg)
            ind.configure(bg=ind_bg)
            for child in row.winfo_children():
                if child != ind:
                    child.configure(bg=bg)
            icon_lbl.configure(bg=bg, image=self.icons.get_nav(nav_key, active=active))
            text_lbl.configure(bg=bg, fg=fg)

        if key == "dashboard":
            self.views["dashboard"].refresh()
        elif key == "history":
            self.views["history"].refresh()

    def _refresh_data_views(self) -> None:
        self.views["dashboard"].refresh()
        self.views["history"].refresh()

    def inspect_saved_scan(self, scan_id: int) -> None:
        record = self.db.get_scan_by_id(scan_id)
        if record:
            self.show_view("scanner")
            self.views["scanner"].load_saved_record(record)
