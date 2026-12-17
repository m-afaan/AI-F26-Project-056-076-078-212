"""SmartShield — Intelligent Phishing & URL Threat Detection Agent.

Application entry point. Run with:
    python main.py
"""

from __future__ import annotations

from app.gui import SmartShieldApp


def main() -> None:
    app = SmartShieldApp()
    app.mainloop()


if __name__ == "__main__":
    main()
