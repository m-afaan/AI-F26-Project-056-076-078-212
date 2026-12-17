"""Automated tests for SmartShield SQLite Database Manager."""

from pathlib import Path
from core.risk_assessment import SmartShieldAnalyzer
from database.db_manager import DatabaseManager


def test_database_crud_search_filter_and_stats(tmp_path: Path):
    db_file = tmp_path / "test_smartshield.db"
    db = DatabaseManager(db_path=db_file)
    analyzer = SmartShieldAnalyzer()

    r1 = analyzer.analyze_url("https://www.python.org/downloads/")
    r2 = analyzer.analyze_url(
        "http://192.168.1.105:8080/paypal-login/verify-account.php"
    )

    id1 = db.insert_scan(r1)
    id2 = db.insert_scan(r2)
    assert id1 > 0
    assert id2 > id1

    # Retrieve single record
    rec1 = db.get_scan_by_id(id1)
    assert rec1 is not None
    assert rec1["domain"] == "python.org"

    # Search
    matches = db.get_all_scans(search_query="python.org")
    assert len(matches) == 1
    assert matches[0]["id"] == id1

    # Filter by category
    high_scans = db.get_all_scans(risk_category="High")
    assert len(high_scans) == 1
    assert high_scans[0]["id"] == id2

    # Dashboard stats
    stats = db.get_dashboard_stats()
    assert stats["total_scans"] == 2
    assert stats["low_count"] == 1
    assert stats["high_count"] == 1

    # Delete single record
    assert db.delete_scan(id1) is True
    assert db.get_scan_by_id(id1) is None

    # Clear remaining history
    removed = db.clear_history()
    assert removed == 1
    assert db.get_dashboard_stats()["total_scans"] == 0
