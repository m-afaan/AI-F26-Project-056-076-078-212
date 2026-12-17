"""Generate the editable 18-slide SmartShield PowerPoint Presentation (.pptx)
using a clean dark cybersecurity theme, real diagrams, real evaluation charts,
and genuine screenshots from the running Tkinter application.
"""

from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_ROOT / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)
SS_DIR = PROJECT_ROOT / "assets" / "screenshots"
DIAG_DIR = PROJECT_ROOT / "assets" / "diagrams"
LOGO_PATH = PROJECT_ROOT / "assets" / "icons" / "smartshield_logo.png"
META_PATH = PROJECT_ROOT / "models" / "model_metadata.json"
PPTX_OUT = DOCS_DIR / "SmartShield_Presentation.pptx"

# Consistent Cybersecurity Palette (matching SmartShield GUI)
BG_DARK = RGBColor(0x0F, 0x14, 0x1B)
BG_CARD = RGBColor(0x16, 0x1D, 0x27)
BG_CARD_ALT = RGBColor(0x1C, 0x25, 0x32)
BORDER_SUBTLE = RGBColor(0x24, 0x30, 0x41)
BLUE = RGBColor(0x25, 0x63, 0xEB)
CYAN = RGBColor(0x0E, 0xA5, 0xE9)
GREEN = RGBColor(0x10, 0xB9, 0x81)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
RED = RGBColor(0xEF, 0x44, 0x44)
WHITE = RGBColor(0xF1, 0xF5, 0xF9)
SLATE = RGBColor(0x94, 0xA3, 0xB8)
MUTED = RGBColor(0x64, 0x74, 0x8B)

FONT = "Segoe UI"


def _set_slide_bg(slide, color=BG_DARK):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_header(slide, title: str, subtitle: str, slide_num: int, total_slides: int = 18):
    # Top subtle bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.06))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.30), Inches(10.8), Inches(0.85))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT
    r.font.size = Pt(24)
    r.font.bold = True
    r.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = subtitle
    r2.font.name = FONT
    r2.font.size = Pt(11.5)
    r2.font.color.rgb = CYAN

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.65), Inches(7.08), Inches(9.5), Inches(0.3))
    fp = ft.text_frame.paragraphs[0]
    fr = fp.add_run()
    fr.text = "SmartShield — Intelligent Phishing & URL Threat Detection Agent"
    fr.font.name = FONT
    fr.font.size = Pt(9)
    fr.font.color.rgb = MUTED

    fn = slide.shapes.add_textbox(Inches(11.6), Inches(7.08), Inches(1.1), Inches(0.3))
    fnp = fn.text_frame.paragraphs[0]
    fnp.alignment = PP_ALIGN.RIGHT
    fnr = fnp.add_run()
    fnr.text = f"{slide_num} / {total_slides}"
    fnr.font.name = FONT
    fnr.font.size = Pt(9)
    fnr.font.color.rgb = SLATE


def _add_card(slide, x, y, w, h, title="", bullets=None, accent=None, fill_rgb=BG_CARD):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = 0.03
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_rgb
    shape.line.color.rgb = BORDER_SUBTLE
    shape.line.width = Pt(1)

    if accent:
        strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.04), Inches(y), Inches(w - 0.08), Inches(0.05))
        strip.fill.solid()
        strip.fill.fore_color.rgb = accent
        strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.22), Inches(y + 0.16), Inches(w - 0.44), Inches(h - 0.28))
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    if title:
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = title
        r.font.name = FONT
        r.font.size = Pt(14)
        r.font.bold = True
        r.font.color.rgb = WHITE
        p.space_after = Pt(6)
        first = False

    if bullets:
        for b in bullets:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.space_after = Pt(5)
            r = p.add_run()
            r.text = f"•  {b}"
            r.font.name = FONT
            r.font.size = Pt(11.5)
            r.font.color.rgb = SLATE
    return shape


