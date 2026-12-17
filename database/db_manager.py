"""SQLite Database Manager for SmartShield Scan History.

Uses parameterized SQL queries for all read/write operations to prevent SQL
injection and safely store full explainable scan reports locally.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.risk_assessment import HybridRiskReport

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "database" / "smartshield.db"


class DatabaseManager:
    """Manages local SQLite storage for URL scan history and dashboard metrics."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize_database()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def initialize_database(self) -> None:
        """Create the scan_history table if it does not already exist."""
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scan_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    normalized_url TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    scanned_at TEXT NOT NULL,
                    rule_score INTEGER NOT NULL,
                    rule_result TEXT NOT NULL,
                    ml_prediction TEXT NOT NULL,
                    ml_probability REAL NOT NULL,
                    ml_confidence REAL NOT NULL,
                    risk_score INTEGER NOT NULL,
                    risk_category TEXT NOT NULL,
                    indicators_json TEXT NOT NULL,
                    recommendations_json TEXT NOT NULL,
                    features_json TEXT NOT NULL,
                    scoring_breakdown TEXT NOT NULL,
                    threat_intel_status TEXT NOT NULL,
                    threat_intel_details TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_scan_history_date ON scan_history (scanned_at DESC)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_scan_history_category ON scan_history (risk_category)"
            )
            conn.commit()

    def insert_scan(self, report: HybridRiskReport) -> int:
        """Persist a completed HybridRiskReport and return its new scan ID."""
        if not report.validated_url.is_valid or not report.rule_result or not report.ml_result:
            raise ValueError("Cannot save an incomplete or invalid scan report.")

        indicators = [
            {
                "rule_id": r.rule_id,
                "title": r.title,
                "severity": r.severity,
                "points": r.points,
                "explanation": r.explanation,
            }
            for r in report.rule_result.triggered_rules
        ]
        features = report.extracted_features.features if report.extracted_features else {}
        ti_status = report.threat_intel.status if report.threat_intel else "Disabled"
        ti_details = report.threat_intel.details if report.threat_intel else ""

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO scan_history (
                    url, normalized_url, domain, scanned_at,
                    rule_score, rule_result, ml_prediction, ml_probability, ml_confidence,
                    risk_score, risk_category, indicators_json, recommendations_json,
                    features_json, scoring_breakdown, threat_intel_status, threat_intel_details
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.validated_url.raw_url,
                    report.validated_url.normalized_url,
                    report.validated_url.domain or report.validated_url.hostname,
                    report.scan_timestamp,
                    report.rule_result.rule_score,
                    report.rule_result.risk_level,
                    report.ml_result.predicted_label,
                    report.ml_result.phishing_probability,
                    report.ml_result.confidence_percent,
                    report.final_risk_score,
                    report.risk_category,
                    json.dumps(indicators),
                    json.dumps(report.recommendations),
                    json.dumps(features),
                    report.scoring_breakdown,
                    ti_status,
                    ti_details,
                ),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        item = dict(row)
        item["indicators"] = json.loads(item.get("indicators_json") or "[]")
        item["recommendations"] = json.loads(item.get("recommendations_json") or "[]")
        item["features"] = json.loads(item.get("features_json") or "{}")
        return item

    def get_all_scans(
        self,
        search_query: str = "",
        risk_category: str = "All",
        sort_by: str = "scanned_at",
        descending: bool = True,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve scan history with optional search, category filter, and safe sorting."""
        allowed_sort = {
            "id": "id",
            "scanned_at": "scanned_at",
            "risk_score": "risk_score",
            "domain": "domain",
            "risk_category": "risk_category",
        }
        order_col = allowed_sort.get(sort_by, "scanned_at")
        order_dir = "DESC" if descending else "ASC"

        clauses: List[str] = []
        params: List[Any] = []

        if search_query and search_query.strip():
            like_val = f"%{search_query.strip()}%"
            clauses.append("(url LIKE ? OR domain LIKE ? OR ml_prediction LIKE ?)")
            params.extend([like_val, like_val, like_val])

        if risk_category and risk_category != "All":
            clauses.append("risk_category = ?")
            params.append(risk_category)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        limit_sql = "LIMIT ?" if limit is not None else ""
        if limit is not None:
            params.append(int(limit))

        sql = f"SELECT * FROM scan_history {where_sql} ORDER BY {order_col} {order_dir}, id DESC {limit_sql}"

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_dict(r) for r in rows]

    def get_scan_by_id(self, scan_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve a single scan record by its primary key ID."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM scan_history WHERE id = ?",
                (int(scan_id),),
            ).fetchone()
            return self._row_to_dict(row) if row else None

    def delete_scan(self, scan_id: int) -> bool:
        """Delete a single scan record by ID. Returns True if a row was deleted."""
        with self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM scan_history WHERE id = ?",
                (int(scan_id),),
            )
            conn.commit()
            return cursor.rowcount > 0

    def clear_history(self) -> int:
        """Delete all scan history records. Returns the number of rows removed."""
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM scan_history")
            conn.commit()
            return int(cursor.rowcount)

    def get_dashboard_stats(self) -> Dict[str, Any]:
        """Compute live dashboard KPI metrics and recent activity from SQLite."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_scans,
                    SUM(CASE WHEN risk_category = 'Low' THEN 1 ELSE 0 END) AS low_count,
                    SUM(CASE WHEN risk_category = 'Medium' THEN 1 ELSE 0 END) AS medium_count,
                    SUM(CASE WHEN risk_category = 'High' THEN 1 ELSE 0 END) AS high_count,
                    AVG(risk_score) AS avg_risk_score
                FROM scan_history
                """
            ).fetchone()

        total = int(row["total_scans"] or 0)
        return {
            "total_scans": total,
            "low_count": int(row["low_count"] or 0),
            "medium_count": int(row["medium_count"] or 0),
            "high_count": int(row["high_count"] or 0),
            "avg_risk_score": round(float(row["avg_risk_score"] or 0.0), 1),
            "recent_scans": self.get_all_scans(limit=6),
        }
