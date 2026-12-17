"""Dashboard View — Live Security Overview, Risk Distribution, and Recent Events."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from app.components.widgets import (
    ActionButton,
    Card,
    DistributionBar,
    MetricCard,
    ScrollableFrame,
    StatusPill,
)
from app.theme import (
    ACCENT_CYAN,
    ACCENT_PRIMARY,
    BG_APP,
    BG_SURFACE,
    BG_SURFACE_ALT,
    BORDER_SUBTLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_H3,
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
from core.risk_assessment import SmartShieldAnalyzer
from database.db_manager import DatabaseManager


class DashboardView(tk.Frame):
    """Main cybersecurity monitoring dashboard populated from live SQLite records."""

    def __init__(
        self,
        parent: tk.Widget,
        db: DatabaseManager,
        analyzer: SmartShieldAnalyzer,
        on_open_scanner: Callable[[], None],
        on_inspect_record: Callable[[int], None],
    ) -> None:
        super().__init__(parent, bg=BG_APP)
        self.db = db
        self.analyzer = analyzer
        self.on_open_scanner = on_open_scanner
        self.on_inspect_record = on_inspect_record

        self.scroll = ScrollableFrame(self, bg=BG_APP)
        self.scroll.pack(fill="both", expand=True)
        root = self.scroll.inner

        # ── Protection Status Strip ─────────────────────────────────────────
        status_card = Card(root, padx=18, pady=12)
        status_card.pack(fill="x", padx=24, pady=(18, 14))

        ActionButton(
            status_card.body,
            text="Scan New URL",
            command=self.on_open_scanner,
            variant="primary",
            padx=18,
            pady=8,
        ).pack(side="right", padx=(16, 0))

        left_status = tk.Frame(status_card.body, bg=BG_SURFACE)
        left_status.pack(side="left", fill="x", expand=True)

        title_row = tk.Frame(left_status, bg=BG_SURFACE)
        title_row.pack(fill="x")
        tk.Label(
            title_row,
            text="Local Detection Engines Active",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H3,
        ).pack(side="left")

        ml_status = "ML READY" if self.analyzer.ml_engine.is_ready else "ML FALLBACK"
        ml_cat = "low" if self.analyzer.ml_engine.is_ready else "medium"
        StatusPill(title_row, ml_status, category=ml_cat).pack(side="left", padx=(10, 6))

        ti_status = (
            f"THREAT API: {self.analyzer.threat_client.provider.upper()}"
            if self.analyzer.threat_client.is_configured
            else "THREAT API: DISABLED"
        )
        StatusPill(title_row, ti_status, category="neutral").pack(side="left")

        tk.Label(
            left_status,
            text=(
                "Heuristic Rule Engine (14 rules) and Random Forest Classifier are ready "
                "for offline URL risk analysis."
            ),
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            font=FONT_SMALL,
            wraplength=680,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        # ── 4 KPI Metric Cards ──────────────────────────────────────────────
        kpi_row = tk.Frame(root, bg=BG_APP)
        kpi_row.pack(fill="x", padx=24, pady=(0, 14))
        for i in range(4):
            kpi_row.columnconfigure(i, weight=1, uniform="kpi")

        self.card_total = MetricCard(
            kpi_row, "Total URLs Scanned", "0", "All local records", ACCENT_PRIMARY
        )
        self.card_total.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        self.card_low = MetricCard(
            kpi_row, "Low-Risk URLs", "0", "Score 0 - 34", RISK_LOW
        )
        self.card_low.grid(row=0, column=1, sticky="nsew", padx=(0, 10))

        self.card_med = MetricCard(
            kpi_row, "Medium-Risk URLs", "0", "Score 35 - 64", RISK_MED
        )
        self.card_med.grid(row=0, column=2, sticky="nsew", padx=(0, 10))

        self.card_high = MetricCard(
            kpi_row, "High-Risk URLs", "0", "Score 65 - 100", RISK_HIGH
        )
        self.card_high.grid(row=0, column=3, sticky="nsew")

        # ── Middle 2-Column Section: Risk Distribution & Recent Events ──────
        mid_row = tk.Frame(root, bg=BG_APP)
        mid_row.pack(fill="x", padx=24, pady=(0, 14))
        mid_row.columnconfigure(0, weight=11, uniform="mid")
        mid_row.columnconfigure(1, weight=9, uniform="mid")

        # Left: Risk Distribution Card
        dist_card = Card(mid_row, padx=18, pady=16)
        dist_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        tk.Label(
            dist_card.body,
            text="Risk Distribution",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H3,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            dist_card.body,
            text="Proportion of analyzed URLs across risk severity tiers",
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_TINY,
            anchor="w",
        ).pack(fill="x", pady=(2, 12))

        self.dist_bar = DistributionBar(dist_card.body, height=20)
        self.dist_bar.pack(fill="x", pady=(0, 14))

        self._dist_rows = {}
        for key, label, color in (
            ("low", "Low Risk (Safe Estimate)", RISK_LOW),
            ("medium", "Medium Risk (Caution)", RISK_MED),
            ("high", "High Risk (Suspicious / Phishing)", RISK_HIGH),
        ):
            r = tk.Frame(dist_card.body, bg=BG_SURFACE)
            r.pack(fill="x", pady=4)
            dot = tk.Frame(r, bg=color, width=10, height=10)
            dot.pack(side="left", pady=3)
            dot.pack_propagate(False)
            tk.Label(
                r,
                text=label,
                bg=BG_SURFACE,
                fg=TEXT_SECONDARY,
                font=FONT_SMALL,
            ).pack(side="left", padx=(8, 0))
            val_lbl = tk.Label(
                r,
                text="0  (0.0%)",
                bg=BG_SURFACE,
                fg=TEXT_PRIMARY,
                font=FONT_MONO_SM,
            )
            val_lbl.pack(side="right")
            self._dist_rows[key] = val_lbl

        sep = tk.Frame(dist_card.body, bg=BORDER_SUBTLE, height=1)
        sep.pack(fill="x", pady=(12, 10))

        avg_row = tk.Frame(dist_card.body, bg=BG_SURFACE)
        avg_row.pack(fill="x")
        tk.Label(
            avg_row,
            text="Average Estimated Risk Score",
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            font=FONT_SMALL,
        ).pack(side="left")
        self.lbl_avg_score = tk.Label(
            avg_row,
            text="0.0 / 100",
            bg=BG_SURFACE,
            fg=ACCENT_CYAN,
            font=FONT_BODY_BOLD,
        )
        self.lbl_avg_score.pack(side="right")

        # Right: Recent Detection Events
        events_card = Card(mid_row, padx=18, pady=16)
        events_card.grid(row=0, column=1, sticky="nsew")

        tk.Label(
            events_card.body,
            text="Recent Detection Events",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H3,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            events_card.body,
            text="Latest analyzed domains and estimated threat levels",
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_TINY,
            anchor="w",
        ).pack(fill="x", pady=(2, 10))

        self.events_container = tk.Frame(events_card.body, bg=BG_SURFACE)
        self.events_container.pack(fill="both", expand=True)

        # ── Bottom: Recent Scan Activity Table ──────────────────────────────
        table_card = Card(root, padx=18, pady=14)
        table_card.pack(fill="both", expand=True, padx=24, pady=(0, 22))

        header_row = tk.Frame(table_card.body, bg=BG_SURFACE)
        header_row.pack(fill="x", pady=(0, 10))
        tk.Label(
            header_row,
            text="Recent Scan Activity",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H3,
        ).pack(side="left")
        tk.Label(
            header_row,
            text="Double-click any row to inspect the full analysis report",
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_TINY,
        ).pack(side="right")

        cols = ("scanned_at", "domain", "url", "risk_score", "risk_category", "ml_prediction")
        self.tree = ttk.Treeview(
            table_card.body,
            columns=cols,
            show="headings",
            style="SmartShield.Treeview",
            height=6,
        )
        headers = {
            "scanned_at": ("Scan Date", 140),
            "domain": ("Domain", 180),
            "url": ("Submitted URL", 300),
            "risk_score": ("Score", 70),
            "risk_category": ("Risk Tier", 95),
            "ml_prediction": ("ML Verdict", 105),
        }
        for col, (text, width) in headers.items():
            anchor = "center" if col in ("risk_score", "risk_category", "ml_prediction") else "w"
            self.tree.heading(col, text=text, anchor=anchor)
            self.tree.column(col, width=width, minwidth=60, anchor=anchor)

        self.tree.tag_configure("Low", foreground=RISK_LOW)
        self.tree.tag_configure("Medium", foreground=RISK_MED)
        self.tree.tag_configure("High", foreground=RISK_HIGH)
        self.tree.pack(fill="x")
        self.tree.bind("<Double-1>", self._on_row_double_click)

        self.refresh()

    def _on_row_double_click(self, _event=None) -> None:
        selection = self.tree.selection()
        if selection:
            try:
                scan_id = int(selection[0])
                self.on_inspect_record(scan_id)
            except ValueError:
                pass

    def refresh(self) -> None:
        """Reload all KPIs, distribution bar, events, and recent table from SQLite."""
        stats = self.db.get_dashboard_stats()
        total = stats["total_scans"]
        low = stats["low_count"]
        med = stats["medium_count"]
        high = stats["high_count"]

        self.card_total.update_metric(str(total), "Persisted in SQLite")
        self.card_low.update_metric(
            str(low), f"{(low / total * 100):.1f}% of scans" if total else "0.0% of scans"
        )
        self.card_med.update_metric(
            str(med), f"{(med / total * 100):.1f}% of scans" if total else "0.0% of scans"
        )
        self.card_high.update_metric(
            str(high), f"{(high / total * 100):.1f}% of scans" if total else "0.0% of scans"
        )

        self.dist_bar.set_counts(low, med, high)
        for key, count in (("low", low), ("medium", med), ("high", high)):
            pct = (count / total * 100.0) if total else 0.0
            self._dist_rows[key].configure(text=f"{count}  ({pct:.1f}%)")
        self.lbl_avg_score.configure(text=f"{stats['avg_risk_score']:.1f} / 100")

        # Rebuild recent events feed
        for child in self.events_container.winfo_children():
            child.destroy()

        recent = stats["recent_scans"]
        if not recent:
            tk.Label(
                self.events_container,
                text="No URL scans recorded yet. Use the URL Scanner to run your first analysis.",
                bg=BG_SURFACE,
                fg=TEXT_MUTED,
                font=FONT_SMALL,
                wraplength=340,
                justify="left",
            ).pack(anchor="w", pady=16)
        else:
            for item in recent[:4]:
                row = tk.Frame(self.events_container, bg=BG_SURFACE_ALT, padx=10, pady=7)
                row.pack(fill="x", pady=(0, 6))
                fg, _ = risk_color(item["risk_category"])

                bar = tk.Frame(row, bg=fg, width=3)
                bar.pack(side="left", fill="y", padx=(0, 8))

                info = tk.Frame(row, bg=BG_SURFACE_ALT)
                info.pack(side="left", fill="x", expand=True)
                domain_txt = item["domain"]
                if len(domain_txt) > 32:
                    domain_txt = domain_txt[:29] + "..."
                tk.Label(
                    info,
                    text=domain_txt,
                    bg=BG_SURFACE_ALT,
                    fg=TEXT_PRIMARY,
                    font=FONT_SMALL_BOLD,
                    anchor="w",
                ).pack(fill="x")
                tk.Label(
                    info,
                    text=f"{item['scanned_at']}  |  Score {item['risk_score']}/100",
                    bg=BG_SURFACE_ALT,
                    fg=TEXT_MUTED,
                    font=FONT_TINY,
                    anchor="w",
                ).pack(fill="x")

                ActionButton(
                    row,
                    text="Inspect",
                    command=lambda sid=item["id"]: self.on_inspect_record(sid),
                    variant="ghost",
                    padx=8,
                    pady=3,
                    font=FONT_TINY,
                ).pack(side="right")

        # Rebuild recent activity table
        for item_id in self.tree.get_children():
            self.tree.delete(item_id)
        for item in recent:
            url_display = item["url"]
            if len(url_display) > 58:
                url_display = url_display[:55] + "..."
            self.tree.insert(
                "",
                "end",
                iid=str(item["id"]),
                values=(
                    item["scanned_at"],
                    item["domain"],
                    url_display,
                    f"{item['risk_score']}/100",
                    f"{item['risk_category']} Risk",
                    item["ml_prediction"],
                ),
                tags=(item["risk_category"],),
            )