def _add_picture_framed(slide, img_path: Path, x, y, w=None, h=None, caption=""):
    if not img_path.exists():
        return
    kwargs = {}
    if w is not None:
        kwargs["width"] = Inches(w)
    if h is not None:
        kwargs["height"] = Inches(h)
    pic = slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), **kwargs)
    if caption:
        cap_y = (pic.top + pic.height) / 914400.0 + 0.06
        cap_w = pic.width / 914400.0
        tb = slide.shapes.add_textbox(Inches(x), Inches(cap_y), Inches(cap_w), Inches(0.32))
        p = tb.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = caption
        r.font.name = FONT
        r.font.size = Pt(9.5)
        r.font.italic = True
        r.font.color.rgb = SLATE


def build_presentation() -> None:
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    metrics = meta["metrics"]
    cm = meta["confusion_matrix"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ── SLIDE 1: TITLE SLIDE ────────────────────────────────────────────────
    s1 = prs.slides.add_slide(blank)
    _set_slide_bg(s1)
    top_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.10))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = BLUE
    top_bar.line.fill.background()

    if LOGO_PATH.exists():
        s1.shapes.add_picture(str(LOGO_PATH), Inches(0.85), Inches(1.15), width=Inches(1.15))

    tb = s1.shapes.add_textbox(Inches(2.2), Inches(1.15), Inches(10.2), Inches(1.6))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "SmartShield"
    r.font.name = FONT
    r.font.size = Pt(46)
    r.font.bold = True
    r.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = "Intelligent Phishing & URL Threat Detection Agent"
    r2.font.name = FONT
    r2.font.size = Pt(20)
    r2.font.color.rgb = CYAN

    p3 = tf.add_paragraph()
    p3.space_before = Pt(8)
    r3 = p3.add_run()
    r3.text = "BS Computer Science  |  Artificial Intelligence Course Project"
    r3.font.name = FONT
    r3.font.size = Pt(12)
    r3.font.color.rgb = SLATE

    # Team cards row
    team = [
        ("Saim Altaf", "24014119-056"),
        ("Muhammad Afaan", "24014119-076"),
        ("Sheraz Ahmad Baryar", "24014119-078"),
        ("Muzaffar Mehmood", "24014119-212"),
    ]
    for i, (name, roll) in enumerate(team):
        x = 0.85 + i * 2.95
        card = _add_card(s1, x, 4.55, 2.75, 1.35, accent=BLUE if i % 2 == 0 else CYAN)
        tb_t = s1.shapes.add_textbox(Inches(x + 0.18), Inches(4.80), Inches(2.4), Inches(0.95))
        tp = tb_t.text_frame.paragraphs[0]
        tr = tp.add_run()
        tr.text = name
        tr.font.name = FONT
        tr.font.size = Pt(14)
        tr.font.bold = True
        tr.font.color.rgb = WHITE
        tp2 = tb_t.text_frame.add_paragraph()
        tp2.space_before = Pt(4)
        tr2 = tp2.add_run()
        tr2.text = f"Roll No: {roll}"
        tr2.font.name = FONT
        tr2.font.size = Pt(11)
        tr2.font.color.rgb = CYAN

    # ── SLIDE 2: INTRODUCTION ───────────────────────────────────────────────
    s2 = prs.slides.add_slide(blank)
    _set_slide_bg(s2)
    _add_header(s2, "Introduction", "Understanding Phishing Threats & URL Security", 2)
    _add_card(s2, 0.65, 1.45, 5.85, 5.1, "What is Phishing?", [
        "Social engineering attack that tricks users into revealing passwords, banking details, or personal credentials.",
        "Attackers distribute deceptive links via email, SMS, WhatsApp, and social media.",
        "Modern phishing URLs closely imitate trusted brands using subdomains, hyphens, and shorteners.",
        "Students and everyday internet users are primary targets due to high link volume.",
    ], accent=BLUE)
    _add_card(s2, 6.80, 1.45, 5.85, 5.1, "Why URL-Level Security Matters", [
        "The URL is the very first observable artifact before any web page is loaded.",
        "Static URL inspection prevents exposure to drive-by downloads and tracking beacons.",
        "Lexical and structural clues often expose zero-day phishing domains before blocklists update.",
        "Explainable warnings help users learn to recognize phishing patterns over time.",
    ], accent=CYAN)

    # ── SLIDE 3: PROBLEM STATEMENT ──────────────────────────────────────────
    s3 = prs.slides.add_slide(blank)
    _set_slide_bg(s3)
    _add_header(s3, "Problem Statement", "Key Challenges in Identifying Malicious URLs", 3)
    problems = [
        ("Visual Deception", "Subdomains like accounts.google.com.alert.tk push the true registered domain out of view.", RED),
        ("Zero-Day Blocklist Lag", "Traditional blacklists miss newly registered phishing domains during the critical first hours.", AMBER),
        ("Opaque Black-Box Tools", "Simple 'Safe/Unsafe' labels fail to explain WHY a URL is suspicious or handle edge cases.", BLUE),
        ("Unsafe Manual Checking", "Opening suspicious links in a browser exposes users to malicious scripts and credential traps.", CYAN),
    ]
    for i, (t, desc, col) in enumerate(problems):
        x = 0.65 + (i % 2) * 6.15
        y = 1.45 + (i // 2) * 2.65
        _add_card(s3, x, y, 5.85, 2.35, t, [desc], accent=col)

    # ── SLIDE 4: PROJECT OBJECTIVES ─────────────────────────────────────────
    s4 = prs.slides.add_slide(blank)
    _set_slide_bg(s4)
    _add_header(s4, "Project Objectives", "Core Goals & Expected Outcomes", 4)
    _add_card(s4, 0.65, 1.45, 12.0, 5.2, "SmartShield Engineering Objectives", [
        "Build a local Python desktop cybersecurity agent that analyzes URLs statically without opening them.",
        "Extract 21 lexical, structural, and host-based features from validated and normalized URLs.",
        "Implement 14 configurable, explainable heuristic rules with clear point weights and rationales.",
        "Train and evaluate a genuine Random Forest classifier on real labelled URL datasets (no fabricated metrics).",
        "Combine heuristic and ML outputs into a transparent 0-100 hybrid risk score (Low / Medium / High).",
        "Persist scan history in SQLite3 with live Dashboard KPIs, search, filtering, and optional opt-in Threat API.",
    ], accent=GREEN)

    # ── SLIDE 5: PROPOSED SOLUTION ──────────────────────────────────────────
    s5 = prs.slides.add_slide(blank)
    _set_slide_bg(s5)
    _add_header(s5, "Proposed Solution", "SmartShield Hybrid Detection Overview", 5)
    pillars = [
        ("Rule-Based Engine", "14 transparent security rules catching IP hosts, '@' obfuscation, brand spoofing, shorteners & risky TLDs.", AMBER),
        ("Random Forest ML", "200-tree ensemble classifier trained on 9,971 real URLs capturing nonlinear lexical patterns.", BLUE),
        ("Optional Threat Intel", "Opt-in VirusTotal / urlscan.io lookup via .env; disabled by default so SmartShield works 100% offline.", CYAN),
        ("Explainable Reports", "0-100 risk gauge, per-rule breakdown, structural profile, actionable advice, and clear non-guarantee disclaimer.", GREEN),
    ]
    for i, (t, desc, col) in enumerate(pillars):
        x = 0.65 + i * 3.05
        _add_card(s5, x, 1.60, 2.85, 4.85, t, [desc], accent=col)

    # ── SLIDE 6: SYSTEM ARCHITECTURE ────────────────────────────────────────
    s6 = prs.slides.add_slide(blank)
    _set_slide_bg(s6)
    _add_header(s6, "System Architecture", "Four-Layer Modular Python Architecture", 6)
    _add_picture_framed(s6, DIAG_DIR / "system_architecture.png", 1.15, 1.25, w=11.0)

    # ── SLIDE 7: AGENT WORKFLOW ─────────────────────────────────────────────
    s7 = prs.slides.add_slide(blank)
    _set_slide_bg(s7)
    _add_header(s7, "Intelligent Agent Workflow", "End-to-End Pipeline from URL Input to Risk Report", 7)
    _add_picture_framed(s7, DIAG_DIR / "agent_workflow_flowchart.png", 1.55, 1.22, w=10.2)

    # ── SLIDE 8: TECHNOLOGY STACK ───────────────────────────────────────────
    s8 = prs.slides.add_slide(blank)
    _set_slide_bg(s8)
    _add_header(s8, "Technology Stack", "Stable, Lightweight, Fully Local Python Ecosystem", 8)
    stack_cols = [
        ("Core & GUI", ["Python 3.13", "Tkinter & ttk (Dark Theme)", "Pillow (Anti-Aliased Icons)", "Threading + Queue (Non-blocking UI)"], BLUE),
        ("Machine Learning & Data", ["Scikit-learn (Random Forest)", "Joblib (Model Serialization)", "Pandas & NumPy", "UCI PhiUSIIL + Deep-Path Corpus"], CYAN),
        ("Security, Storage & QA", ["urllib.parse, re, ipaddress", "SQLite3 (Parameterized SQL)", "Requests + python-dotenv (.env)", "Pytest (31 Automated Tests)"], GREEN),
    ]
    for i, (t, items, col) in enumerate(stack_cols):
        _add_card(s8, 0.65 + i * 4.1, 1.60, 3.85, 4.7, t, items, accent=col)

    # ── SLIDE 9: URL FEATURE EXTRACTION ─────────────────────────────────────
    s9 = prs.slides.add_slide(blank)
    _set_slide_bg(s9)
    _add_header(s9, "URL Feature Extraction Engine", "21 Deterministic Lexical, Structural & Host Features", 9)
    _add_card(s9, 0.65, 1.45, 5.85, 5.2, "Lexical & Structural Features", [
        "URL Length, Domain Length & Normalized Path Length",
        "Subdomain Depth, Dot Count & Hyphen Count",
        "Special Character Count (@, ?, %, =, &, _) & Query Params",
        "Digit Count & Digit Ratio (detects random tokens)",
        "Double-Slash ('//') Redirect Pattern in Path",
    ], accent=CYAN)
    _add_card(s9, 6.80, 1.45, 5.85, 5.2, "Host, Protocol & Semantic Features", [
        "IP Address Hostname Detection (IPv4, IPv6, Hex/Int)",
        "Explicit HTTPS Protocol Usage & Non-Standard Ports",
        "Suspicious Keyword Count (36 phishing/urgency terms)",
        "Brand Impersonation Detection (30 targeted brands)",
        "Shannon Domain Entropy, Risky TLDs & 22 URL Shorteners",
    ], accent=BLUE)

    # ── SLIDE 10: RULE-BASED DETECTION ──────────────────────────────────────
    s10 = prs.slides.add_slide(blank)
    _set_slide_bg(s10)
    _add_header(s10, "Explainable Rule-Based Engine", "14 Configurable Security Rules (R01 - R14)", 10)
    _add_card(s10, 0.65, 1.45, 5.85, 5.2, "High-Impact Heuristic Rules", [
        "[R01] Raw IP Address as Hostname (+30 pts)",
        "[R02] Brand Impersonation in Subdomain/Path (+28 pts)",
        "[R03] Embedded '@' Credential Obfuscation (+25 pts)",
        "[R05] Multiple Phishing Keywords (+22 pts)",
        "[R06] Excessive Subdomain Depth >= 4 (+22 pts)",
    ], accent=RED)
    _add_card(s10, 6.80, 1.45, 5.85, 5.2, "Moderate & Contextual Rules", [
        "[R04] URL Shortener Service (+18 pts) & [R09] Custom Port (+18 pts)",
        "[R13] Internationalized / Punycode Homograph (+16 pts)",
        "[R10] Double-Slash Path (+15 pts) & [R11] High-Risk TLD (+14 pts)",
        "[R08] Misleading Hyphen/Digit Hostname (+14 pts)",
        "[R12] Missing HTTPS (+10 pts) — explicitly framed as non-conclusive alone",
    ], accent=AMBER)

    # ── SLIDE 11: MACHINE LEARNING METHODOLOGY ──────────────────────────────
    s11 = prs.slides.add_slide(blank)
    _set_slide_bg(s11)
    _add_header(s11, "Machine Learning — Random Forest Classifier", "Trained on 9,971 Unique URLs | Evaluated on 1,995 Unseen Test URLs", 11)
    _add_picture_framed(s11, DIAG_DIR / "ml_evaluation_charts.png", 0.65, 1.38, w=12.0,
                        caption=f"Actual Held-Out Test Metrics: Accuracy {metrics['accuracy']*100:.2f}% | Precision {metrics['precision']*100:.2f}% | Recall {metrics['recall']*100:.2f}% | F1 {metrics['f1_score']*100:.2f}% | ROC-AUC {metrics['roc_auc']:.4f}")

    # ── SLIDE 12: HYBRID RISK ASSESSMENT ────────────────────────────────────
    s12 = prs.slides.add_slide(blank)
    _set_slide_bg(s12)
    _add_header(s12, "Hybrid Risk Assessment Methodology", "Transparent, Configurable & Auditable 0-100 Scoring", 12)
    _add_card(s12, 0.65, 1.45, 7.2, 5.1, "Weighted Score Fusion", [
        "Default Offline Local Mode:\n     Final Risk Score = 45% Rule Score + 55% Random Forest Score",
        "Optional Opt-In Threat Intelligence Mode:\n     Final Risk Score = 35% Rule + 45% ML + 20% Threat API Verdict",
        "Graceful Fallback: Unavailable API never penalizes or clears a URL; missing model falls back to 100% Rule Engine.",
        "Every report displays the exact scoring formula and a non-guarantee disclaimer.",
    ], accent=BLUE)
    _add_card(s12, 8.15, 1.45, 4.5, 1.55, "Low Risk  (0 - 34)", ["No major phishing indicators; standard vigilance advised."], accent=GREEN)
    _add_card(s12, 8.15, 3.22, 4.5, 1.55, "Medium Risk  (35 - 64)", ["Moderate anomalies detected; verify sender & domain."], accent=AMBER)
    _add_card(s12, 8.15, 5.00, 4.5, 1.55, "High Risk  (65 - 100)", ["Strong phishing indicators; avoid opening or entering data."], accent=RED)

    # ── SLIDE 13: APPLICATION DASHBOARD (REAL SCREENSHOT) ───────────────────
    s13 = prs.slides.add_slide(blank)
    _set_slide_bg(s13)
    _add_header(s13, "Application Dashboard", "Live SQLite KPIs, Risk Distribution & Recent Detection Events", 13)
    _add_picture_framed(s13, SS_DIR / "01_dashboard.png", 1.75, 1.22, w=9.8,
                        caption="Actual running SmartShield Tkinter Dashboard populated from local SQLite scan records")

    # ── SLIDE 14: LIVE DETECTION RESULTS (REAL SCREENSHOTS) ─────────────────
    s14 = prs.slides.add_slide(blank)
    _set_slide_bg(s14)
    _add_header(s14, "Live Detection Results", "Side-by-Side Legitimate (Low Risk) vs. Phishing (High Risk) Analysis", 14)
    _add_picture_framed(s14, SS_DIR / "03_legitimate_result.png", 0.55, 1.48, w=6.0,
                        caption="Legitimate URL: docs.python.org (Score 21/100 — Low Risk)")
    _add_picture_framed(s14, SS_DIR / "05_high_risk_result.png", 6.78, 1.48, w=6.0,
                        caption="Phishing URL: login-update.xyz (Score 98/100 — High Risk)")

    # ── SLIDE 15: SCAN HISTORY & DETAILED INDICATORS (REAL SCREENSHOTS) ─────
    s15 = prs.slides.add_slide(blank)
    _set_slide_bg(s15)
    _add_header(s15, "Explainable Indicators & Scan History", "Rule-Level Evidence Breakdown & Searchable SQLite Audit Log", 15)
    _add_picture_framed(s15, SS_DIR / "06_detailed_indicators.png", 0.55, 1.48, w=6.0,
                        caption="Triggered rules (R02-R12), recommendations & 21-feature structural profile")
    _add_picture_framed(s15, SS_DIR / "07_scan_history.png", 6.78, 1.48, w=6.0,
                        caption="Searchable, filterable & sortable local SQLite Scan History table")

    # ── SLIDE 16: TESTING & MODEL EVALUATION RESULTS ────────────────────────
    s16 = prs.slides.add_slide(blank)
    _set_slide_bg(s16)
    _add_header(s16, "Testing & Verification Results", "Automated Pytest Suite (31/31 Passed) & Live ML Evaluation View", 16)
    _add_picture_framed(s16, SS_DIR / "08_ml_evaluation.png", 0.55, 1.42, w=7.25,
                        caption="Actual SmartShield Security Information & Model Evaluation screen")
    _add_card(s16, 8.05, 1.42, 4.7, 5.15, "QA Verification Summary", [
        "31 / 31 Automated Pytest Cases PASSED (8.09s)",
        "10 / 10 Manual GUI Scenarios PASSED",
        "Dataset Bias Fixed: Combined UCI PhiUSIIL with deep-path URLs so legitimate docs score Low Risk",
        f"Test Confusion Matrix: TN={cm['tn']}, FP={cm['fp']}, FN={cm['fn']}, TP={cm['tp']}",
        "Verified offline operation, invalid input handling, SQLite CRUD & window resizing",
    ], accent=GREEN)

    # ── SLIDE 17: LIMITATIONS & FUTURE ENHANCEMENTS ─────────────────────────
    s17 = prs.slides.add_slide(blank)
    _set_slide_bg(s17)
    _add_header(s17, "Limitations & Future Enhancements", "Honest Scope Boundaries & Next-Generation Roadmap", 17)
    _add_card(s17, 0.65, 1.50, 5.85, 5.0, "Current Limitations", [
        "Lexical-Only Inspection: Never loads live HTML/DOM or SSL certificates (by safety design).",
        "Compromised Legitimate Hosts: Clean domains hacked to host phishing may score lower.",
        "Concept Drift: New phishing TLDs and tactics require periodic model retraining.",
        "All scores are probabilistic risk estimates, not absolute safety guarantees.",
    ], accent=AMBER)
    _add_card(s17, 6.80, 1.50, 5.85, 5.0, "Future Enhancements", [
        "Lightweight Browser Extension querying the local SmartShield engine in real time.",
        "Optional WHOIS domain-age & passive DNS enrichment for online mode.",
        "Batch CSV / email link scanning with exportable PDF audit reports.",
        "Scheduled model retraining pipeline with live verified phishing feeds.",
    ], accent=CYAN)

    # ── SLIDE 18: CONCLUSION / THANK YOU ────────────────────────────────────
    s18 = prs.slides.add_slide(blank)
    _set_slide_bg(s18)
    _add_header(s18, "Conclusion & Thank You", "SmartShield — Intelligent, Explainable & Offline-First URL Defense", 18)
    _add_card(s18, 0.65, 1.50, 6.1, 4.9, "Key Takeaways", [
        "Delivered a complete, tested, production-styled Python desktop security application.",
        "Combines 14 explainable heuristic rules with a 92.23%-accurate Random Forest model.",
        "Runs 100% locally without requiring API keys or exposing users to unsafe websites.",
        "Ready for live 5-minute demonstration via:  python main.py",
    ], accent=BLUE)
    _add_card(s18, 7.05, 1.50, 5.6, 4.9, "Project Team — Questions?", [
        "Saim Altaf  —  24014119-056",
        "Muhammad Afaan  —  24014119-076",
        "Sheraz Ahmad Baryar  —  24014119-078",
        "Muzaffar Mehmood  —  24014119-212",
        "Thank you for your attention! We welcome your questions and live demo requests.",
    ], accent=GREEN)

    prs.save(PPTX_OUT)
    print(f"[SUCCESS] Editable PowerPoint presentation saved to: {PPTX_OUT}")


if __name__ == "__main__":
    build_presentation()
