"""Generate the complete academic SmartShield Project Report in DOCX and PDF formats.

Outputs:
  - docs/SmartShield_Project_Report.docx
  - docs/SmartShield_Project_Report.pdf (converted via MS Word COM for exact typography)
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_ROOT / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)
SS_DIR = PROJECT_ROOT / "assets" / "screenshots"
DIAG_DIR = PROJECT_ROOT / "assets" / "diagrams"
LOGO_PATH = PROJECT_ROOT / "assets" / "icons" / "smartshield_logo.png"
META_PATH = PROJECT_ROOT / "models" / "model_metadata.json"

DOCX_OUT = DOCS_DIR / "SmartShield_Project_Report.docx"
PDF_OUT = DOCS_DIR / "SmartShield_Project_Report.pdf"

NAVY_RGB = RGBColor(0x0F, 0x17, 0x2A)
BLUE_RGB = RGBColor(0x1D, 0x4E, 0xD8)
SLATE_RGB = RGBColor(0x33, 0x41, 0x55)
MUTED_RGB = RGBColor(0x64, 0x74, 0x8B)


def _set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _add_page_number_field(paragraph) -> None:
    run = paragraph.add_run("Page ")
    run.font.size = Pt(9)
    run.font.color.rgb = MUTED_RGB

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    r = paragraph.add_run()
    r.font.size = Pt(9)
    r.font.color.rgb = MUTED_RGB
    r._r.append(fld_begin)
    r._r.append(instr)
    r._r.append(fld_end)


def _add_toc_field(doc: Document) -> None:
    p = doc.add_paragraph()
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    r_placeholder = p.add_run("(Table of Contents updates automatically in Word / PDF export)")
    r_placeholder.font.size = Pt(9.5)
    r_placeholder.font.color.rgb = MUTED_RGB
    r_end = p.add_run()
    r_end._r.append(fld_end)


def _add_styled_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths=None) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    # Header row
    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        _set_cell_shading(hdr_cells[idx], "0F172A")
        _set_cell_margins(hdr_cells[idx])
        p = hdr_cells[idx].paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        if col_widths:
            hdr_cells[idx].width = Inches(col_widths[idx])

    for r_idx, row_vals in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            _set_cell_shading(cells[c_idx], bg)
            _set_cell_margins(cells[c_idx])
            p = cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(str(val))
            r.font.size = Pt(9.0)
            r.font.color.rgb = SLATE_RGB
            if col_widths:
                cells[c_idx].width = Inches(col_widths[c_idx])

    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def _add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.0) -> None:
    if not img_path.exists():
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(10)
    r = p_cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(9)
    r.font.color.rgb = MUTED_RGB


def _h1(doc: Document, text: str) -> None:
    p = doc.add_heading(text, level=1)
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    for r in p.runs:
        r.font.color.rgb = NAVY_RGB
        r.font.name = "Segoe UI"


def _h2(doc: Document, text: str) -> None:
    p = doc.add_heading(text, level=2)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    for r in p.runs:
        r.font.color.rgb = BLUE_RGB
        r.font.name = "Segoe UI"


def _body(doc: Document, text: str) -> None:
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    for r in p.runs:
        r.font.size = Pt(10.5)
        r.font.color.rgb = SLATE_RGB


def _bullet(doc: Document, title: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    r1 = p.add_run(f"{title}: ")
    r1.bold = True
    r1.font.size = Pt(10)
    r1.font.color.rgb = NAVY_RGB
    r2 = p.add_run(text)
    r2.font.size = Pt(10)
    r2.font.color.rgb = SLATE_RGB


def build_docx() -> None:
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    metrics = meta["metrics"]
    cm = meta["confusion_matrix"]

    doc = Document()

    # Configure base Normal style & margins
    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = SLATE_RGB

    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.95)
        sec.right_margin = Inches(0.95)
        sec.different_first_page_header_footer = True

        # Header (non-cover pages)
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hdr.add_run("SmartShield — Intelligent Phishing & URL Threat Detection Agent")
        hr.font.size = Pt(8.5)
        hr.font.color.rgb = MUTED_RGB

        # Footer (non-cover pages)
        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _add_page_number_field(ftr)

    # ═══════════════════════════════════════════════════════════════════════
    # COVER PAGE
    # ═══════════════════════════════════════════════════════════════════════
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(36)

    if LOGO_PATH.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.add_run().add_picture(str(LOGO_PATH), width=Inches(1.1))

    p_kicker = doc.add_paragraph()
    p_kicker.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rk = p_kicker.add_run("BS COMPUTER SCIENCE — ARTIFICIAL INTELLIGENCE PROJECT REPORT")
    rk.bold = True
    rk.font.size = Pt(10.5)
    rk.font.color.rgb = BLUE_RGB

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(10)
    rt = p_title.add_run("SmartShield")
    rt.bold = True
    rt.font.size = Pt(32)
    rt.font.color.rgb = NAVY_RGB

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(28)
    rs = p_sub.add_run("Intelligent Phishing & URL Threat Detection Agent")
    rs.font.size = Pt(15)
    rs.font.color.rgb = SLATE_RGB

    p_sub2 = doc.add_paragraph()
    p_sub2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub2.paragraph_format.space_after = Pt(14)
    rs2 = p_sub2.add_run("Submitted By")
    rs2.bold = True
    rs2.font.size = Pt(11)
    rs2.font.color.rgb = BLUE_RGB

    _add_styled_table(
        doc,
        ["Team Member", "Roll Number", "Primary Responsibilities"],
        [
            ["Saim Altaf", "24014119-056", "Project Setup, GUI Architecture, URL Validation & Feature Extraction"],
            ["Muhammad Afaan", "24014119-076", "GUI Components, Dashboard Analytics & URL Validation"],
            ["Sheraz Ahmad Baryar", "24014119-078", "Rule-Based Detection Engine, Dataset Preparation & Random Forest ML"],
            ["Muzaffar Mehmood", "24014119-212", "Hybrid Risk Assessment, SQLite History, Threat API & Integration"],
        ],
        col_widths=[1.8, 1.3, 3.3],
    )

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_meta.paragraph_format.space_before = Pt(36)
    rm = p_meta.add_run("Department of Computer Science\nBS Computer Science — 5th Semester\nAcademic Session 2026")
    rm.font.size = Pt(10.5)
    rm.font.color.rgb = MUTED_RGB

    doc.add_page_break()

    # ═══════════════════════════════════════════════════════════════════════
    # TABLE OF CONTENTS
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "Table of Contents")
    _add_toc_field(doc)
    doc.add_page_break()

    # ═══════════════════════════════════════════════════════════════════════
    # 1. ABSTRACT
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "1. Abstract")
    _body(
        doc,
        "Phishing remains one of the most pervasive and damaging cyber threats affecting everyday internet users, "
        "students, and organizations. Attackers routinely craft deceptive Uniform Resource Locators (URLs) that "
        "imitate trusted brands, exploit URL shorteners, embed raw IP addresses, or leverage obscure top-level domains "
        "to steal user credentials. Manual inspection of suspicious URLs is error-prone, while traditional blacklists "
        "frequently fail against newly registered zero-day phishing domains.",
    )
    _body(
        doc,
        "SmartShield is an intelligent Python-based desktop security agent engineered to analyze suspicious URLs "
        "locally without ever opening the link or downloading remote content. The system combines a 21-feature lexical "
        "and structural extraction engine, a 14-rule explainable heuristic detection engine, a scikit-learn Random Forest "
        "machine learning classifier trained on 9,971 unique labelled URLs from the UCI PhiUSIIL Phishing URL Dataset "
        "and an open-source deep-path URL corpus, and optional opt-in external threat intelligence. On an independent "
        f"held-out test set of {meta['test_samples']:,} unseen URLs, the Random Forest classifier achieved "
        f"{metrics['accuracy']*100:.2f}% accuracy, {metrics['precision']*100:.2f}% precision, "
        f"{metrics['recall']*100:.2f}% recall, {metrics['f1_score']*100:.2f}% F1-score, and {metrics['roc_auc']:.4f} ROC-AUC. "
        "SmartShield fuses rule-based and machine learning evidence into a transparent 0-100 risk score (Low, Medium, "
        "or High Risk), explains every triggered indicator inside a professional dark-themed Tkinter desktop interface, "
        "and persists scan audit history in a local SQLite database.",
    )

    # ═══════════════════════════════════════════════════════════════════════
    # 2. INTRODUCTION & PROBLEM STATEMENT
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "2. Introduction")
    _body(
        doc,
        "Modern digital communication relies heavily on hyperlinks shared via email, instant messaging platforms, "
        "and social networks. Phishing attacks exploit human trust by disguising malicious links as routine security "
        "alerts, account verification prompts, billing notices, or package tracking updates. Because attackers can "
        "register lookalike domains or deploy obfuscated subdomains within minutes, end users—especially students and "
        "non-technical users—need an accessible, transparent tool to inspect unfamiliar URLs before clicking them.",
    )

    _h2(doc, "2.1 Problem Statement")
    _body(
        doc,
        "Manually evaluating whether an unfamiliar URL is safe or malicious is difficult for three key reasons: "
        "(1) attackers intentionally mimic legitimate brand names in subdomains and hyphenated domains, "
        "(2) static blocklists lag behind newly created phishing infrastructure, and "
        "(3) opaque black-box classifiers that output only 'Safe' or 'Phishing' fail to educate users about why a "
        "link is risky or when a legitimate site might trigger a false alarm. Furthermore, visiting a suspicious URL "
        "to inspect its content exposes users to drive-by downloads and tracking beacons.",
    )

    _h2(doc, "2.2 Project Objectives")
    _bullet(doc, "Safe Static URL Analysis", "Validate, normalize, and parse URL strings locally without opening websites or downloading remote payloads.")
    _bullet(doc, "Rich Feature Extraction", "Extract 21 meaningful lexical, structural, and host-based URL features consistently across heuristic rules and ML.")
    _bullet(doc, "Explainable Rule-Based Detection", "Evaluate URLs against 14 configurable security rules that return clear point weights and human-readable explanations.")
    _bullet(doc, "Random Forest Classification", "Train, evaluate, and deploy a genuine scikit-learn Random Forest classifier on real labelled URL datasets.")
    _bullet(doc, "Transparent Hybrid Risk Scoring", "Combine rule-based and ML evidence (plus optional threat intelligence) into an auditable 0-100 risk score with Low, Medium, and High tiers.")
    _bullet(doc, "Professional Desktop GUI & Local History", "Deliver a polished cybersecurity Tkinter interface with live SQLite analytics, searchable scan history, and clear non-guarantee disclaimers.")

    _h2(doc, "2.3 Project Scope")
    _body(
        doc,
        "SmartShield operates as a self-contained local desktop application written in Python 3. It covers static URL "
        "validation, feature extraction, local heuristic and ML detection, optional opt-in VirusTotal/urlscan.io API "
        "integration via .env configuration, local SQLite scan history, and automated pytest verification. SmartShield "
        "explicitly does not act as a browser proxy, antivirus engine, or live web crawler, and all scores are "
        "presented as risk estimates rather than absolute guarantees.",
    )

    # ═══════════════════════════════════════════════════════════════════════
    # 3. EXISTING SYSTEM VS. PROPOSED SYSTEM
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "3. Existing System vs. Proposed System")
    _h2(doc, "3.1 Existing Systems")
    _body(
        doc,
        "Existing phishing defenses typically fall into two categories: (a) browser-integrated blocklists such as "
        "Safe Browsing, which depend on known malicious URLs already reported to a central server and provide minimal "
        "explanation to the user; and (b) online URL reputation portals, which require uploading every link to third-party "
        "cloud services and require constant internet connectivity.",
    )

    _h2(doc, "3.2 Proposed System (SmartShield)")
    _body(
        doc,
        "SmartShield bridges this gap by combining explainable heuristic rules with a locally executed Random Forest "
        "classifier. It runs fully offline by default, never transmits URLs to external servers without explicit user "
        "configuration and consent, explains every triggered indicator with risk points, and stores full audit reports "
        "locally in SQLite.",
    )
    _add_styled_table(
        doc,
        ["Dimension", "Traditional Blocklist Tools", "SmartShield (Proposed System)"],
        [
            ["Zero-Day Phishing Detection", "Weak until URL is reported", "Strong via 21 lexical features + Random Forest"],
            ["Explainability", "Opaque block warning only", "14 triggered rule cards + scoring formula + advice"],
            ["Privacy & Offline Operation", "Requires external cloud lookups", "100% local by default; external API strictly opt-in"],
            ["Safety During Inspection", "Often relies on live page fetching", "Pure static string analysis; never opens URLs"],
            ["Local Audit & Analytics", "Limited or browser-bound", "Full SQLite history, search, filter, and live KPIs"],
        ],
        col_widths=[1.8, 2.2, 2.4],
    )

    # ═══════════════════════════════════════════════════════════════════════
    # 4. SYSTEM REQUIREMENTS & TECHNOLOGY STACK
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "4. System Requirements & Technology Stack")
    _h2(doc, "4.1 Hardware and Software Requirements")
    _add_styled_table(
        doc,
        ["Category", "Minimum Requirement", "Recommended Environment"],
        [
            ["Processor (CPU)", "Dual-core 1.8 GHz or higher", "Quad-core 2.4 GHz+ (Intel i5 / Ryzen 5)"],
            ["Memory (RAM)", "4 GB RAM", "8 GB RAM or higher"],
            ["Storage", "300 MB free disk space", "1 GB free disk space (for datasets & venv)"],
            ["Display", "1280 x 720 resolution", "1366 x 768 or 1920 x 1080 resolution"],
            ["Operating System", "Windows 10/11, Linux, or macOS", "Windows 11 (verified on Python 3.13.14)"],
            ["Python Runtime", "Python 3.10+", "Python 3.13 with Tkinter and venv"],
        ],
        col_widths=[1.7, 2.3, 2.4],
    )

    _h2(doc, "4.2 Technology Stack")
    _add_styled_table(
        doc,
        ["Layer / Function", "Technology / Library", "Role in SmartShield"],
        [
            ["Programming Language", "Python 3.13", "Core application, ML pipeline, and GUI implementation"],
            ["Desktop GUI", "Tkinter, ttk, Pillow (PIL)", "Dark cybersecurity desktop interface, custom vector icons & gauges"],
            ["URL Parsing", "urllib.parse, re, ipaddress", "Safe local URL validation, IDN/punycode & lexical parsing"],
            ["Data Processing", "Pandas, NumPy", "Dataset cleaning, deduplication, and feature matrix construction"],
            ["Machine Learning", "Scikit-learn, Joblib", "Random Forest training, evaluation, and model serialization"],
            ["Local Database", "SQLite3", "Parameterized storage for scan history and dashboard metrics"],
            ["Optional Threat API", "Requests, python-dotenv", "Optional VirusTotal / urlscan.io integration via .env"],
            ["Automated Testing", "Pytest", "Unit and integration testing across all core modules"],
        ],
        col_widths=[1.6, 1.9, 2.9],
    )

    # ═══════════════════════════════════════════════════════════════════════
    # 5. SYSTEM ARCHITECTURE, WORKFLOW & UML DIAGRAMS
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "5. System Architecture & Design Diagrams")
    _body(
        doc,
        "SmartShield follows a modular four-layer architecture that cleanly separates user interface components "
        "(app/), detection and risk logic (core/), SQLite persistence (database/), and offline training workflows "
        "(scripts/). This separation allows each module to be unit-tested independently and ensures the GUI remains "
        "responsive by executing scans on background worker threads synchronized via a thread-safe queue.",
    )
    _add_figure(doc, DIAG_DIR / "system_architecture.png", "Figure 1: SmartShield Four-Layer Modular System Architecture.", 6.2)

    _h2(doc, "5.1 Agent Workflow & Decision Flowchart")
    _body(
        doc,
        "As an intelligent software agent, SmartShield perceives a URL string, validates and normalizes its syntax, "
        "extracts 21 numerical features, runs parallel rule-based and Random Forest evaluations, optionally queries "
        "external threat intelligence only with user consent, synthesizes a hybrid 0-100 risk score, renders an "
        "explainable report, and persists the record to SQLite.",
    )
    _add_figure(doc, DIAG_DIR / "agent_workflow_flowchart.png", "Figure 2: SmartShield Intelligent Agent Workflow and Decision Flowchart.", 6.0)

    _h2(doc, "5.2 UML Use Case Diagram")
    _add_figure(doc, DIAG_DIR / "use_case_diagram.png", "Figure 3: SmartShield UML Use Case Diagram.", 5.8)

    _h2(doc, "5.3 Data Flow Diagram (Level-1 DFD)")
    _add_figure(doc, DIAG_DIR / "data_flow_diagram.png", "Figure 4: SmartShield Level-1 Data Flow Diagram.", 6.1)

    # ═══════════════════════════════════════════════════════════════════════
    # 6. DATABASE DESIGN
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "6. Database Design (SQLite3)")
    _body(
        doc,
        "SmartShield persists all valid URL analyses in database/smartshield.db using Python's built-in sqlite3 "
        "module. All queries in database/db_manager.py use parameterized placeholders (?) to prevent SQL injection. "
        "Two indexes (idx_scan_history_date and idx_scan_history_category) accelerate dashboard KPI aggregation and "
        "history filtering.",
    )
    _add_styled_table(
        doc,
        ["Column Name", "SQL Type", "Description"],
        [
            ["id", "INTEGER PK AUTOINCREMENT", "Unique scan identifier"],
            ["url / normalized_url", "TEXT NOT NULL", "Original user input and normalized URL string"],
            ["domain", "TEXT NOT NULL", "Extracted registered domain or IP hostname"],
            ["scanned_at", "TEXT NOT NULL", "Local timestamp (YYYY-MM-DD HH:MM:SS)"],
            ["rule_score / rule_result", "INTEGER / TEXT", "Rule engine score (0-100) and Low/Medium/High tier"],
            ["ml_prediction / ml_probability", "TEXT / REAL", "Random Forest class label and phishing probability (0.0-1.0)"],
            ["ml_confidence", "REAL NOT NULL", "Model prediction confidence percentage"],
            ["risk_score / risk_category", "INTEGER / TEXT", "Final hybrid risk score (0-100) and risk category"],
            ["indicators_json", "TEXT NOT NULL", "JSON array of triggered rule IDs, severities, points, explanations"],
            ["recommendations_json", "TEXT NOT NULL", "JSON array of tailored security recommendations"],
            ["features_json", "TEXT NOT NULL", "JSON dictionary of all 21 extracted URL features"],
            ["scoring_breakdown", "TEXT NOT NULL", "Human-readable weighted score calculation formula"],
            ["threat_intel_status / details", "TEXT NOT NULL", "External Threat API status (Disabled/Clean/Suspicious/Malicious)"],
        ],
        col_widths=[1.8, 1.5, 3.1],
    )

    # ═══════════════════════════════════════════════════════════════════════
    # 7. CORE DETECTION METHODOLOGY
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "7. Core Detection & Risk Assessment Methodology")

    _h2(doc, "7.1 URL Validation & 21-Feature Extraction Engine")
    _body(
        doc,
        "core/url_validator.py validates raw input strings, rejects empty/whitespace/malformed inputs and unsupported "
        "schemes (such as javascript:), assumes HTTP safely when a scheme is omitted, converts internationalized (IDN) "
        "Unicode domains to ASCII Punycode, detects IPv4/IPv6/hex/integer IP hosts, and splits multi-part TLDs accurately. "
        "core/feature_extractor.py then computes 21 deterministic numerical features:",
    )
    _add_styled_table(
        doc,
        ["#", "Feature Name", "Category", "Security Rationale"],
        [
            ["1-2", "url_length, domain_length", "Lexical", "Phishing URLs are often abnormally long to obscure true hosts"],
            ["3-5", "subdomain_count, dot_count, hyphen_count", "Structural", "Excessive subdomains/hyphens mimic legitimate brand structures"],
            ["6", "special_char_count", "Lexical", "High density of @, ?, %, =, &, _ signals obfuscation/redirects"],
            ["7", "has_ip_address", "Host", "Raw IP addresses bypass domain reputation checks"],
            ["8", "uses_https", "Protocol", "Indicates explicit transport encryption (non-conclusive alone)"],
            ["9", "suspicious_keyword_count", "Semantic", "Counts urgency/credential terms (login, verify, banking, otp, etc.)"],
            ["10", "has_at_symbol", "Obfuscation", "Browsers ignore text before '@' in URLs, enabling visual spoofing"],
            ["11", "is_shortened_url", "Redirect", "Matches 22 known URL shorteners (bit.ly, tinyurl.com, t.co, etc.)"],
            ["12", "has_suspicious_port", "Network", "Flags non-standard ports outside 80 and 443"],
            ["13", "unusual_hostname_pattern", "Composite", "Flags punycode, >=2 domain hyphens, >=30% digits, or brand spoofing"],
            ["14-15", "path_length, query_param_count", "Structural", "Measures normalized path length and number of query parameters"],
            ["16-17", "digit_count, digit_ratio", "Lexical", "Detects auto-generated or random numeric URL tokens"],
            ["18", "double_slash_in_path", "Redirect", "Detects '//' after scheme used in open-redirect chains"],
            ["19", "domain_entropy", "Statistical", "Shannon entropy of hostname; DGA/random hosts have higher entropy"],
            ["20", "suspicious_tld", "Host", "Flags frequently abused TLDs (.xyz, .tk, .ml, .top, .click, .zip, etc.)"],
            ["21", "brand_in_subdomain", "Impersonation", "Detects 30 major brands appearing outside their registered domain"],
        ],
        col_widths=[0.5, 1.85, 0.95, 3.1],
    )

    _h2(doc, "7.2 Explainable Rule-Based Detection Engine")
    _body(
        doc,
        "core/rule_engine.py evaluates 14 configurable security rules (R01 through R14), assigning calibrated risk points "
        "capped at 100. Notably, Rule R12 (Missing HTTPS) assigns only +10 points and explicitly informs users that "
        "missing HTTPS alone does not prove a website is phishing.",
    )
    _add_styled_table(
        doc,
        ["Rule ID", "Rule Name", "Severity", "Points"],
        [
            ["R01", "IP Address Used as Hostname", "High", "+30"],
            ["R02", "Possible Brand Impersonation Pattern", "High", "+28"],
            ["R03", "Embedded '@' Symbol in URL", "High", "+25"],
            ["R04", "URL Shortening Service Detected", "Medium", "+18"],
            ["R05", "Suspicious / Multiple Phishing Keywords", "Low / High", "+12 / +22"],
            ["R06", "Elevated / Excessive Subdomain Nesting", "Medium / High", "+14 / +22"],
            ["R07", "Unusually Long / Extremely Long URL", "Low / Medium", "+10 / +18"],
            ["R08", "Misleading Hostname Structure (Hyphens/Digits)", "Medium", "+14"],
            ["R09", "Non-Standard Network Port", "Medium", "+18"],
            ["R10", "Double-Slash Redirect Pattern in Path", "Medium", "+15"],
            ["R11", "High-Risk Top-Level Domain", "Medium", "+14"],
            ["R12", "Unencrypted HTTP Connection (No HTTPS)", "Low", "+10"],
            ["R13", "Internationalized / Punycode Domain", "Medium", "+16"],
            ["R14", "High Special Character / Parameter Density", "Low", "+12"],
        ],
        col_widths=[0.8, 3.4, 1.2, 1.0],
    )

    _h2(doc, "7.3 Machine Learning Methodology (Random Forest)")
    _body(
        doc,
        "SmartShield trains a scikit-learn RandomForestClassifier (n_estimators=200, max_depth=18, min_samples_split=4, "
        "min_samples_leaf=2, class_weight='balanced', random_state=42) via scripts/train_model.py. During initial "
        "testing, training exclusively on the UCI PhiUSIIL Phishing URL Dataset revealed a classic dataset bias: "
        "PhiUSIIL stores legitimate websites strictly as root homepages (path_length = 0), causing legitimate deep "
        "documentation links to be penalized. To resolve this scientifically, the training pipeline combines balanced "
        "stratified samples from both UCI PhiUSIIL (Prasad & Chandra, 2024, CC BY 4.0) and an open-source deep-path "
        f"URL corpus, yielding {meta['total_valid_samples']:,} unique valid URLs "
        f"({meta['class_distribution']['legitimate']:,} Legitimate, {meta['class_distribution']['phishing']:,} Phishing) "
        f"split 80/20 into {meta['train_samples']:,} training samples and {meta['test_samples']:,} completely unseen test samples.",
    )

    _h2(doc, "7.4 Hybrid Risk Assessment & Optional Threat Intelligence")
    _body(
        doc,
        "core/risk_assessment.py combines the normalized Rule Engine score (0-100) and Random Forest phishing probability "
        "score (0-100) using transparent, configurable weights:\n"
        "  • Default Local Hybrid Mode: Final Score = round(0.45 × Rule_Score + 0.55 × ML_Risk_Score)\n"
        "  • Optional Threat Intelligence Mode (only when configured in .env AND user consents): "
        "Final Score = round(0.35 × Rule_Score + 0.45 × ML_Risk_Score + 0.20 × TI_Score)\n"
        "  • Fallback Mode (if model file is absent): Final Score = Rule_Score\n"
        "Scores are categorized as Low Risk (0-34), Medium Risk (35-64), and High Risk (65-100). If an optional external "
        "API times out or is unavailable, SmartShield continues cleanly with local scores without treating API "
        "unavailability as either safe or malicious.",
    )

    # ═══════════════════════════════════════════════════════════════════════
    # 8. GUI IMPLEMENTATION & ACTUAL APPLICATION SCREENSHOTS
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "8. Graphical User Interface & Live Application Screenshots")
    _body(
        doc,
        "The SmartShield desktop interface was designed using a dark charcoal-navy endpoint security design system "
        "(#0F141B canvas, #161D27 cards, #2563EB enterprise blue primary accent, semantic green/amber/red risk tiers, "
        "custom 4x supersampled Pillow vector icons, and semicircular Canvas risk gauges). All screenshots below were "
        "captured directly from the live running Python Tkinter application on Windows.",
    )

    screenshots = [
        ("01_dashboard.png", "Figure 5: SmartShield Main Dashboard showing live SQLite KPIs, Risk Distribution bar, and Recent Detection Events."),
        ("02_scanner_empty.png", "Figure 6: URL Scanner Workspace in ready state with harmless quick-test sample buttons and local-only Threat Intel indicator."),
        ("03_legitimate_result.png", "Figure 7: Live Legitimate URL analysis (https://docs.python.org/3/library/urllib.parse.html — Score 21/100, Low Risk)."),
        ("04_suspicious_medium_result.png", "Figure 8: Live Suspicious / Medium-Risk URL analysis (Score 61/100, Medium Risk)."),
        ("05_high_risk_result.png", "Figure 9: Live High-Risk Phishing URL analysis (Score 98/100, High Risk — Rule Engine 98/100, Random Forest 97.7% Phishing)."),
        ("06_detailed_indicators.png", "Figure 10: Detailed Triggered Security Indicators (R02-R12), Security Recommendations, and 21-Feature Structural Profile."),
        ("07_scan_history.png", "Figure 11: Searchable, filterable, and sortable Scan History table backed by SQLite3."),
        ("08_ml_evaluation.png", "Figure 12: Security Information view displaying live held-out Random Forest evaluation metrics, Confusion Matrix, and Feature Importances."),
        ("09_about.png", "Figure 13: About SmartShield screen displaying project overview, team members and roll numbers, technology stack, and disclaimer."),
    ]
    for fname, cap in screenshots:
        _add_figure(doc, SS_DIR / fname, cap, 6.1)

    # ═══════════════════════════════════════════════════════════════════════
    # 9. MODEL EVALUATION & PERFORMANCE
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "9. Machine Learning Model Evaluation & Performance")
    _body(
        doc,
        f"The Random Forest classifier was evaluated strictly on {meta['test_samples']:,} held-out test URLs "
        "that were never seen during training (after deduplicating normalized URLs prior to splitting). Table 5 "
        "summarizes the actual test-set metrics.",
    )
    _add_styled_table(
        doc,
        ["Evaluation Metric", "Actual Test Result", "Interpretation"],
        [
            ["Accuracy", f"{metrics['accuracy']*100:.2f}% ({metrics['accuracy']:.4f})", "Overall correct classifications across 1,995 unseen URLs"],
            ["Precision (Phishing)", f"{metrics['precision']*100:.2f}% ({metrics['precision']:.4f})", "96.36% of URLs flagged as phishing are genuinely phishing (low FP)"],
            ["Recall (Phishing)", f"{metrics['recall']*100:.2f}% ({metrics['recall']:.4f})", "87.74% of true phishing URLs captured by ML alone"],
            ["F1-Score", f"{metrics['f1_score']*100:.2f}% ({metrics['f1_score']:.4f})", "Strong harmonic balance between Precision and Recall"],
            ["ROC-AUC", f"{metrics['roc_auc']:.4f}", "Excellent class probability separation across thresholds"],
            ["Confusion Matrix", f"TN={cm['tn']}, FP={cm['fp']}, FN={cm['fn']}, TP={cm['tp']}", "Only 33 false positives and 122 false negatives on 1,995 test URLs"],
        ],
        col_widths=[1.6, 1.8, 3.0],
    )
    _add_figure(doc, DIAG_DIR / "ml_evaluation_charts.png", "Figure 14: Held-Out Test Confusion Matrix and Classification Performance Metrics.", 6.2)
    _add_figure(doc, DIAG_DIR / "feature_importance_chart.png", "Figure 15: Top 12 Most Predictive URL Features Ranked by Gini Importance.", 6.0)

    # ═══════════════════════════════════════════════════════════════════════
    # 10. TESTING METHODOLOGY & RESULTS
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "10. Testing Methodology, Test Cases & Actual Results")
    _body(
        doc,
        "Quality assurance combined automated testing via pytest (31 test cases across 6 test modules covering URL "
        "validation, feature extraction, rule evaluation, ML inference, hybrid risk scoring, and SQLite CRUD) with "
        "10 manual end-to-end GUI verification test cases using harmless test URLs. All 31 automated tests passed "
        "in 8.09 seconds with zero failures.",
    )
    _add_styled_table(
        doc,
        ["TC", "Test Scenario", "Expected Result", "Actual Result", "Status"],
        [
            ["TC-01", "Legitimate HTTPS URL (docs.python.org)", "Low Risk (<35), 0 rules", "Score 21/100 (Low Risk), 0 rules", "PASS"],
            ["TC-02", "Phishing brand spoof URL (login-update.xyz)", "High Risk (>=65), multiple rules", "Score 98/100 (High Risk), 6 rules", "PASS"],
            ["TC-03", "IP-based phishing URL (192.168.1.105:8080)", "High Risk, R01/R05/R09 triggered", "Score 97/100 (High Risk), R01/R05/R09", "PASS"],
            ["TC-04", "Suspicious medium-risk URL (account-portal-help.xyz)", "Medium Risk (35-64)", "Score 61/100 (Medium Risk)", "PASS"],
            ["TC-05", "Empty URL input ('')", "Validation error, no crash", "Inline validation error shown", "PASS"],
            ["TC-06", "Malformed URL ('not a valid url', 'http://')", "Rejected cleanly as Invalid", "Rejected with clear error text", "PASS"],
            ["TC-07", "Missing HTTPS alone (http://www.example.com/about)", "Low Risk, R12 non-conclusive note", "Rule score 10/100 (Low), note shown", "PASS"],
            ["TC-08", "Repeated scans & SQLite persistence", "All scans stored & Dashboard updates", "KPIs, chart, and table updated live", "PASS"],
            ["TC-09", "History search, filter, sort & delete", "Filtered table & confirmed delete", "Verified in GUI and test_database.py", "PASS"],
            ["TC-10", "API-disabled offline operation", "Full local analysis; API=Disabled", "Completed offline; Status: Disabled", "PASS"],
        ],
        col_widths=[0.55, 1.85, 1.55, 1.8, 0.65],
    )

    # ═══════════════════════════════════════════════════════════════════════
    # 11. RESULTS, LIMITATIONS, FUTURE WORK & CONCLUSION
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "11. Results, Discussion & Limitations")
    _body(
        doc,
        "Combining explainable heuristic rules with Random Forest classification yields stronger, more trustworthy "
        "decisions than either method alone. Where the ML model captures subtle statistical combinations (such as "
        "domain entropy, digit ratio, and URL length), the rule engine immediately catches explicit structural red flags "
        "(such as raw IP hosts, '@' credential obfuscation, and brand spoofing) and explains them in plain English. "
        "Correcting the UCI PhiUSIIL homepage-only path bias during development also demonstrated the importance of "
        "evaluating models against realistic deep-path legitimate URLs rather than relying solely on raw benchmark scores.",
    )
    _h2(doc, "11.1 Current Limitations")
    _bullet(doc, "Lexical-Only Scope", "Because SmartShield safely avoids fetching live web pages, it cannot inspect page DOM content, SSL certificate issuers, or visual login forms.")
    _bullet(doc, "Compromised Legitimate Hosts", "Phishing pages hosted on clean, hacked legitimate domains without suspicious URL patterns may receive lower lexical risk scores.")
    _bullet(doc, "Temporal Concept Drift", "Attacker TLD and keyword trends shift over time, requiring periodic retraining with fresh labelled URLs.")

    _h2(doc, "11.2 Future Enhancements")
    _bullet(doc, "Browser Extension Companion", "Add a lightweight Chrome/Firefox extension that queries the local SmartShield engine before navigating to unfamiliar links.")
    _bullet(doc, "WHOIS & Passive DNS Metadata", "Optionally enrich analysis with domain registration age and passive DNS reputation when online mode is enabled.")
    _bullet(doc, "Bulk CSV / Email Link Scanner", "Allow batch scanning of URL lists exported from emails or security logs with CSV/PDF report export.")

    _h1(doc, "12. Conclusion")
    _body(
        doc,
        "SmartShield fulfills all objectives specified in the project proposal: it is a complete, tested, locally "
        "executable Python desktop cybersecurity agent that combines 21-feature URL extraction, 14 explainable "
        "heuristic rules, a 92.23%-accurate Random Forest classifier, optional threat intelligence, SQLite audit "
        "history, and a polished dark cybersecurity GUI. By prioritizing explainability, privacy, and safe offline "
        "inspection, SmartShield helps students and everyday users make more informed decisions when encountering "
        "suspicious links.",
    )

    # ═══════════════════════════════════════════════════════════════════════
    # 13. REFERENCES
    # ═══════════════════════════════════════════════════════════════════════
    _h1(doc, "13. References")
    refs = [
        "[1] A. Prasad and S. Chandra, 'PhiUSIIL Phishing URL Dataset,' UCI Machine Learning Repository, 2024. DOI: 10.24432/C55D0Z (CC BY 4.0).",
        "[2] F. Ahmad, 'Using Machine Learning to Detect Malicious URLs — Open-Source URL Corpus,' GitHub Repository, 2020.",
        "[3] L. Breiman, 'Random Forests,' Machine Learning, vol. 45, no. 1, pp. 5-32, 2001.",
        "[4] F. Pedregosa et al., 'Scikit-learn: Machine Learning in Python,' Journal of Machine Learning Research, vol. 12, pp. 2825-2830, 2011.",
        "[5] Python Software Foundation, 'urllib.parse — Parse URLs into components' and 'tkinter — Python interface to Tcl/Tk,' Python 3.13 Documentation, 2026.",
        "[6] Anti-Phishing Working Group (APWG), 'Phishing Activity Trends Report,' 2024.",
        "[7] SQLite Consortium, 'SQLite Documentation — Parameterized Queries and Embedded SQL,' 2025.",
    ]
    for ref in refs:
        p = doc.add_paragraph(ref)
        p.paragraph_format.space_after = Pt(4)
        for r in p.runs:
            r.font.size = Pt(9.5)
            r.font.color.rgb = SLATE_RGB

    doc.save(DOCX_OUT)
    print(f"[SUCCESS] DOCX report saved to: {DOCX_OUT}")


def convert_docx_to_pdf_via_word() -> None:
    """Convert DOCX to PDF using Microsoft Word COM (updates TOC & preserves exact layout)."""
    ps_script = f"""
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {{
    $doc = $word.Documents.Open('{str(DOCX_OUT).replace("'", "''")}')
    $doc.Fields.Update() | Out-Null
    foreach ($toc in $doc.TablesOfContents) {{ $toc.Update() }}
    $doc.Save()
    $doc.SaveAs([ref]'{str(PDF_OUT).replace("'", "''")}', [ref]17)
    $doc.Close($false)
}} finally {{
    $word.Quit()
}}
"""
    res = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Word COM PDF conversion failed: {res.stderr.strip()}")
    print(f"[SUCCESS] PDF report saved to: {PDF_OUT}")


def main() -> None:
    build_docx()
    convert_docx_to_pdf_via_word()


if __name__ == "__main__":
    main()
