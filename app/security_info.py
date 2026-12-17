"""Security Information & ML Model Evaluation View for SmartShield."""

from __future__ import annotations

import tkinter as tk
from typing import Any, Dict

from app.components.widgets import (
    Card,
    HorizontalBarChart,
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
    FONT_BODY_BOLD,
    FONT_H2,
    FONT_H3,
    FONT_KPI,
    FONT_MONO_SM,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_TINY,
    RISK_HIGH,
    RISK_HIGH_BG,
    RISK_LOW,
    RISK_LOW_BG,
    RISK_MED,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from core.risk_assessment import SmartShieldAnalyzer


class SecurityInfoView(tk.Frame):
    """Displays live Random Forest evaluation metrics, confusion matrix, and scoring methodology."""

    def __init__(self, parent: tk.Widget, analyzer: SmartShieldAnalyzer) -> None:
        super().__init__(parent, bg=BG_APP)
        self.analyzer = analyzer

        self.scroll = ScrollableFrame(self, bg=BG_APP)
        self.scroll.pack(fill="both", expand=True)
        self.root_box = self.scroll.inner
        self.refresh()

    def refresh(self) -> None:
        for child in self.root_box.winfo_children():
            child.destroy()

        meta: Dict[str, Any] = self.analyzer.ml_engine.get_model_metadata()
        metrics = meta.get("metrics", {})
        cm = meta.get("confusion_matrix", {})
        dist = meta.get("class_distribution", {})

        # ── Model Summary Header ────────────────────────────────────────────
        head_card = Card(self.root_box, padx=18, pady=14)
        head_card.pack(fill="x", padx=24, pady=(18, 14))

        top_r = tk.Frame(head_card.body, bg=BG_SURFACE)
        top_r.pack(fill="x")
        tk.Label(
            top_r,
            text="Random Forest Classifier — Held-Out Test Evaluation",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H2,
        ).pack(side="left")

        status = "MODEL LOADED" if self.analyzer.ml_engine.is_ready else "MODEL MISSING"
        StatusPill(top_r, status, category="low" if self.analyzer.ml_engine.is_ready else "high").pack(side="right")

        dataset_src = meta.get("dataset_source", "Not trained yet — run scripts/train_model.py")
        dataset_lic = meta.get("dataset_license", "N/A")
        train_n = meta.get("train_samples", 0)
        test_n = meta.get("test_samples", 0)
        trained_at = meta.get("trained_at", "N/A")

        tk.Label(
            head_card.body,
            text=(
                f"Dataset: {dataset_src}  ({dataset_lic})\n"
                f"Split: {train_n:,} Training / {test_n:,} Independent Test Samples (80/20 Stratified)  |  "
                f"Class Balance: {dist.get('legitimate', 0):,} Legitimate / {dist.get('phishing', 0):,} Phishing  |  "
                f"Trained: {trained_at}"
            ),
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            font=FONT_SMALL,
            wraplength=960,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(6, 0))

        # ── 4 Evaluation KPI Cards ──────────────────────────────────────────
        kpi_row = tk.Frame(self.root_box, bg=BG_APP)
        kpi_row.pack(fill="x", padx=24, pady=(0, 14))
        for i in range(4):
            kpi_row.columnconfigure(i, weight=1, uniform="mkpi")

        acc = metrics.get("accuracy", 0.0) * 100
        prec = metrics.get("precision", 0.0) * 100
        rec = metrics.get("recall", 0.0) * 100
        f1 = metrics.get("f1_score", 0.0) * 100
        auc = metrics.get("roc_auc", 0.0)

        MetricCard(kpi_row, "Test Accuracy", f"{acc:.2f}%", f"ROC-AUC: {auc:.4f}", ACCENT_PRIMARY).grid(
            row=0, column=0, sticky="nsew", padx=(0, 10)
        )
        MetricCard(kpi_row, "Precision (Phishing)", f"{prec:.2f}%", "Low false-positive rate", ACCENT_CYAN).grid(
            row=0, column=1, sticky="nsew", padx=(0, 10)
        )
        MetricCard(kpi_row, "Recall (Phishing)", f"{rec:.2f}%", "Phishing capture rate", RISK_LOW).grid(
            row=0, column=2, sticky="nsew", padx=(0, 10)
        )
        MetricCard(kpi_row, "F1-Score", f"{f1:.2f}%", "Harmonic mean P & R", RISK_MED).grid(
            row=0, column=3, sticky="nsew"
        )

        # ── Middle 2-Column: Confusion Matrix + Feature Importances ─────────
        mid = tk.Frame(self.root_box, bg=BG_APP)
        mid.pack(fill="x", padx=24, pady=(0, 14))
        mid.columnconfigure(0, weight=9, uniform="eval")
        mid.columnconfigure(1, weight=11, uniform="eval")

        # Left: Confusion Matrix
        cm_card = Card(mid, padx=18, pady=16)
        cm_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        tk.Label(cm_card.body, text="Confusion Matrix (Test Set)", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=FONT_H3, anchor="w").pack(fill="x")
        tk.Label(
            cm_card.body,
            text="Actual vs. Predicted classifications on unseen held-out URLs",
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_TINY,
            anchor="w",
        ).pack(fill="x", pady=(2, 12))

        grid = tk.Frame(cm_card.body, bg=BG_SURFACE)
        grid.pack(fill="x", pady=(4, 6))
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        grid.columnconfigure(2, weight=1)

        tk.Label(grid, text="", bg=BG_SURFACE).grid(row=0, column=0)
        tk.Label(grid, text="Predicted Legitimate", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_TINY).grid(row=0, column=1, pady=(0, 6))
        tk.Label(grid, text="Predicted Phishing", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_TINY).grid(row=0, column=2, pady=(0, 6))

        tk.Label(grid, text="Actual\nLegitimate", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_TINY, justify="right").grid(row=1, column=0, padx=(0, 8), sticky="e")
        tk.Label(grid, text="Actual\nPhishing", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_TINY, justify="right").grid(row=2, column=0, padx=(0, 8), sticky="e")

        def _cm_cell(r: int, c: int, val: int, label: str, fg: str, bg: str) -> None:
            box = tk.Frame(grid, bg=bg, highlightbackground=BORDER_SUBTLE, highlightthickness=1, padx=10, pady=12)
            box.grid(row=r, column=c, sticky="nsew", padx=4, pady=4)
            tk.Label(box, text=f"{val:,}", bg=bg, fg=fg, font=FONT_KPI).pack()
            tk.Label(box, text=label, bg=bg, fg=TEXT_SECONDARY, font=FONT_TINY).pack()

        _cm_cell(1, 1, cm.get("tn", 0), "True Negative", RISK_LOW, RISK_LOW_BG)
        _cm_cell(1, 2, cm.get("fp", 0), "False Positive", RISK_HIGH, RISK_HIGH_BG)
        _cm_cell(2, 1, cm.get("fn", 0), "False Negative", RISK_MED, "#2B2110")
        _cm_cell(2, 2, cm.get("tp", 0), "True Positive", RISK_LOW, RISK_LOW_BG)

        # Right: Top Feature Importances
        imp_card = Card(mid, padx=18, pady=16)
        imp_card.grid(row=0, column=1, sticky="nsew")

        tk.Label(imp_card.body, text="Top Predictive URL Features", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=FONT_H3, anchor="w").pack(fill="x")
        tk.Label(
            imp_card.body,
            text="Gini feature importance ranked by the trained Random Forest ensemble",
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_TINY,
            anchor="w",
        ).pack(fill="x", pady=(2, 10))

        chart = HorizontalBarChart(imp_card.body, height=215, bg=BG_SURFACE)
        chart.pack(fill="x")
        importances = [(item["feature"], item["importance"]) for item in meta.get("feature_importances", [])]
        chart.set_data(importances)

        # ── Hybrid Risk Methodology & Security Guidance ─────────────────────
        meth_card = Card(self.root_box, padx=18, pady=16)
        meth_card.pack(fill="x", padx=24, pady=(0, 22))

        tk.Label(meth_card.body, text="Hybrid Risk Scoring & Security Methodology", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=FONT_H3, anchor="w").pack(fill="x", pady=(0, 8))

        points = [
            (
                "Local Hybrid Formula (Default)",
                "Final Risk Score = 45% Heuristic Rule Score (0-100) + 55% Random Forest Phishing Probability (0-100).",
            ),
            (
                "Optional Threat Intelligence Mode",
                "When configured in .env and explicitly consented by the user: 35% Rule Engine + 45% ML Model + 20% External Verdict. Unavailable APIs never penalize or clear a URL.",
            ),
            (
                "Risk Classification Thresholds",
                "Low Risk: 0 - 34  |  Medium Risk: 35 - 64  |  High Risk: 65 - 100. Missing HTTPS alone adds only +10 points and never classifies a URL as phishing by itself.",
            ),
            (
                "Safe Offline Architecture",
                "SmartShield analyzes URL strings statically using urllib.parse and regex. It never opens submitted URLs, never downloads remote HTML, and never executes web content.",
            ),
        ]
        for title, desc in points:
            row = tk.Frame(meth_card.body, bg=BG_SURFACE_ALT, padx=12, pady=8)
            row.pack(fill="x", pady=(0, 6))
            tk.Label(row, text=title, bg=BG_SURFACE_ALT, fg=TEXT_PRIMARY, font=FONT_SMALL_BOLD, anchor="w").pack(fill="x")
            tk.Label(row, text=desc, bg=BG_SURFACE_ALT, fg=TEXT_SECONDARY, font=FONT_SMALL, wraplength=880, justify="left", anchor="w").pack(fill="x", pady=(2, 0))
