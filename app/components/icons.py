"""Programmatic anti-aliased icons and SmartShield shield logo using Pillow.

All icons are drawn cleanly at 4x resolution and downsampled with LANCZOS so
they appear crisp on desktop displays without relying on emojis or external
icon packs.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple

from PIL import Image, ImageDraw, ImageTk

from app.theme import ACCENT_CYAN, ACCENT_PRIMARY, TEXT_PRIMARY, TEXT_SECONDARY

ICONS_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"


def _hex_to_rgba(hex_color: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def create_shield_logo(size: int = 36) -> Image.Image:
    """Draw the minimal geometric SmartShield security emblem."""
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer shield polygon
    cx = s // 2
    pts = [
        (cx, int(s * 0.08)),
        (int(s * 0.86), int(s * 0.22)),
        (int(s * 0.82), int(s * 0.62)),
        (cx, int(s * 0.92)),
        (int(s * 0.18), int(s * 0.62)),
        (int(s * 0.14), int(s * 0.22)),
    ]
    draw.polygon(pts, fill=_hex_to_rgba(ACCENT_PRIMARY, 255))

    # Right half subtle cyan highlight facet
    right_pts = [
        (cx, int(s * 0.08)),
        (int(s * 0.86), int(s * 0.22)),
        (int(s * 0.82), int(s * 0.62)),
        (cx, int(s * 0.92)),
    ]
    draw.polygon(right_pts, fill=_hex_to_rgba(ACCENT_CYAN, 115))

    # Inner dark shield cutout border
    inner_pts = [
        (cx, int(s * 0.17)),
        (int(s * 0.77), int(s * 0.28)),
        (int(s * 0.74), int(s * 0.59)),
        (cx, int(s * 0.83)),
        (int(s * 0.26), int(s * 0.59)),
        (int(s * 0.23), int(s * 0.28)),
    ]
    draw.polygon(inner_pts, fill=(11, 15, 21, 255))

    # Crisp verification checkmark inside shield
    stroke = max(4, int(s * 0.085))
    c1 = (int(s * 0.36), int(s * 0.50))
    c2 = (int(s * 0.47), int(s * 0.62))
    c3 = (int(s * 0.67), int(s * 0.38))
    draw.line([c1, c2, c3], fill=_hex_to_rgba(TEXT_PRIMARY, 255), width=stroke, joint="curve")

    return img.resize((size, size), Image.Resampling.LANCZOS)


def create_nav_icon(name: str, color: str = TEXT_SECONDARY, size: int = 18) -> Image.Image:
    """Render a minimal monochrome vector-style icon for sidebar navigation."""
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    rgba = _hex_to_rgba(color, 255)
    w = max(4, int(s * 0.09))

    if name == "dashboard":
        # 4-tile grid
        pad = int(s * 0.14)
        gap = int(s * 0.10)
        half = (s - 2 * pad - gap) // 2
        rects = [
            (pad, pad, pad + half, pad + half),
            (pad + half + gap, pad, s - pad, pad + half),
            (pad, pad + half + gap, pad + half, s - pad),
            (pad + half + gap, pad + half + gap, s - pad, s - pad),
        ]
        for r in rects:
            draw.rounded_rectangle(r, radius=int(s * 0.07), outline=rgba, width=w)
    elif name == "scanner":
        # Magnifying glass / radar target
        draw.ellipse(
            (int(s * 0.14), int(s * 0.14), int(s * 0.68), int(s * 0.68)),
            outline=rgba,
            width=w,
        )
        draw.line(
            [(int(s * 0.60), int(s * 0.60)), (int(s * 0.86), int(s * 0.86))],
            fill=rgba,
            width=w + 1,
        )
    elif name == "history":
        # Clock / log circle
        draw.ellipse(
            (int(s * 0.14), int(s * 0.14), int(s * 0.86), int(s * 0.86)),
            outline=rgba,
            width=w,
        )
        draw.line(
            [(int(s * 0.50), int(s * 0.28)), (int(s * 0.50), int(s * 0.52)), (int(s * 0.68), int(s * 0.60))],
            fill=rgba,
            width=w,
        )
    elif name == "security":
        # Shield outline
        cx = s // 2
        pts = [
            (cx, int(s * 0.12)),
            (int(s * 0.84), int(s * 0.25)),
            (int(s * 0.80), int(s * 0.62)),
            (cx, int(s * 0.88)),
            (int(s * 0.20), int(s * 0.62)),
            (int(s * 0.16), int(s * 0.25)),
        ]
        draw.polygon(pts, outline=rgba, width=w)
    elif name == "about":
        # Info circle
        draw.ellipse(
            (int(s * 0.14), int(s * 0.14), int(s * 0.86), int(s * 0.86)),
            outline=rgba,
            width=w,
        )
        draw.ellipse(
            (int(s * 0.45), int(s * 0.28), int(s * 0.55), int(s * 0.38)),
            fill=rgba,
        )
        draw.line(
            [(int(s * 0.50), int(s * 0.46)), (int(s * 0.50), int(s * 0.72))],
            fill=rgba,
            width=w,
        )

    return img.resize((size, size), Image.Resampling.LANCZOS)


class IconRegistry:
    """Caches PhotoImage instances so Tk does not garbage-collect them."""

    def __init__(self) -> None:
        self._cache: Dict[str, ImageTk.PhotoImage] = {}
        ICONS_DIR.mkdir(parents=True, exist_ok=True)
        # Save a clean PNG copy of the shield logo for docs/window icon use
        logo_path = ICONS_DIR / "smartshield_logo.png"
        if not logo_path.exists():
            create_shield_logo(128).save(logo_path)

    def get_logo(self, size: int = 34) -> ImageTk.PhotoImage:
        key = f"logo_{size}"
        if key not in self._cache:
            self._cache[key] = ImageTk.PhotoImage(create_shield_logo(size))
        return self._cache[key]

    def get_nav(self, name: str, active: bool = False, size: int = 17) -> ImageTk.PhotoImage:
        color = TEXT_PRIMARY if active else TEXT_SECONDARY
        key = f"nav_{name}_{color}_{size}"
        if key not in self._cache:
            self._cache[key] = ImageTk.PhotoImage(create_nav_icon(name, color=color, size=size))
        return self._cache[key]
