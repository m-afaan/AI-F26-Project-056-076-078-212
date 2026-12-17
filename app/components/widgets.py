"""Reusable professional cybersecurity UI components for SmartShield."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable, List, Tuple

from app.theme import (
    ACCENT_CYAN,
    ACCENT_HOVER,
    ACCENT_PRIMARY,
    BG_APP,
    BG_SURFACE,
    BG_SURFACE_ALT,
    BORDER_STRONG,
    BORDER_SUBTLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_H3,
    FONT_KPI,
    FONT_MONO_SM,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_TINY,
    RISK_HIGH,
    RISK_LOW,
    RISK_MED,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    risk_color,
)


class ScrollableFrame(tk.Frame):
    """Smooth vertical scrollable container that adapts to window resizing."""

    def __init__(self, parent: tk.Widget, bg: str = BG_APP, **kwargs) -> None:
        super().__init__(parent, bg=bg, **kwargs)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self.inner = tk.Frame(self.canvas, bg=bg)

        self._window_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        # Bind mousewheel only while pointer is inside this widget
        self.canvas.bind("<Enter>", self._bind_wheel)
        self.canvas.bind("<Leave>", self._unbind_wheel)

    def _on_inner_configure(self, _event=None) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event) -> None:
        self.canvas.itemconfigure(self._window_id, width=event.width)

    def _bind_wheel(self, _event=None) -> None:
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_wheel(self, _event=None) -> None:
        self.canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event) -> None:
        if self.canvas.winfo_exists():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def scroll_to_top(self) -> None:
        self.canvas.yview_moveto(0.0)


class Card(tk.Frame):
    """Clean surface card with subtle 1px border and optional top accent bar."""

    def __init__(
        self,
        parent: tk.Widget,
        accent_color: str | None = None,
        bg: str = BG_SURFACE,
        padx: int = 16,
        pady: int = 14,
        **kwargs,
    ) -> None:
        super().__init__(
            parent,
            bg=bg,
            highlightbackground=BORDER_SUBTLE,
            highlightthickness=1,
            bd=0,
            **kwargs,
        )
        if accent_color:
            strip = tk.Frame(self, bg=accent_color, height=3)
            strip.pack(fill="x", side="top")
        self.body = tk.Frame(self, bg=bg)
        self.body.pack(fill="both", expand=True, padx=padx, pady=pady)


class ActionButton(tk.Button):
    """Flat, crisp button with hover state and consistent sizing."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable | None = None,
        variant: str = "primary",  # "primary", "secondary", "danger", "ghost"
        padx: int = 16,
        pady: int = 7,
        font=FONT_SMALL_BOLD,
        **kwargs,
    ) -> None:
        palettes = {
            "primary": (ACCENT_PRIMARY, TEXT_PRIMARY, ACCENT_HOVER),
            "secondary": (BG_SURFACE_ALT, TEXT_PRIMARY, "#253143"),
            "danger": ("#7F1D1D", TEXT_PRIMARY, "#991B1B"),
            "ghost": (BG_SURFACE, TEXT_SECONDARY, BG_SURFACE_ALT),
        }
        bg, fg, hover = palettes.get(variant, palettes["secondary"])
        self._default_bg = bg
        self._hover_bg = hover

        super().__init__(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover,
            activeforeground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_STRONG if variant == "secondary" else bg,
            cursor="hand2",
            padx=padx,
            pady=pady,
            font=font,
            **kwargs,
        )
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, _event=None) -> None:
        if str(self["state"]) != "disabled":
            self.configure(bg=self._hover_bg)

    def _on_leave(self, _event=None) -> None:
        self.configure(bg=self._default_bg)


class StatusPill(tk.Label):
    """Compact semantic badge for risk level or engine status."""

    def __init__(self, parent: tk.Widget, text: str, category: str = "neutral", **kwargs) -> None:
        fg, bg = risk_color(category)
        super().__init__(
            parent,
            text=text.upper(),
            fg=fg,
            bg=bg,
            font=FONT_TINY,
            padx=8,
            pady=3,
            **kwargs,
        )

    def set_status(self, text: str, category: str) -> None:
        fg, bg = risk_color(category)
        self.configure(text=text.upper(), fg=fg, bg=bg)


class MetricCard(Card):
    """KPI summary card for Dashboard and Model Evaluation screens."""

    def __init__(
        self,
        parent: tk.Widget,
        label: str,
        value: str = "0",
        subtext: str = "",
        accent_color: str = ACCENT_PRIMARY,
    ) -> None:
        super().__init__(parent, accent_color=accent_color, padx=16, pady=12)
        self._label = tk.Label(
            self.body,
            text=label.upper(),
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_TINY,
            anchor="w",
        )
        self._label.pack(fill="x")

        self._value = tk.Label(
            self.body,
            text=value,
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_KPI,
            anchor="w",
        )
        self._value.pack(fill="x", pady=(4, 2))

        self._subtext = tk.Label(
            self.body,
            text=subtext,
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            font=FONT_TINY,
            anchor="w",
        )
        self._subtext.pack(fill="x")

    def update_metric(self, value: str, subtext: str | None = None) -> None:
        self._value.configure(text=value)
        if subtext is not None:
            self._subtext.configure(text=subtext)


