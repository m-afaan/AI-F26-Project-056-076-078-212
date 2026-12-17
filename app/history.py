"""Scan History View — Searchable, Filterable, Sortable Local SQLite Audit Table."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from app.components.widgets import ActionButton, Card
from app.theme import (
    ACCENT_PRIMARY,
    BG_APP,
    BG_INPUT,
    BG_SURFACE,
    BORDER_STRONG,
    FONT_H3,
    FONT_SMALL,
    FONT_TINY,
    RISK_HIGH,
    RISK_LOW,
    RISK_MED,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from database.db_manager import DatabaseManager

SORT_OPTIONS = {
    "Newest First": ("scanned_at", True),
    "Oldest First": ("scanned_at", False),
    "Highest Risk Score": ("risk_score", True),
    "Lowest Risk Score": ("risk_score", False),
    "Domain (A-Z)": ("domain", False),
}


class HistoryView(tk.Frame):
    """Professional scan audit table with search, filtering, sorting, and deletion."""

    def __init__(
        self,
        parent: tk.Widget,
        db: DatabaseManager,
        on_inspect_record: Callable[[int], None],
        on_history_changed: Callable[[], None],
    ) -> None:
        super().__init__(parent, bg=BG_APP)
        self.db = db
        self.on_inspect_record = on_inspect_record
        self.on_history_changed = on_history_changed

        # ── Filter & Action Toolbar ─────────────────────────────────────────
        toolbar_card = Card(self, padx=16, pady=12)
        toolbar_card.pack(fill="x", padx=24, pady=(18, 12))

        top_row = tk.Frame(toolbar_card.body, bg=BG_SURFACE)
        top_row.pack(fill="x")

        # Search input
        tk.Label(top_row, text="Search:", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_SMALL).pack(side="left", padx=(0, 6))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.refresh())

        search_box = tk.Frame(top_row, bg=BG_INPUT, highlightbackground=BORDER_STRONG, highlightthickness=1)
        search_box.pack(side="left", fill="x", expand=True, padx=(0, 12))
        search_entry = tk.Entry(
            search_box,
            textvariable=self.search_var,
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            font=FONT_SMALL,
        )
        search_entry.pack(fill="x", padx=8, pady=5)

        # Risk Category filter
        tk.Label(top_row, text="Risk:", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_SMALL).pack(side="left", padx=(0, 6))
        self.category_var = tk.StringVar(value="All")
        cat_combo = ttk.Combobox(
            top_row,
            textvariable=self.category_var,
            values=["All", "Low", "Medium", "High"],
            state="readonly",
            width=10,
            style="Dark.TCombobox",
        )
        cat_combo.pack(side="left", padx=(0, 12))
        cat_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        # Sort selector
        tk.Label(top_row, text="Sort:", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=FONT_SMALL).pack(side="left", padx=(0, 6))
        self.sort_var = tk.StringVar(value="Newest First")
        sort_combo = ttk.Combobox(
            top_row,
            textvariable=self.sort_var,
            values=list(SORT_OPTIONS.keys()),
            state="readonly",
            width=17,
            style="Dark.TCombobox",
        )
        sort_combo.pack(side="left", padx=(0, 12))
        sort_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        ActionButton(top_row, text="Refresh", command=self.refresh, variant="secondary", padx=12, pady=5).pack(side="left")

        # Action row
        btn_row = tk.Frame(toolbar_card.body, bg=BG_SURFACE)
        btn_row.pack(fill="x", pady=(10, 0))

        self.lbl_count = tk.Label(
            btn_row,
            text="0 records",
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_TINY,
        )
        self.lbl_count.pack(side="left")

        ActionButton(
            btn_row,
            text="Clear All History",
            command=self._clear_all,
            variant="danger",
            padx=12,
            pady=4,
            font=FONT_TINY,
        ).pack(side="right")

        ActionButton(
            btn_row,
            text="Delete Selected",
            command=self._delete_selected,
            variant="secondary",
            padx=12,
            pady=4,
            font=FONT_TINY,
        ).pack(side="right", padx=(0, 8))

        ActionButton(
            btn_row,
            text="View Full Report",
            command=self._view_selected,
            variant="primary",
            padx=14,
            pady=4,
            font=FONT_TINY,
        ).pack(side="right", padx=(0, 8))

        # ── Data Table Card ─────────────────────────────────────────────────
        table_card = Card(self, padx=14, pady=12)
        table_card.pack(fill="both", expand=True, padx=24, pady=(0, 22))

        cols = ("id", "scanned_at", "domain", "url", "risk_score", "risk_category", "ml_prediction", "ti_status")
        tree_wrap = tk.Frame(table_card.body, bg=BG_SURFACE)
        tree_wrap.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(
            tree_wrap,
            columns=cols,
            show="headings",
            style="SmartShield.Treeview",
            selectmode="browse",
        )
        vsb = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.tree.yview, style="Dark.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=vsb.set)

        col_defs = {
            "id": ("ID", 44, "center"),
            "scanned_at": ("Scan Date & Time", 156, "w"),
            "domain": ("Domain", 165, "w"),
            "url": ("Submitted URL", 275, "w"),
            "risk_score": ("Score", 72, "center"),
            "risk_category": ("Category", 104, "center"),
            "ml_prediction": ("ML Status", 100, "center"),
            "ti_status": ("Threat API", 86, "center"),
        }
        for col, (heading, width, anchor) in col_defs.items():
            self.tree.heading(col, text=heading, anchor=anchor)
            self.tree.column(col, width=width, minwidth=45, anchor=anchor)

        self.tree.tag_configure("Low", foreground=RISK_LOW)
        self.tree.tag_configure("Medium", foreground=RISK_MED)
        self.tree.tag_configure("High", foreground=RISK_HIGH)

        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _e: self._view_selected())

        self.empty_label = tk.Label(
            table_card.body,
            text="No scan history records match the current filter.",
            bg=BG_SURFACE,
            fg=TEXT_MUTED,
            font=FONT_SMALL,
            pady=14,
        )

        self.refresh()

    def refresh(self) -> None:
        sort_col, desc = SORT_OPTIONS.get(self.sort_var.get(), ("scanned_at", True))
        records = self.db.get_all_scans(
            search_query=self.search_var.get(),
            risk_category=self.category_var.get(),
            sort_by=sort_col,
            descending=desc,
        )

        for iid in self.tree.get_children():
            self.tree.delete(iid)

        for rec in records:
            url_txt = rec["url"]
            if len(url_txt) > 52:
                url_txt = url_txt[:49] + "..."
            self.tree.insert(
                "",
                "end",
                iid=str(rec["id"]),
                values=(
                    rec["id"],
                    rec["scanned_at"],
                    rec["domain"],
                    url_txt,
                    f"{rec['risk_score']}/100",
                    f"{rec['risk_category']} Risk",
                    rec["ml_prediction"],
                    rec["threat_intel_status"],
                ),
                tags=(rec["risk_category"],),
            )

        self.lbl_count.configure(text=f"Showing {len(records)} scan record(s)")
        if not records:
            self.empty_label.pack(fill="x")
        else:
            self.empty_label.pack_forget()

    def _get_selected_id(self) -> int | None:
        sel = self.tree.selection()
        if not sel:
            return None
        try:
            return int(sel[0])
        except ValueError:
            return None

    def _view_selected(self) -> None:
        scan_id = self._get_selected_id()
        if scan_id is None:
            messagebox.showinfo("No Selection", "Select a scan record from the table to view its full report.")
            return
        self.on_inspect_record(scan_id)

    def _delete_selected(self) -> None:
        scan_id = self._get_selected_id()
        if scan_id is None:
            messagebox.showinfo("No Selection", "Select a scan record to delete.")
            return
        if messagebox.askyesno("Confirm Deletion", f"Delete Scan #{scan_id} from local history?"):
            self.db.delete_scan(scan_id)
            self.refresh()
            self.on_history_changed()

    def _clear_all(self) -> None:
        if messagebox.askyesno(
            "Clear Scan History",
            "Are you sure you want to permanently delete all local scan history records?",
        ):
            self.db.clear_history()
            self.refresh()
            self.on_history_changed()
