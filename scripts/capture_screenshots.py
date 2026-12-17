"""Launch the real SmartShield Tkinter desktop app, run live URL scans,
and capture genuine application screenshots into assets/screenshots/.
"""

from __future__ import annotations

import ctypes
import sys
import time
from pathlib import Path

from PIL import ImageGrab

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.gui import SmartShieldApp

SCREENSHOT_DIR = PROJECT_ROOT / "assets" / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


def get_window_bbox(root) -> tuple[int, int, int, int]:
    """Return exact pixel bounding box of the real Tkinter window on Windows."""
    root.update_idletasks()
    root.update()
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
    if not hwnd:
        hwnd = root.winfo_id()
    rect = RECT()
    # DWMWA_EXTENDED_FRAME_BOUNDS (9) gives crisp borderless shadow-free rect
    res = ctypes.windll.dwmapi.DwmGetWindowAttribute(
        hwnd, 9, ctypes.byref(rect), ctypes.sizeof(rect)
    )
    if res != 0:
        ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return (rect.left, rect.top, rect.right, rect.bottom)


def capture(app: SmartShieldApp, filename: str, settle_ms: float = 0.45) -> Path:
    app.update_idletasks()
    app.update()
    time.sleep(settle_ms)
    app.update_idletasks()
    app.update()
    bbox = get_window_bbox(app)
    img = ImageGrab.grab(bbox=bbox, all_screens=True)
    out = SCREENSHOT_DIR / filename
    img.save(out)
    print(f"[CAPTURED] {out.name}  ({img.width}x{img.height})")
    return out


def run_scan_and_wait(app: SmartShieldApp, url: str) -> None:
    scanner = app.views["scanner"]
    scanner.url_var.set(url)
    scanner.start_scan()
    deadline = time.time() + 15.0
    while scanner._is_scanning and time.time() < deadline:
        app.update()
        time.sleep(0.05)
    app.update_idletasks()
    app.update()
    time.sleep(0.25)


def main() -> None:
    app = SmartShieldApp()
    # Position window cleanly on primary display
    app.geometry("1360x840+40+20")
    app.lift()
    app.attributes("-topmost", True)
    app.update()
    time.sleep(0.4)

    # Clear existing history so demo records are fresh and deterministic
    app.db.clear_history()

    # 1. Capture empty URL Scanner screen
    app.show_view("scanner")
    capture(app, "02_scanner_empty.png")

    # 2. Run genuine live scans through the UI
    seed_urls = [
        "https://www.github.com/python/cpython",
        "https://www.wikipedia.org/wiki/Phishing",
        "https://www.cloudflare.com/learning/security/what-is-phishing/",
        "http://192.168.1.105:8080/banking/login/verify-account.php",
        "http://paypal.com@malicious-verify-portal.xyz/account/confirm",
    ]
    for u in seed_urls:
        run_scan_and_wait(app, u)

    # 3. Legitimate URL scan screenshot
    run_scan_and_wait(app, "https://docs.python.org/3/library/urllib.parse.html")
    app.views["scanner"].scroll.scroll_to_top()
    capture(app, "03_legitimate_result.png")

    # 4. Suspicious / Medium-Risk URL scan screenshot
    # Find a realistic Medium-risk URL (e.g., shortener or unencrypted HTTP with 1 keyword)
    medium_candidates = [
        "http://bit.ly/campus-portal-guide",
        "http://portal-help-desk.info/login/home",
        "https://account-portal-help.xyz/docs/guide",
    ]
    chosen_medium = medium_candidates[0]
    for cand in medium_candidates:
        rep = app.analyzer.analyze_url(cand)
        print(f"  [CHECK MEDIUM] {cand} -> {rep.final_risk_score} ({rep.risk_category})")
        if rep.risk_category == "Medium":
            chosen_medium = cand
            break
    run_scan_and_wait(app, chosen_medium)
    app.views["scanner"].scroll.scroll_to_top()
    capture(app, "04_suspicious_medium_result.png")

    # 5. High-Risk Phishing URL scan screenshot (top summary + engine verdicts)
    run_scan_and_wait(
        app,
        "http://secure-paypal-verification.login-update.xyz/webscr?cmd=login&user=verify",
    )
    app.views["scanner"].scroll.scroll_to_top()
    capture(app, "05_high_risk_result.png")

    # 6. Scrolled Detailed Detection Indicators, Structural Profile & Recommendations
    app.views["scanner"].scroll.canvas.yview_moveto(0.48)
    capture(app, "06_detailed_indicators.png")

    # 7. Dashboard with real populated SQLite analytics
    app.show_view("dashboard")
    app.views["dashboard"].scroll.scroll_to_top()
    capture(app, "01_dashboard.png")

    # 8. Scan History table with real SQLite records
    app.show_view("history")
    capture(app, "07_scan_history.png")

    # 9. Security Information & Random Forest ML Model Evaluation
    app.show_view("security")
    app.views["security"].scroll.scroll_to_top()
    capture(app, "08_ml_evaluation.png")

    # 10. About SmartShield
    app.show_view("about")
    capture(app, "09_about.png")

    # Verify graceful window resizing
    app.geometry("1060x700+80+40")
    app.update_idletasks()
    app.update()
    time.sleep(0.2)
    app.geometry("1240x800+60+30")
    app.update()

    app.attributes("-topmost", False)
    app.destroy()
    print("[SUCCESS] All 9 real SmartShield application screenshots captured.")


if __name__ == "__main__":
    main()
