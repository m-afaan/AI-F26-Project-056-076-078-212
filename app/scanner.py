"""URL Scanner View — Dedicated Cybersecurity URL Analysis Workspace."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List

from app.components.widgets import (
    ActionButton,
    Card,
    RiskGauge,
    ScrollableFrame,
    StatusPill,
)
from app.theme import (
    ACCENT_CYAN,
    ACCENT_PRIMARY,
    BG_APP,
    BG_INPUT,
    BG_SURFACE,
    BG_SURFACE_ALT,
    BORDER_STRONG,
    BORDER_SUBTLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_H2,
    FONT_H3,
    FONT_MONO_MD,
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
from core.risk_assessment import DISCLAIMER_TEXT, HybridRiskReport, SmartShieldAnalyzer
from database.db_manager import DatabaseManager

SAMPLE_URLS = [
    ("Legitimate Sample", "https://docs.python.org/3/library/urllib.parse.html"),
    (
        "Suspicious Sample",
        "http://secure-paypal-verification.login-update.xyz/webscr?cmd=login&user=verify",
    ),
    ("IP-Based Sample", "http://192.168.1.105:8080/banking/login/verify-account.php"),
    ("Shortener Sample", "http://bit.ly/urgent-account-verify-2026"),
]


class ScannerView(tk.Frame):
    """Primary URL analysis workspace with structured explainable security reports."""

    def __init__(
        self,
        parent: tk.Widget,
        db: DatabaseManager,
        analyzer: SmartShieldAnalyzer,
        on_scan_completed: Callable[[], None],
    ) -> None:
        super().__init__(parent, bg=BG_APP)
        self.db = db
        self.analyzer = analyzer
        self.on_scan_completed = on_scan_completed
        self._is_scanning = False
        self._result_queue: queue.Queue = queue.Queue()

        self.scroll = ScrollableFrame(self, bg=BG_APP)
        self.scroll.pack(fill="both", expand=True)
        root = self.scroll.inner

        # ── URL Input Workspace Card ────────────────────────────────────────
        input_card = Card(root, padx=20, pady=18)
        input_card.pack(fill="x", padx=24, pady=(18, 14))

        tk.Label(
            input_card.body,
            text="URL Threat Inspection",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H2,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            input_card.body,
            text=(
                "Enter a suspicious or unfamiliar URL below. SmartShield inspects URL structure "
                "locally without opening the website or downloading remote content."
            ),
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            font=FONT_SMALL,
            wraplength=920,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(3, 12))

        # Input row
        entry_row = tk.Frame(input_card.body, bg=BG_SURFACE)
        entry_row.pack(fill="x")

        self.url_var = tk.StringVar()
        self.entry_frame = tk.Frame(
            entry_row,
            bg=BG_INPUT,
            highlightbackground=BORDER_STRONG,
            highlightthickness=1,
        )
        self.entry_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.url_entry = tk.Entry(
            self.entry_frame,
            textvariable=self.url_var,
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            font=FONT_MONO_MD,
        )
        self.url_entry.pack(fill="x", padx=12, pady=9)
        self.url_entry.bind("<FocusIn>", lambda _e: self.entry_frame.configure(highlightbackground=ACCENT_PRIMARY))
        self.url_entry.bind("<FocusOut>", lambda _e: self.entry_frame.configure(highlightbackground=BORDER_STRONG))
        self.url_entry.bind("<Return>", lambda _e: self.start_scan())

        self.btn_analyze = ActionButton(
            entry_row,
            text="Analyze URL",
            command=self.start_scan,
            variant="primary",
            padx=20,
            pady=9,
        )
        self.btn_analyze.pack(side="left", padx=(0, 8))

        self.btn_clear = ActionButton(
            entry_row,
            text="Clear",
            command=self.clear_all,
            variant="secondary",
            padx=14,
            pady=9,
        )
        self.btn_clear.pack(side="left")

        # Samples & Optional API Consent Row
        tools_row = tk.Frame(input_card.body, bg=BG_SURFACE)
        tools_row.pack(fill="x", pady=(12, 0))

        tk.Label(
            tools_row,
            text="Test Samples:",
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_TINY,
        ).pack(side="left", padx=(0, 8))

        for label, sample_url in SAMPLE_URLS:
            ActionButton(
                tools_row,
                text=label,
                command=lambda u=sample_url: self._set_sample(u),
                variant="ghost",
                padx=9,
                pady=3,
                font=FONT_TINY,
            ).pack(side="left", padx=(0, 6))

        self.consent_var = tk.BooleanVar(value=False)
        if self.analyzer.threat_client.is_configured:
            cb_text = f"External lookup ({self.analyzer.threat_client.provider})"
            cb_state = "normal"
        else:
            cb_text = "Threat Intel: Local Only"
            cb_state = "disabled"

        self.cb_consent = tk.Checkbutton(
            tools_row,
            text=cb_text,
            variable=self.consent_var,
            state=cb_state,
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            selectcolor=BG_INPUT,
            activebackground=BG_SURFACE,
            activeforeground=TEXT_PRIMARY,
            disabledforeground=TEXT_MUTED,
            font=FONT_TINY,
            bd=0,
            highlightthickness=0,
        )
        self.cb_consent.pack(side="right")

        # Feedback & Progress Bar
        self.lbl_feedback = tk.Label(
            input_card.body,
            text="",
            bg=BG_SURFACE,
            fg=RISK_HIGH,
            font=FONT_SMALL,
            anchor="w",
        )
        self.lbl_feedback.pack(fill="x", pady=(8, 0))

        self.progress = ttk.Progressbar(
            input_card.body,
            mode="indeterminate",
            style="Accent.Horizontal.TProgressbar",
        )

        # ── Report Output Container ─────────────────────────────────────────
        self.report_container = tk.Frame(root, bg=BG_APP)
        self.report_container.pack(fill="both", expand=True, padx=24, pady=(0, 22))
        self._render_empty_state()

    def _set_sample(self, url: str) -> None:
        self.url_var.set(url)
        self.lbl_feedback.configure(text="")
        self.url_entry.focus_set()

    def clear_all(self) -> None:
        self.url_var.set("")
        self.lbl_feedback.configure(text="")
        self._render_empty_state()
        self.url_entry.focus_set()

    def _render_empty_state(self) -> None:
        for child in self.report_container.winfo_children():
            child.destroy()

        empty = Card(self.report_container, padx=24, pady=36)
        empty.pack(fill="x")
        tk.Label(
            empty.body,
            text="Ready for URL Security Analysis",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H3,
        ).pack()
        tk.Label(
            empty.body,
            text=(
                "Paste any URL above or select a harmless test sample to inspect lexical features, "
                "heuristic rule triggers, Random Forest ML classification, and hybrid risk scoring."
            ),
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_SMALL,
            wraplength=600,
            justify="center",
        ).pack(pady=(6, 0))

    def start_scan(self) -> None:
        """Launch non-blocking background URL analysis."""
        if self._is_scanning:
            return
        raw_url = self.url_var.get().strip()
        if not raw_url:
            self.lbl_feedback.configure(
                text="Validation Error: Please enter a URL before starting analysis.",
                fg=RISK_HIGH,
            )
            return

        self._is_scanning = True
        self.btn_analyze.configure(state="disabled", text="Analyzing...")
        self.lbl_feedback.configure(
            text="Running URL validation, 21-feature extraction, heuristic rules, and Random Forest inference...",
            fg=ACCENT_CYAN,
        )
        self.progress.pack(fill="x", pady=(6, 0))
        self.progress.start(12)

        allow_api = bool(self.consent_var.get()) and self.analyzer.threat_client.is_configured

        def _worker() -> None:
            report = self.analyzer.analyze_url(raw_url, allow_external_api=allow_api)
            saved_id = None
            if report.validated_url.is_valid:
                try:
                    saved_id = self.db.insert_scan(report)
                except Exception:
                    saved_id = None
            self._result_queue.put((report, saved_id))

        threading.Thread(target=_worker, daemon=True).start()
        self.after(50, self._poll_scan_result)

    def _poll_scan_result(self) -> None:
        try:
            report, saved_id = self._result_queue.get_nowait()
        except queue.Empty:
            if self._is_scanning and self.winfo_exists():
                self.after(50, self._poll_scan_result)
            return
        self._on_scan_finished(report, saved_id)

    def _on_scan_finished(self, report: HybridRiskReport, saved_id: int | None) -> None:
        self._is_scanning = False
        self.progress.stop()
        self.progress.pack_forget()
        self.btn_analyze.configure(state="normal", text="Analyze URL")

        if not report.validated_url.is_valid:
            self.lbl_feedback.configure(
                text=f"Invalid URL: {report.validated_url.error}",
                fg=RISK_HIGH,
            )
            return

        save_note = f" (Saved as Scan #{saved_id})" if saved_id is not None else ""
        self.lbl_feedback.configure(
            text=f"Analysis completed at {report.scan_timestamp}{save_note}.",
            fg=RISK_LOW,
        )

        # Convert report to unified display dict
        indicators = [
            {
                "rule_id": r.rule_id,
                "title": r.title,
                "severity": r.severity,
                "points": r.points,
                "explanation": r.explanation,
            }
            for r in (report.rule_result.triggered_rules if report.rule_result else [])
        ]
        display_data = {
            "url": report.validated_url.raw_url,
            "normalized_url": report.validated_url.normalized_url,
            "domain": report.validated_url.domain or report.validated_url.hostname,
            "scheme": report.validated_url.scheme.upper(),
            "is_valid": True,
            "scanned_at": report.scan_timestamp,
            "risk_score": report.final_risk_score,
            "risk_category": report.risk_category,
            "scoring_breakdown": report.scoring_breakdown,
            "rule_score": report.rule_result.rule_score if report.rule_result else 0,
            "rule_result": report.rule_result.risk_level if report.rule_result else "Low",
            "rule_passed": report.rule_result.passed_checks if report.rule_result else 14,
            "rule_total": report.rule_result.total_checks if report.rule_result else 14,
            "ml_prediction": report.ml_result.predicted_label if report.ml_result else "Unavailable",
            "ml_probability": report.ml_result.phishing_probability if report.ml_result else 0.0,
            "ml_confidence": report.ml_result.confidence_percent if report.ml_result else 0.0,
            "threat_intel_status": report.threat_intel.status if report.threat_intel else "Disabled",
            "threat_intel_details": report.threat_intel.details if report.threat_intel else "",
            "indicators": indicators,
            "recommendations": report.recommendations,
            "features": report.extracted_features.features if report.extracted_features else {},
            "warnings": report.validated_url.warnings,
        }
        self._render_report(display_data)
        self.on_scan_completed()

    def load_saved_record(self, record: Dict[str, Any]) -> None:
        """Render a previously saved SQLite scan record in the structured report view."""
        self.url_var.set(record["url"])
        self.lbl_feedback.configure(
            text=f"Viewing saved Scan #{record['id']} recorded on {record['scanned_at']}.",
            fg=ACCENT_CYAN,
        )
        indicators = record.get("indicators", [])
        display_data = {
            "url": record["url"],
            "normalized_url": record["normalized_url"],
            "domain": record["domain"],
            "scheme": "HTTPS" if record["normalized_url"].startswith("https://") else "HTTP",
            "is_valid": True,
            "scanned_at": record["scanned_at"],
            "risk_score": record["risk_score"],
            "risk_category": record["risk_category"],
            "scoring_breakdown": record["scoring_breakdown"],
            "rule_score": record["rule_score"],
            "rule_result": record["rule_result"],
            "rule_passed": max(0, 14 - len(indicators)),
            "rule_total": 14,
            "ml_prediction": record["ml_prediction"],
            "ml_probability": record["ml_probability"],
            "ml_confidence": record["ml_confidence"],
            "threat_intel_status": record["threat_intel_status"],
            "threat_intel_details": record["threat_intel_details"],
            "indicators": indicators,
            "recommendations": record.get("recommendations", []),
            "features": record.get("features", {}),
            "warnings": [],
        }
        self._render_report(display_data)
        self.scroll.scroll_to_top()

    def _render_report(self, data: Dict[str, Any]) -> None:
        for child in self.report_container.winfo_children():
            child.destroy()

        cat = data["risk_category"]
        fg, _ = risk_color(cat)

        # ── 1. Executive Summary Card (Gauge + URL/Domain Metadata) ─────────
        summary_card = Card(self.report_container, accent_color=fg, padx=20, pady=16)
        summary_card.pack(fill="x", pady=(0, 12))

        gauge_col = tk.Frame(summary_card.body, bg=BG_SURFACE)
        gauge_col.pack(side="left", padx=(0, 22))
        gauge = RiskGauge(gauge_col, width=184, height=122, bg=BG_SURFACE)
        gauge.set_score(data["risk_score"], cat)
        gauge.pack()

        meta_col = tk.Frame(summary_card.body, bg=BG_SURFACE)
        meta_col.pack(side="left", fill="both", expand=True)

        top_badge_row = tk.Frame(meta_col, bg=BG_SURFACE)
        top_badge_row.pack(fill="x")
        tk.Label(
            top_badge_row,
            text="Security Analysis Report",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H2,
        ).pack(side="left")
        StatusPill(top_badge_row, f"{cat} Risk", category=cat).pack(side="left", padx=(10, 0))
        tk.Label(
            top_badge_row,
            text=data["scanned_at"],
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_TINY,
        ).pack(side="right")

        meta_rows = [
            ("Submitted URL", data["url"], True),
            ("Extracted Domain", f"{data['domain']}   |   Protocol: {data['scheme']}   |   Syntax: Valid", False),
            ("Scoring Formula", data["scoring_breakdown"], False),
        ]
        for lbl, val, is_mono in meta_rows:
            r = tk.Frame(meta_col, bg=BG_SURFACE)
            r.pack(fill="x", pady=(6, 0))
            tk.Label(
                r,
                text=f"{lbl}:",
                bg=BG_SURFACE,
                fg=TEXT_MUTED,
                font=FONT_SMALL_BOLD,
                width=16,
                anchor="w",
            ).pack(side="left", anchor="n")
            tk.Label(
                r,
                text=val,
                bg=BG_SURFACE,
                fg=TEXT_PRIMARY if is_mono else TEXT_SECONDARY,
                font=FONT_MONO_SM if is_mono else FONT_SMALL,
                wraplength=640,
                justify="left",
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

        # ── 2. Three-Column Engine Verdict Row ──────────────────────────────
        engines_row = tk.Frame(self.report_container, bg=BG_APP)
        engines_row.pack(fill="x", pady=(0, 12))
        for i in range(3):
            engines_row.columnconfigure(i, weight=1, uniform="eng")

        # Rule Engine Card
        rule_card = Card(engines_row, padx=16, pady=14)
        rule_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(rule_card.body, text="RULE-BASED ENGINE", bg=BG_SURFACE, fg=TEXT_MUTED, font=FONT_TINY, anchor="w").pack(fill="x")
        r_fg, _ = risk_color(data["rule_result"])
        tk.Label(
            rule_card.body,
            text=f"{data['rule_score']} / 100  ({data['rule_result']} Risk)",
            bg=BG_SURFACE,
            fg=r_fg,
            font=FONT_H3,
            anchor="w",
        ).pack(fill="x", pady=(4, 4))
        tk.Label(
            rule_card.body,
            text=f"{len(data['indicators'])} rule(s) triggered  |  {data['rule_passed']}/{data['rule_total']} passed",
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            font=FONT_TINY,
            wraplength=280,
            justify="left",
            anchor="w",
        ).pack(fill="x")

        # ML Engine Card
        ml_card = Card(engines_row, padx=16, pady=14)
        ml_card.grid(row=0, column=1, sticky="nsew", padx=(0, 10))
        tk.Label(ml_card.body, text="RANDOM FOREST ML MODEL", bg=BG_SURFACE, fg=TEXT_MUTED, font=FONT_TINY, anchor="w").pack(fill="x")
        ml_label = data["ml_prediction"]
        ml_fg = RISK_HIGH if ml_label == "Phishing" else (RISK_LOW if ml_label == "Legitimate" else TEXT_MUTED)
        tk.Label(
            ml_card.body,
            text=f"{ml_label}  ({data['ml_confidence']:.1f}% conf.)",
            bg=BG_SURFACE,
            fg=ml_fg,
            font=FONT_H3,
            anchor="w",
        ).pack(fill="x", pady=(4, 4))
        tk.Label(
            ml_card.body,
            text=f"Phishing probability: {data['ml_probability'] * 100:.1f}%",
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            font=FONT_TINY,
            wraplength=280,
            justify="left",
            anchor="w",
        ).pack(fill="x")

        # Threat Intelligence Card
        ti_card = Card(engines_row, padx=16, pady=14)
        ti_card.grid(row=0, column=2, sticky="nsew")
        tk.Label(ti_card.body, text="THREAT INTELLIGENCE", bg=BG_SURFACE, fg=TEXT_MUTED, font=FONT_TINY, anchor="w").pack(fill="x")
        ti_status = data["threat_intel_status"]
        ti_fg = RISK_HIGH if ti_status == "Malicious" else (RISK_MED if ti_status == "Suspicious" else (RISK_LOW if ti_status == "Clean" else TEXT_SECONDARY))
        tk.Label(
            ti_card.body,
            text=ti_status,
            bg=BG_SURFACE,
            fg=ti_fg,
            font=FONT_H3,
            anchor="w",
        ).pack(fill="x", pady=(4, 4))
        tk.Label(
            ti_card.body,
            text=data["threat_intel_details"] or "Local engines used exclusively.",
            bg=BG_SURFACE,
            fg=TEXT_SECONDARY,
            font=FONT_TINY,
            wraplength=260,
            justify="left",
            anchor="w",
        ).pack(fill="x")

        # ── 3. Two-Column Details: Triggered Indicators + Features/Recs ─────
        detail_row = tk.Frame(self.report_container, bg=BG_APP)
        detail_row.pack(fill="x", pady=(0, 12))
        detail_row.columnconfigure(0, weight=12, uniform="det")
        detail_row.columnconfigure(1, weight=10, uniform="det")

        # Left: Triggered Indicators
        ind_card = Card(detail_row, padx=18, pady=16)
        ind_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        tk.Label(
            ind_card.body,
            text=f"Detected Security Indicators ({len(data['indicators'])})",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H3,
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        indicators: List[Dict[str, Any]] = data["indicators"]
        if not indicators:
            ok_box = tk.Frame(ind_card.body, bg="#0D2620", padx=14, pady=12)
            ok_box.pack(fill="x")
            tk.Label(
                ok_box,
                text="All 14 Heuristic Security Checks Passed",
                bg="#0D2620",
                fg=RISK_LOW,
                font=FONT_BODY_BOLD,
                anchor="w",
            ).pack(fill="x")
            tk.Label(
                ok_box,
                text="No suspicious lexical, host, redirect, or brand-impersonation indicators were triggered.",
                bg="#0D2620",
                fg=TEXT_SECONDARY,
                font=FONT_SMALL,
                wraplength=420,
                justify="left",
                anchor="w",
            ).pack(fill="x", pady=(3, 0))
        else:
            for ind in indicators:
                sev_fg, _ = risk_color(ind["severity"])
                item_box = tk.Frame(
                    ind_card.body,
                    bg=BG_SURFACE_ALT,
                    highlightbackground=BORDER_SUBTLE,
                    highlightthickness=1,
                )
                item_box.pack(fill="x", pady=(0, 8))

                stripe = tk.Frame(item_box, bg=sev_fg, width=3)
                stripe.pack(side="left", fill="y")

                content = tk.Frame(item_box, bg=BG_SURFACE_ALT, padx=10, pady=8)
                content.pack(side="left", fill="both", expand=True)

                head = tk.Frame(content, bg=BG_SURFACE_ALT)
                head.pack(fill="x")
                tk.Label(
                    head,
                    text=f"+{ind['points']} pts",
                    bg=BG_SURFACE_ALT,
                    fg=sev_fg,
                    font=FONT_MONO_SM,
                ).pack(side="right", padx=(8, 0))
                tk.Label(
                    head,
                    text=f"[{ind['rule_id']}]  {ind['title']}",
                    bg=BG_SURFACE_ALT,
                    fg=TEXT_PRIMARY,
                    font=FONT_SMALL_BOLD,
                    anchor="w",
                ).pack(side="left", fill="x", expand=True)

                tk.Label(
                    content,
                    text=ind["explanation"],
                    bg=BG_SURFACE_ALT,
                    fg=TEXT_SECONDARY,
                    font=FONT_TINY,
                    wraplength=420,
                    justify="left",
                    anchor="w",
                ).pack(fill="x", pady=(4, 0))

        # Right Column: Recommendations + Extracted Features
        right_stack = tk.Frame(detail_row, bg=BG_APP)
        right_stack.grid(row=0, column=1, sticky="nsew")

        # Security Recommendations
        rec_card = Card(right_stack, padx=18, pady=14)
        rec_card.pack(fill="x", pady=(0, 12))
        tk.Label(
            rec_card.body,
            text="Security Recommendations",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H3,
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        for rec in data["recommendations"]:
            rr = tk.Frame(rec_card.body, bg=BG_SURFACE)
            rr.pack(fill="x", pady=(0, 6))
            tk.Label(rr, text=">", bg=BG_SURFACE, fg=ACCENT_CYAN, font=FONT_MONO_SM).pack(side="left", anchor="n", padx=(0, 6))
            tk.Label(
                rr,
                text=rec,
                bg=BG_SURFACE,
                fg=TEXT_SECONDARY,
                font=FONT_SMALL,
                wraplength=360,
                justify="left",
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

        # Extracted URL Feature Profile
        feat_card = Card(right_stack, padx=18, pady=14)
        feat_card.pack(fill="x")
        tk.Label(
            feat_card.body,
            text="Extracted URL Structural Profile",
            bg=BG_SURFACE,
            fg=TEXT_PRIMARY,
            font=FONT_H3,
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        feats = data.get("features", {})
        display_feats = [
            ("URL Length", feats.get("url_length", "-")),
            ("Domain Length", feats.get("domain_length", "-")),
            ("Subdomains", feats.get("subdomain_count", "-")),
            ("Dots / Hyphens", f"{feats.get('dot_count', 0)} / {feats.get('hyphen_count', 0)}"),
            ("Special Chars", feats.get("special_char_count", "-")),
            ("HTTPS Enabled", "Yes" if feats.get("uses_https") == 1 else "No"),
            ("IP Hostname", "Yes" if feats.get("has_ip_address") == 1 else "No"),
            ("Shortened URL", "Yes" if feats.get("is_shortened_url") == 1 else "No"),
            ("Suspicious Keywords", feats.get("suspicious_keyword_count", 0)),
            ("Path / Query Params", f"{feats.get('path_length', 0)} chars / {feats.get('query_param_count', 0)} params"),
            ("Domain Entropy", f"{feats.get('domain_entropy', 0.0):.2f} bits"),
            ("Brand Pattern Flag", "Triggered" if feats.get("brand_in_subdomain") == 1 else "None"),
        ]
        grid = tk.Frame(feat_card.body, bg=BG_SURFACE)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        for idx, (k, v) in enumerate(display_feats):
            row_i = idx // 2
            col_i = idx % 2
            cell = tk.Frame(grid, bg=BG_SURFACE_ALT, padx=8, pady=5)
            cell.grid(row=row_i, column=col_i, sticky="ew", padx=(0, 6 if col_i == 0 else 0), pady=(0, 5))
            tk.Label(cell, text=k, bg=BG_SURFACE_ALT, fg=TEXT_MUTED, font=FONT_TINY, anchor="w").pack(fill="x")
            tk.Label(cell, text=str(v), bg=BG_SURFACE_ALT, fg=TEXT_PRIMARY, font=FONT_MONO_SM, anchor="w").pack(fill="x")

        # ── 4. Non-Guarantee Disclaimer Strip ───────────────────────────────
        disc_card = Card(self.report_container, bg=BG_SURFACE_ALT, padx=16, pady=10)
        disc_card.pack(fill="x")
        tk.Label(
            disc_card.body,
            text=DISCLAIMER_TEXT,
            bg=BG_SURFACE_ALT,
            fg=TEXT_MUTED,
            font=FONT_TINY,
            wraplength=920,
            justify="left",
            anchor="w",
        ).pack(fill="x")