class RiskGauge(tk.Canvas):
    """Clean semicircular risk score gauge (0-100) for the URL Scanner report."""

    def __init__(self, parent: tk.Widget, width: int = 180, height: int = 122, bg: str = BG_SURFACE) -> None:
        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, bd=0)
        self._gauge_w = width
        self._gauge_h = height
        self._bg = bg
        self.set_score(0, "Low")

    def set_score(self, score: int, category: str) -> None:
        self.delete("all")
        score = max(0, min(100, int(score)))
        fg, _ = risk_color(category)

        pad = 16
        arc_box = (pad, pad, self._gauge_w - pad, self._gauge_w - pad)
        # Background track arc (180 degrees)
        self.create_arc(
            arc_box,
            start=0,
            extent=180,
            style="arc",
            outline=BORDER_SUBTLE,
            width=12,
        )
        # Active score arc sweeping clockwise from left (180 deg)
        extent = -(score / 100.0) * 180.0
        if score > 0:
            self.create_arc(
                arc_box,
                start=180,
                extent=extent,
                style="arc",
                outline=fg,
                width=12,
            )

        # Numeric score in center
        self.create_text(
            self._gauge_w // 2,
            int(self._gauge_h * 0.62),
            text=f"{score}",
            fill=TEXT_PRIMARY,
            font=(FONT_KPI[0], 24, "bold"),
        )
        self.create_text(
            self._gauge_w // 2,
            int(self._gauge_h * 0.86),
            text=f"{category.upper()} RISK  /  100",
            fill=fg,
            font=FONT_TINY,
        )


class DistributionBar(tk.Canvas):
    """Clean segmented horizontal risk distribution bar for the Dashboard."""

    def __init__(self, parent: tk.Widget, height: int = 18, bg: str = BG_SURFACE) -> None:
        super().__init__(parent, height=height, bg=bg, highlightthickness=0, bd=0)
        self._counts = (0, 0, 0)
        self.bind("<Configure>", lambda _e: self._redraw())

    def set_counts(self, low: int, medium: int, high: int) -> None:
        self._counts = (max(0, low), max(0, medium), max(0, high))
        self._redraw()

    def _redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 10)
        h = max(self.winfo_height(), 10)
        low, med, high = self._counts
        total = low + med + high

        # Empty track
        self.create_rectangle(0, 2, w, h - 2, fill=BG_SURFACE_ALT, outline=BORDER_SUBTLE)
        if total == 0:
            return

        x = 0.0
        for count, color in ((low, RISK_LOW), (med, RISK_MED), (high, RISK_HIGH)):
            if count <= 0:
                continue
            seg_w = (count / total) * w
            self.create_rectangle(x, 2, x + seg_w, h - 2, fill=color, outline="")
            x += seg_w


class HorizontalBarChart(tk.Canvas):
    """Clean horizontal bar chart for ML feature importances (no matplotlib blur)."""

    def __init__(self, parent: tk.Widget, height: int = 230, bg: str = BG_SURFACE) -> None:
        super().__init__(parent, height=height, bg=bg, highlightthickness=0, bd=0)
        self._items: List[Tuple[str, float]] = []
        self.bind("<Configure>", lambda _e: self._redraw())

    def set_data(self, items: List[Tuple[str, float]]) -> None:
        self._items = items[:8]
        self._redraw()

    def _redraw(self) -> None:
        self.delete("all")
        if not self._items:
            return
        w = max(self.winfo_width(), 260)
        label_w = 215
        val_w = 56
        bar_max_w = max(40, w - label_w - val_w - 16)
        max_val = max(v for _, v in self._items) or 1.0
        row_h = 26

        for idx, (label, val) in enumerate(self._items):
            y = 8 + idx * row_h
            nice_label = label.replace("_", " ").title()
            self.create_text(
                4,
                y + 9,
                text=nice_label,
                fill=TEXT_SECONDARY,
                font=FONT_SMALL,
                anchor="w",
            )
            # Track
            self.create_rectangle(
                label_w,
                y + 4,
                label_w + bar_max_w,
                y + 15,
                fill=BG_SURFACE_ALT,
                outline="",
            )
            # Fill
            fill_w = max(3, int((val / max_val) * bar_max_w))
            self.create_rectangle(
                label_w,
                y + 4,
                label_w + fill_w,
                y + 15,
                fill=ACCENT_CYAN if idx < 3 else ACCENT_PRIMARY,
                outline="",
            )
            self.create_text(
                label_w + bar_max_w + 8,
                y + 9,
                text=f"{val * 100:.1f}%",
                fill=TEXT_PRIMARY,
                font=FONT_MONO_SM,
                anchor="w",
            )
