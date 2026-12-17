"""Generate high-resolution academic diagrams and real ML evaluation charts
for the SmartShield Project Report (DOCX/PDF) and PowerPoint Presentation (PPTX).
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DIAG_DIR = PROJECT_ROOT / "assets" / "diagrams"
DIAG_DIR.mkdir(parents=True, exist_ok=True)
META_PATH = PROJECT_ROOT / "models" / "model_metadata.json"

NAVY = "#0F172A"
SLATE = "#1E293B"
BLUE = "#2563EB"
CYAN = "#0EA5E9"
GREEN = "#10B981"
AMBER = "#F59E0B"
RED = "#EF4444"
LIGHT_BG = "#F8FAFC"
BORDER = "#CBD5E1"
TEXT_DARK = "#0F172A"
TEXT_MUTED = "#475569"


def _box(ax, x, y, w, h, title, subtitle="", fc="#FFFFFF", ec=BLUE, title_color=TEXT_DARK, lw=1.6):
    rect = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.02",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(rect)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center",
                fontsize=9.5, fontweight="bold", color=title_color, zorder=4)
        ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center",
                fontsize=7.6, color=TEXT_MUTED if fc != NAVY else "#CBD5E1", zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=9.5, fontweight="bold", color=title_color, zorder=4)


def _arrow(ax, x1, y1, x2, y2, color=TEXT_MUTED, label=""):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4, shrinkA=2, shrinkB=2),
        zorder=2
    )
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my + 0.018, label, ha="center", va="bottom",
                fontsize=7.5, color=color, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))


def generate_system_architecture() -> None:
    fig, ax = plt.subplots(figsize=(10.5, 6.2), dpi=220)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "SmartShield — Layered System Architecture",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color=NAVY)

    # Layer 1: Presentation
    ax.add_patch(patches.FancyBboxPatch((0.03, 0.74), 0.94, 0.17, boxstyle="round,pad=0.01",
                                        fc="#EFF6FF", ec="#93C5FD", lw=1.2))
    ax.text(0.05, 0.885, "PRESENTATION LAYER  (Tkinter + ttk + Pillow Desktop GUI)",
            fontsize=8.2, fontweight="bold", color=BLUE)
    _box(ax, 0.05, 0.76, 0.165, 0.095, "Dashboard", "KPIs & Risk Charts", fc="white", ec=BLUE)
    _box(ax, 0.235, 0.76, 0.175, 0.095, "URL Scanner", "Live Input & Report", fc="white", ec=BLUE)
    _box(ax, 0.43, 0.76, 0.165, 0.095, "Scan History", "Search & Audit Log", fc="white", ec=BLUE)
    _box(ax, 0.615, 0.76, 0.17, 0.095, "Security & ML", "Metrics & Confusion", fc="white", ec=BLUE)
    _box(ax, 0.805, 0.76, 0.145, 0.095, "About", "Team & Disclaimer", fc="white", ec=BLUE)

    # Layer 2: Orchestration & Validation
    ax.add_patch(patches.FancyBboxPatch((0.03, 0.50), 0.94, 0.19, boxstyle="round,pad=0.01",
                                        fc="#F8FAFC", ec=BORDER, lw=1.2))
    ax.text(0.05, 0.665, "ANALYSIS ORCHESTRATION & PREPROCESSING LAYER",
            fontsize=8.2, fontweight="bold", color=SLATE)
    _box(ax, 0.06, 0.525, 0.25, 0.11, "URL Validator", "Syntax, Scheme, IDN, IP Check", fc="white", ec=CYAN)
    _box(ax, 0.375, 0.525, 0.25, 0.11, "Feature Extractor", "21 Lexical & Structural Features", fc="white", ec=CYAN)
    _box(ax, 0.69, 0.525, 0.25, 0.11, "Hybrid Risk Scorer", "0-100 Score, Tier & Advice", fc="white", ec=GREEN)

    _arrow(ax, 0.32, 0.76, 0.185, 0.635, BLUE)
    _arrow(ax, 0.31, 0.58, 0.375, 0.58, CYAN)
    _arrow(ax, 0.815, 0.635, 0.35, 0.76, GREEN)

    # Layer 3: Detection Engines
    ax.add_patch(patches.FancyBboxPatch((0.03, 0.24), 0.94, 0.21, boxstyle="round,pad=0.01",
                                        fc="#F1F5F9", ec=BORDER, lw=1.2))
    ax.text(0.05, 0.425, "HYBRID DETECTION ENGINES",
            fontsize=8.2, fontweight="bold", color=SLATE)
    _box(ax, 0.06, 0.265, 0.26, 0.13, "Rule-Based Engine", "14 Explainable Rules (45% wt)", fc="white", ec=AMBER)
    _box(ax, 0.37, 0.265, 0.26, 0.13, "Random Forest ML", "200 Trees, Joblib (55% wt)", fc="white", ec=BLUE)
    _box(ax, 0.68, 0.265, 0.26, 0.13, "Threat Intelligence", "Optional API (.env, Opt-In)", fc="white", ec=RED)

    _arrow(ax, 0.44, 0.525, 0.19, 0.395, SLATE)
    _arrow(ax, 0.50, 0.525, 0.50, 0.395, SLATE)
    _arrow(ax, 0.56, 0.525, 0.81, 0.395, SLATE)

    _arrow(ax, 0.32, 0.33, 0.75, 0.525, AMBER)
    _arrow(ax, 0.63, 0.33, 0.815, 0.525, BLUE)
    _arrow(ax, 0.81, 0.395, 0.86, 0.525, RED)

    # Layer 4: Storage & Training Artifacts
    ax.add_patch(patches.FancyBboxPatch((0.03, 0.04), 0.94, 0.15, boxstyle="round,pad=0.01",
                                        fc="#0F172A", ec="#334155", lw=1.2))
    ax.text(0.05, 0.165, "DATA PERSISTENCE & MODEL ARTIFACTS LAYER",
            fontsize=8.2, fontweight="bold", color="#93C5FD")
    _box(ax, 0.06, 0.055, 0.27, 0.09, "SQLite3 Database", "smartshield.db (Parameterized)", fc="#1E293B", ec=CYAN, title_color="white")
    _box(ax, 0.37, 0.055, 0.26, 0.09, "Model Artifacts", "random_forest.joblib + JSON", fc="#1E293B", ec=BLUE, title_color="white")
    _box(ax, 0.67, 0.055, 0.27, 0.09, "Training Corpus", "UCI PhiUSIIL + Deep URLs", fc="#1E293B", ec=GREEN, title_color="white")

    _arrow(ax, 0.50, 0.145, 0.50, 0.265, BLUE)
    _arrow(ax, 0.67, 0.10, 0.63, 0.10, GREEN)

    plt.tight_layout()
    fig.savefig(DIAG_DIR / "system_architecture.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def generate_agent_workflow() -> None:
    fig, ax = plt.subplots(figsize=(10.0, 6.4), dpi=220)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "SmartShield — Intelligent Agent Workflow & Decision Flowchart",
            ha="center", va="center", fontsize=13, fontweight="bold", color=NAVY)

    _box(ax, 0.32, 0.84, 0.36, 0.08, "1. User Enters URL in GUI", "Static string input (never opened)", fc="#EFF6FF", ec=BLUE)
    _box(ax, 0.32, 0.70, 0.36, 0.08, "2. URL Validation & Normalization", "Scheme, hostname, IDN, port, syntax", fc="white", ec=CYAN)
    _box(ax, 0.74, 0.70, 0.22, 0.08, "Validation Error", "Show message & halt", fc="#FEF2F2", ec=RED)
    _box(ax, 0.32, 0.55, 0.36, 0.085, "3. Feature Extraction Engine", "Compute 21 lexical & host features", fc="white", ec=CYAN)

    _box(ax, 0.05, 0.37, 0.27, 0.10, "4a. Rule-Based Engine", "14 security rules -> 0-100 pts", fc="#FFFBEB", ec=AMBER)
    _box(ax, 0.365, 0.37, 0.27, 0.10, "4b. Random Forest ML", "Phishing probability -> 0-100", fc="#EFF6FF", ec=BLUE)
    _box(ax, 0.68, 0.37, 0.27, 0.10, "4c. Threat Intel (Opt.)", "Queried only if .env + consent", fc="#F8FAFC", ec=TEXT_MUTED)

    _box(ax, 0.25, 0.20, 0.50, 0.095, "5. Hybrid Risk Assessment Engine",
         "Weighted Combination -> Risk Score (0-100) + Tier (Low / Medium / High)", fc="#ECFDF5", ec=GREEN)

    _box(ax, 0.08, 0.04, 0.38, 0.095, "6a. Render Explainable GUI Report",
         "Gauge, Indicators, Features & Advice", fc=NAVY, ec=BLUE, title_color="white")
    _box(ax, 0.54, 0.04, 0.38, 0.095, "6b. Persist to SQLite History",
         "Update Dashboard KPIs & Audit Table", fc=NAVY, ec=CYAN, title_color="white")

    _arrow(ax, 0.50, 0.84, 0.50, 0.78, BLUE)
    _arrow(ax, 0.68, 0.74, 0.74, 0.74, RED, "Invalid")
    _arrow(ax, 0.50, 0.70, 0.50, 0.635, GREEN, "Valid")
    _arrow(ax, 0.42, 0.55, 0.185, 0.47, AMBER)
    _arrow(ax, 0.50, 0.55, 0.50, 0.47, BLUE)
    _arrow(ax, 0.58, 0.55, 0.815, 0.47, TEXT_MUTED)
    _arrow(ax, 0.185, 0.37, 0.38, 0.295, AMBER)
    _arrow(ax, 0.50, 0.37, 0.50, 0.295, BLUE)
    _arrow(ax, 0.815, 0.37, 0.62, 0.295, TEXT_MUTED)
    _arrow(ax, 0.40, 0.20, 0.27, 0.135, GREEN)
    _arrow(ax, 0.60, 0.20, 0.73, 0.135, GREEN)

    plt.tight_layout()
    fig.savefig(DIAG_DIR / "agent_workflow_flowchart.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def generate_use_case_diagram() -> None:
    fig, ax = plt.subplots(figsize=(9.5, 5.6), dpi=220)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.95, "SmartShield — UML Use Case Diagram",
            ha="center", va="center", fontsize=13, fontweight="bold", color=NAVY)

    # System boundary
    ax.add_patch(patches.FancyBboxPatch((0.24, 0.07), 0.52, 0.81, boxstyle="round,pad=0.01",
                                        fc="#F8FAFC", ec=BLUE, lw=1.6))
    ax.text(0.50, 0.85, "SmartShield Desktop Application", ha="center", va="center",
            fontsize=10, fontweight="bold", color=BLUE)

    # Actors
    def _actor(x, y, name):
        ax.add_patch(patches.Circle((x, y + 0.08), 0.025, fc="white", ec=NAVY, lw=1.6))
        ax.plot([x, x], [y + 0.055, y - 0.015], color=NAVY, lw=1.6)
        ax.plot([x - 0.03, x + 0.03], [y + 0.03, y + 0.03], color=NAVY, lw=1.6)
        ax.plot([x, x - 0.025], [y - 0.015, y - 0.065], color=NAVY, lw=1.6)
        ax.plot([x, x + 0.025], [y - 0.015, y - 0.065], color=NAVY, lw=1.6)
        ax.text(x, y - 0.10, name, ha="center", va="center", fontsize=9, fontweight="bold", color=NAVY)

    _actor(0.10, 0.48, "End User /\nStudent")
    _actor(0.90, 0.48, "External Threat\nIntel API (Opt.)")

    use_cases = [
        (0.50, 0.76, "Submit & Validate URL"),
        (0.50, 0.65, "Run Hybrid Rule + ML Analysis"),
        (0.50, 0.54, "View Explainable Risk Report"),
        (0.50, 0.43, "Monitor Security Dashboard"),
        (0.50, 0.32, "Search, Filter & Delete History"),
        (0.50, 0.21, "Inspect ML Model Evaluation"),
        (0.50, 0.12, "Optional Reputation Lookup"),
    ]
    for cx, cy, label in use_cases:
        ell = patches.Ellipse((cx, cy), 0.38, 0.075, fc="white", ec=SLATE, lw=1.3, zorder=3)
        ax.add_patch(ell)
        ax.text(cx, cy, label, ha="center", va="center", fontsize=8.6, fontweight="bold", color=TEXT_DARK, zorder=4)
        ax.plot([0.135, cx - 0.19], [0.49, cy], color=TEXT_MUTED, lw=1.1, zorder=1)

    ax.plot([0.865, 0.69], [0.49, 0.12], color=RED, lw=1.2, ls="--", zorder=1)
    ax.text(0.79, 0.26, "<<opt-in>>", fontsize=7.5, color=RED, fontweight="bold")

    plt.tight_layout()
    fig.savefig(DIAG_DIR / "use_case_diagram.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def generate_dfd() -> None:
    fig, ax = plt.subplots(figsize=(10.2, 5.4), dpi=220)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.95, "SmartShield — Level-1 Data Flow Diagram (DFD)",
            ha="center", va="center", fontsize=13, fontweight="bold", color=NAVY)

    # External Entity
    _box(ax, 0.03, 0.44, 0.14, 0.14, "User", "External Entity", fc="#EFF6FF", ec=BLUE)

    # Processes (rounded circles/boxes)
    _box(ax, 0.23, 0.64, 0.19, 0.14, "1.0 Validate &\nExtract Features", "21 URL Attributes", fc="white", ec=CYAN)
    _box(ax, 0.49, 0.72, 0.19, 0.13, "2.0 Rule-Based\nAnalysis", "14 Heuristic Rules", fc="#FFFBEB", ec=AMBER)
    _box(ax, 0.49, 0.48, 0.19, 0.13, "3.0 Random Forest\nInference", "Phishing Prob.", fc="#EFF6FF", ec=BLUE)
    _box(ax, 0.49, 0.24, 0.19, 0.13, "4.0 Hybrid Risk\nAssessment", "0-100 Score & Tier", fc="#ECFDF5", ec=GREEN)

    # Data Stores
    _box(ax, 0.76, 0.50, 0.20, 0.11, "D1: ML Model", "random_forest.joblib", fc="#F1F5F9", ec=SLATE)
    _box(ax, 0.76, 0.25, 0.20, 0.11, "D2: SQLite DB", "smartshield.db", fc="#F1F5F9", ec=SLATE)
    _box(ax, 0.76, 0.73, 0.20, 0.11, "E2: Threat API", "Optional (.env)", fc="#FEF2F2", ec=RED)

    _arrow(ax, 0.17, 0.55, 0.23, 0.70, BLUE, "Raw URL")
    _arrow(ax, 0.42, 0.74, 0.49, 0.78, CYAN, "Features")
    _arrow(ax, 0.42, 0.67, 0.49, 0.56, CYAN, "Vector")
    _arrow(ax, 0.76, 0.555, 0.68, 0.555, SLATE, "Model")
    _arrow(ax, 0.585, 0.72, 0.585, 0.61, AMBER)
    _arrow(ax, 0.585, 0.48, 0.585, 0.37, BLUE)
    _arrow(ax, 0.68, 0.305, 0.76, 0.305, GREEN, "Save Scan")
    _arrow(ax, 0.76, 0.785, 0.68, 0.34, RED)
    _arrow(ax, 0.49, 0.30, 0.17, 0.47, GREEN, "Risk Report & Advice")

    plt.tight_layout()
    fig.savefig(DIAG_DIR / "data_flow_diagram.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def generate_ml_charts() -> None:
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    metrics = meta["metrics"]
    cm = np.array(meta["confusion_matrix"]["matrix"])
    importances = meta["feature_importances"][:12]

    # 1. Combined Confusion Matrix + Evaluation Metrics Chart
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3), dpi=220)
    fig.patch.set_facecolor("white")

    # Left: Confusion Matrix Heatmap
    im = ax1.imshow(cm, cmap="Blues")
    ax1.set_xticks([0, 1])
    ax1.set_yticks([0, 1])
    ax1.set_xticklabels(["Predicted\nLegitimate", "Predicted\nPhishing"], fontsize=9, fontweight="bold")
    ax1.set_yticklabels(["Actual\nLegitimate", "Actual\nPhishing"], fontsize=9, fontweight="bold")
    ax1.set_title("Confusion Matrix (1,995 Held-Out Test URLs)", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)

    cell_labels = [["TN", "FP"], ["FN", "TP"]]
    for i in range(2):
        for j in range(2):
            val = cm[i, j]
            txt_col = "white" if val > cm.max() * 0.5 else NAVY
            ax1.text(j, i, f"{val:,}\n({cell_labels[i][j]})", ha="center", va="center",
                     fontsize=12, fontweight="bold", color=txt_col)

    # Right: Metrics Bar Chart
    names = ["Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC"]
    vals = [
        metrics["accuracy"] * 100,
        metrics["precision"] * 100,
        metrics["recall"] * 100,
        metrics["f1_score"] * 100,
        metrics["roc_auc"] * 100,
    ]
    colors = [BLUE, CYAN, GREEN, AMBER, "#6366F1"]
    bars = ax2.bar(names, vals, color=colors, width=0.58, edgecolor="none")
    ax2.set_ylim(0, 108)
    ax2.set_ylabel("Score (%)", fontsize=9, fontweight="bold", color=TEXT_DARK)
    ax2.set_title("Random Forest Test Performance Metrics", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    for bar, v in zip(bars, vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 1.8, f"{v:.2f}%",
                 ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=NAVY)

    plt.tight_layout(pad=1.8)
    fig.savefig(DIAG_DIR / "ml_evaluation_charts.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    # 2. Top 12 Feature Importances Chart
    fig, ax = plt.subplots(figsize=(9.2, 4.6), dpi=220)
    fig.patch.set_facecolor("white")
    feat_names = [item["feature"].replace("_", " ").title() for item in reversed(importances)]
    feat_vals = [item["importance"] * 100 for item in reversed(importances)]

    bar_colors = [BLUE if i < 9 else CYAN for i in range(len(feat_vals))]
    bars = ax.barh(feat_names, feat_vals, color=bar_colors, height=0.62)
    ax.set_xlabel("Gini Feature Importance (%)", fontsize=9.5, fontweight="bold", color=TEXT_DARK)
    ax.set_title("Top 12 Most Predictive URL Features (Random Forest Classifier)",
                 fontsize=11, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlim(0, max(feat_vals) * 1.18)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for bar, v in zip(bars, feat_vals):
        ax.text(v + 0.6, bar.get_y() + bar.get_height() / 2, f"{v:.2f}%",
                va="center", ha="left", fontsize=8.5, fontweight="bold", color=NAVY)

    plt.tight_layout()
    fig.savefig(DIAG_DIR / "feature_importance_chart.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    generate_system_architecture()
    generate_agent_workflow()
    generate_use_case_diagram()
    generate_dfd()
    generate_ml_charts()
    print(f"[SUCCESS] Generated all diagrams in {DIAG_DIR}")


if __name__ == "__main__":
    main()
