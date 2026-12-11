#!/usr/bin/env python3
"""
Generate a print-ready 24" x 18" yard sign for The Lights on Radcliffe.

Outputs (in the same directory as this script):
  - yard-sign-24x18.html       Editable HTML/SVG source
  - yard-sign-24x18.pdf        Exact 24" x 18" vector print-ready PDF
  - yard-sign-24x18-300dpi.png Exact 7200 x 5400 px (300 DPI) print-ready PNG
  - yard-sign-24x18-150dpi.png Exact 3600 x 2700 px (150 DPI) easy-upload PNG

Usage:
  uv run --with segno --with opencv-python-headless python3 build_sign.py
"""

from __future__ import annotations

import io
import math
import random
import shutil
import subprocess
from pathlib import Path

import segno

OUT_DIR = Path(__file__).resolve().parent
URL_QR = "https://www.lights-on-radcliffe.com"
URL_DISPLAY = "lights-on-radcliffe.com"


def generate_qr_svg(url: str) -> str:
    """Generate an ultra-crisp pure-vector QR code with explicit viewBox and merged dark runs."""
    qr = segno.make(url, error="m")
    matrix = qr.matrix
    n = len(matrix)
    cmds: list[str] = []
    for r, row in enumerate(matrix):
        c = 0
        while c < n:
            if row[c]:
                start = c
                while c < n and row[c]:
                    c += 1
                w = c - start
                cmds.append(f"M{start} {r}h{w}v1h-{w}z")
            else:
                c += 1
    path_d = "".join(cmds)
    return (
        f'<svg class="qr-svg" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {n} {n}" preserveAspectRatio="xMidYMid meet" shape-rendering="crispEdges">'
        f'<path d="{path_d}" fill="#000000"/>'
        f"</svg>"
    )


def generate_starfield_svg() -> str:
    """Deterministic festive twinkling starfield across the 2400x1800 canvas."""
    rng = random.Random(883)
    parts: list[str] = []

    # Soft tiny dots, avoiding text/icon zones
    for _ in range(95):
        x = rng.uniform(80, 2320)
        y = rng.uniform(70, 1710)
        if 110 < x < 1420 and 240 < y < 1440 and rng.random() < 0.85:
            continue
        if 1380 < x < 2300 and 220 < y < 1440 and rng.random() < 0.92:
            continue
        if 110 < x < 2290 and 1440 < y < 1730:
            continue
        r = rng.uniform(1.5, 3.4)
        color = rng.choice(["#ffffff", "#e0f2fe", "#fef08a", "#bae6fd"])
        op = rng.uniform(0.24, 0.78)
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{color}" opacity="{op:.2f}"/>')

    # Crisp 4-point sparkle stars placed ONLY in clean open sky pockets
    sparkles = [
        (132, 222, 16, "#f5c542", 0.88),
        (2258, 206, 17, "#38bdf8", 0.86),
        (1348, 260, 15, "#f5c542", 0.82),
        (1352, 745, 13, "#38bdf8", 0.72),
        (1335, 1185, 14, "#f5c542", 0.72),
        (1065, 220, 13, "#ffffff", 0.72),
        (1785, 192, 15, "#f5c542", 0.84),
        (2276, 1368, 15, "#f5c542", 0.82),
    ]
    for cx, cy, s, col, op in sparkles:
        inner = s * 0.24
        d = (
            f"M {cx} {cy - s} "
            f"Q {cx} {cy} {cx + s} {cy} "
            f"Q {cx} {cy} {cx} {cy + s} "
            f"Q {cx} {cy} {cx - s} {cy} "
            f"Q {cx} {cy} {cx} {cy - s} Z"
        )
        parts.append(f'<path d="{d}" fill="{col}" opacity="{op:.2f}"/>')
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{inner:.1f}" fill="#ffffff" opacity="{min(1.0, op + 0.15):.2f}"/>')

    return "\n".join(parts)


def generate_light_string_svg() -> str:
    """Festive C9 Christmas light strand gracefully scalloped across the top edge."""
    # Four gentle scalloped swags spanning x=60..2340
    swags = [
        (45, 58, 335, 138, 625, 62),
        (625, 62, 912, 140, 1200, 62),
        (1200, 62, 1488, 140, 1775, 62),
        (1775, 62, 2065, 138, 2355, 58),
    ]
    palette = [
        ("#ef4444", "#fca5a5", "rgba(239,68,68,0.55)"),    # Holiday red
        ("#f5c542", "#fef08a", "rgba(245,197,66,0.55)"),   # Warm gold
        ("#38bdf8", "#bae6fd", "rgba(56,189,248,0.55)"),   # Ice cyan
        ("#10b981", "#a7f3d0", "rgba(16,185,129,0.55)"),   # Emerald green
    ]

    wire_paths: list[str] = []
    bulbs: list[str] = []
    bulb_idx = 0

    for x0, y0, cx, cy, x1, y1 in swags:
        wire_paths.append(
            f'<path d="M {x0} {y0} Q {cx} {cy} {x1} {y1}" '
            f'fill="none" stroke="#1e293b" stroke-width="5.5" stroke-linecap="round"/>'
        )
        wire_paths.append(
            f'<path d="M {x0} {y0} Q {cx} {cy} {x1} {y1}" '
            f'fill="none" stroke="#334155" stroke-width="2" stroke-linecap="round" opacity="0.7"/>'
        )

        # Place 7 bulbs evenly along each quadratic Bezier swag
        for k in range(1, 8):
            t = k / 8.0
            mt = 1.0 - t
            bx = mt * mt * x0 + 2 * mt * t * cx + t * t * x1
            by = mt * mt * y0 + 2 * mt * t * cy + t * t * y1
            # Tangent for slight natural dangle angle
            dx = 2 * mt * (cx - x0) + 2 * t * (x1 - cx)
            dy = 2 * mt * (cy - y0) + 2 * t * (y1 - cy)
            angle = math.degrees(math.atan2(dy, dx)) * 0.25

            main_c, hi_c, _ = palette[bulb_idx % len(palette)]
            glow_id = f"glow-{bulb_idx % len(palette)}"
            bulb_idx += 1

            bulbs.append(
                f'<g transform="translate({bx:.1f}, {by:.1f}) rotate({angle:.1f})">'
                f'  <circle cx="0" cy="24" r="46" fill="url(#{glow_id})"/>'
                f'  <rect x="-5.5" y="-2" width="11" height="11" rx="2.5" fill="#1e293b" stroke="#475569" stroke-width="1.2"/>'
                f'  <path d="M -7 9 C -11 19, -9 34, 0 40 C 9 34, 11 19, 7 9 Z" fill="{main_c}"/>'
                f'  <ellipse cx="-2.8" cy="20" rx="2.3" ry="6.2" fill="{hi_c}" opacity="0.82"/>'
                f'</g>'
            )

    return "\n".join(wire_paths + bulbs)


def generate_yard_silhouette_svg() -> str:
    """
    Subtle glowing vector homage to the actual Radcliffe yard show:
    compact arches & mini trees tucked cleanly on the bottom-left flank,
    and a glowing mini MegaTree + star tucked cleanly on the bottom-right flank,
    leaving the centered courtesy line 100% unobstructed.
    """
    parts: list[str] = []
    base_y = 1712

    # Bottom-left flank (x=135..510): 2 mini trees + 2 glowing arches
    for tx, tw, th in [(152, 18, 42), (205, 20, 48)]:
        parts.append(
            f'<polygon points="{tx},{base_y - th} {tx - tw},{base_y} {tx + tw},{base_y}" '
            f'fill="rgba(16,185,129,0.12)" stroke="#10b981" stroke-width="2" opacity="0.55"/>'
        )

    for ax in [290, 392]:
        parts.append(
            f'<path d="M {ax - 44} {base_y} A 44 44 0 0 1 {ax + 44} {base_y}" '
            f'fill="none" stroke="#38bdf8" stroke-width="7" opacity="0.18" stroke-linecap="round"/>'
        )
        parts.append(
            f'<path d="M {ax - 44} {base_y} A 44 44 0 0 1 {ax + 44} {base_y}" '
            f'fill="none" stroke="#bae6fd" stroke-width="2.4" opacity="0.60" stroke-linecap="round"/>'
        )

    # Bottom-right flank (x=1960..2268): 2 glowing arches + compact MegaTree with star
    for ax in [1970, 2072]:
        parts.append(
            f'<path d="M {ax - 44} {base_y} A 44 44 0 0 1 {ax + 44} {base_y}" '
            f'fill="none" stroke="#38bdf8" stroke-width="7" opacity="0.18" stroke-linecap="round"/>'
        )
        parts.append(
            f'<path d="M {ax - 44} {base_y} A 44 44 0 0 1 {ax + 44} {base_y}" '
            f'fill="none" stroke="#bae6fd" stroke-width="2.4" opacity="0.60" stroke-linecap="round"/>'
        )

    # Compact glowing MegaTree tucked cleanly below right end of URL bar
    mx, mw, mh = 2195, 38, 72
    parts.append(
        f'<polygon points="{mx},{base_y - mh} {mx - mw},{base_y} {mx + mw},{base_y}" '
        f'fill="rgba(220,38,38,0.16)"/>'
    )
    for i in range(-3, 4):
        bx = mx + i * (mw / 3.2)
        col = "#ef4444" if i % 2 == 0 else "#38bdf8"
        parts.append(
            f'<line x1="{mx}" y1="{base_y - mh}" x2="{bx:.1f}" y2="{base_y}" '
            f'stroke="{col}" stroke-width="2" opacity="0.58"/>'
        )
    sy = base_y - mh - 4
    parts.append(
        f'<circle cx="{mx}" cy="{sy}" r="16" fill="url(#glow-1)" opacity="0.80"/>'
        f'<path d="M {mx} {sy - 11} L {mx + 3.1} {sy - 3.1} L {mx + 11} {sy - 2.1} '
        f'L {mx + 4.8} {sy + 3.1} L {mx + 6.6} {sy + 11} L {mx} {sy + 6.6} '
        f'L {mx - 6.6} {sy + 11} L {mx - 4.8} {sy + 3.1} L {mx - 11} {sy - 2.1} '
        f'L {mx - 3.1} {sy - 3.1} Z" fill="#f5c542" opacity="0.95"/>'
    )

    return "\n".join(parts)


def build_html() -> str:
    qr_svg = generate_qr_svg(URL_QR)
    starfield = generate_starfield_svg()
    lights = generate_light_string_svg()
    silhouette = generate_yard_silhouette_svg()

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>The Lights on Radcliffe — 24×18 Yard Sign</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&display=swap" rel="stylesheet">
<style>
  @page {{
    size: 24in 18in;
    margin: 0;
  }}

  *, *::before, *::after {{
    box-sizing: border-box;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }}

  html, body {{
    margin: 0;
    padding: 0;
    width: 24in;
    height: 18in;
    overflow: hidden;
    background: #080d1a;
    font-family: 'Inter', 'Liberation Sans', 'DejaVu Sans', system-ui, sans-serif;
  }}

  /* Canvas uses 2400px x 1800px coordinate grid scaled cleanly onto 24in x 18in (1in = 100px = 96csspx * 1.041667) */
  .sign-stage {{
    position: relative;
    width: 2400px;
    height: 1800px;
    transform: scale(0.96);
    transform-origin: top left;
    background:
      radial-gradient(ellipse 72% 52% at 28% 18%, rgba(56, 189, 248, 0.20), transparent 62%),
      radial-gradient(ellipse 56% 48% at 86% 24%, rgba(220, 38, 38, 0.16), transparent 60%),
      radial-gradient(ellipse 65% 42% at 50% 96%, rgba(245, 197, 66, 0.11), transparent 65%),
      linear-gradient(165deg, #0b1328 0%, #080d1a 52%, #060a14 100%);
    overflow: hidden;
    color: #f1f5f9;
  }}

  .bg-svg {{
    position: absolute;
    inset: 0;
    width: 2400px;
    height: 1800px;
    pointer-events: none;
  }}

  /* Decorative print-safe double frame (0.68in inset from trim) */
  .frame-outer {{
    position: absolute;
    inset: 68px;
    border-radius: 42px;
    border: 4px solid rgba(245, 197, 66, 0.36);
    box-shadow:
      inset 0 0 0 10px rgba(8, 13, 26, 0.55),
      inset 0 0 0 12.5px rgba(56, 189, 248, 0.26),
      0 0 60px rgba(56, 189, 248, 0.10);
    pointer-events: none;
  }}

  /* Main content grid inside safe margin */
  .content {{
    position: relative;
    z-index: 5;
    width: 100%;
    height: 100%;
    padding: 158px 128px 98px 128px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  .top-main {{
    display: grid;
    grid-template-columns: 1.24fr 0.92fr;
    gap: 66px;
    align-items: center;
    flex: 1;
  }}

  /* ==================== LEFT COLUMN ==================== */
  .left-col {{
    display: flex;
    flex-direction: column;
    align-items: flex-start;
  }}

  .brand-lockup {{
    display: inline-flex;
    align-items: center;
    gap: 18px;
    padding: 12px 28px 12px 18px;
    border-radius: 999px;
    background: rgba(17, 28, 51, 0.88);
    border: 2.5px solid rgba(245, 197, 66, 0.48);
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35), 0 0 28px rgba(245, 197, 66, 0.14);
    margin-bottom: 34px;
  }}

  .brand-emblem {{
    width: 54px;
    height: 54px;
    flex-shrink: 0;
  }}

  .brand-name {{
    font-size: 36px;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #f8fafc;
    line-height: 1;
  }}

  .headline {{
    margin: 0 0 24px 0;
    font-size: 156px;
    font-weight: 900;
    line-height: 0.95;
    letter-spacing: -0.035em;
    color: #ffffff;
    text-shadow: 0 10px 36px rgba(0, 0, 0, 0.65);
  }}

  .headline-accent {{
    display: block;
    color: #f5c542;
    text-shadow:
      0 6px 28px rgba(245, 197, 66, 0.34),
      0 10px 36px rgba(0, 0, 0, 0.65);
  }}

  .subhead {{
    margin: 0 0 42px 0;
    font-size: 46px;
    font-weight: 600;
    line-height: 1.28;
    color: #dbeafe;
    max-width: 1120px;
  }}

  /* Two signature info cards matching styles.css */
  .info-row {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 28px;
    width: 100%;
    margin-bottom: 38px;
  }}

  .info-card {{
    background: linear-gradient(155deg, rgba(17, 28, 51, 0.96), rgba(12, 20, 38, 0.96));
    border-radius: 28px;
    padding: 28px 34px;
    border: 3px solid rgba(148, 179, 255, 0.24);
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.38);
  }}

  .info-card.fm-card {{
    border-color: rgba(56, 189, 248, 0.62);
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.38), 0 0 36px rgba(56, 189, 248, 0.16);
  }}

  .info-card.hours-card {{
    border-color: rgba(245, 197, 66, 0.50);
  }}

  .info-eyebrow {{
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 25px;
    font-weight: 800;
    letter-spacing: 0.11em;
    text-transform: uppercase;
    color: #94a3b8;
    margin-bottom: 10px;
  }}

  .info-value-fm {{
    font-size: 86px;
    font-weight: 900;
    line-height: 1;
    letter-spacing: -0.025em;
    color: #38bdf8;
    text-shadow: 0 0 30px rgba(56, 189, 248, 0.45);
  }}

  .info-value-hours {{
    font-size: 76px;
    font-weight: 900;
    line-height: 1.13;
    letter-spacing: -0.03em;
    color: #f5c542;
  }}

  .info-sub {{
    margin-top: 8px;
    font-size: 27px;
    font-weight: 600;
    color: #cbd5e1;
  }}

  /* Feature list */
  .features {{
    display: flex;
    flex-direction: column;
    gap: 18px;
    width: 100%;
  }}

  .feat-item {{
    display: flex;
    align-items: center;
    gap: 20px;
    font-size: 36px;
    font-weight: 600;
    color: #f1f5f9;
    line-height: 1.2;
  }}

  .feat-icon {{
    width: 52px;
    height: 52px;
    border-radius: 15px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}

  .feat-icon.red {{
    background: rgba(220, 38, 38, 0.22);
    border: 2px solid rgba(239, 68, 68, 0.58);
  }}

  .feat-icon.cyan {{
    background: rgba(56, 189, 248, 0.18);
    border: 2px solid rgba(56, 189, 248, 0.55);
  }}

  .feat-icon.green {{
    background: rgba(16, 185, 129, 0.18);
    border: 2px solid rgba(16, 185, 129, 0.55);
  }}

  .feat-item strong {{
    color: #ffffff;
    font-weight: 800;
  }}

  /* ==================== RIGHT COLUMN (QR CARD) ==================== */
  .right-col {{
    display: flex;
    justify-content: center;
    align-items: center;
  }}

  .qr-card {{
    width: 850px;
    background: #ffffff;
    border-radius: 44px;
    overflow: hidden;
    box-shadow:
      0 26px 70px rgba(0, 0, 0, 0.65),
      0 0 0 6px rgba(245, 197, 66, 0.85),
      0 0 64px rgba(56, 189, 248, 0.25);
    display: flex;
    flex-direction: column;
    align-items: center;
  }}

  .qr-card-header {{
    width: 100%;
    background: linear-gradient(135deg, #ef4444 0%, #b91c1c 100%);
    padding: 30px 36px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 18px;
    color: #ffffff;
    font-size: 42px;
    font-weight: 900;
    letter-spacing: 0.055em;
    text-transform: uppercase;
    text-shadow: 0 3px 10px rgba(0, 0, 0, 0.25);
  }}

  .qr-body {{
    padding: 54px 54px 28px 54px;
    display: flex;
    flex-direction: column;
    align-items: center;
    width: 100%;
    background: #ffffff;
  }}

  .qr-frame {{
    width: 710px;
    height: 710px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #ffffff;
  }}

  .qr-svg {{
    width: 100%;
    height: 100%;
    display: block;
  }}

  .qr-footer {{
    width: 100%;
    padding: 16px 36px 38px 36px;
    text-align: center;
    background: #ffffff;
  }}

  .qr-caption {{
    font-size: 36px;
    font-weight: 900;
    color: #080d1a;
    letter-spacing: -0.015em;
    margin-bottom: 6px;
  }}

  .qr-subcaption {{
    font-size: 27px;
    font-weight: 700;
    color: #475569;
    letter-spacing: 0.02em;
  }}

  /* ==================== BOTTOM URL BAR ==================== */
  .bottom-zone {{
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 20px;
    margin-top: 26px;
  }}

  .url-bar {{
    width: 100%;
    background: linear-gradient(135deg, #0f2447 0%, #111c33 55%, #0e203d 100%);
    border: 4px solid #38bdf8;
    border-radius: 999px;
    padding: 24px 56px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 28px;
    box-shadow:
      0 16px 40px rgba(0, 0, 0, 0.55),
      0 0 42px rgba(56, 189, 248, 0.25);
  }}

  .url-label {{
    font-size: 34px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #080d1a;
    background: #f5c542;
    padding: 10px 26px;
    border-radius: 999px;
    flex-shrink: 0;
  }}

  .url-text {{
    font-size: 86px;
    font-weight: 900;
    letter-spacing: -0.02em;
    color: #ffffff;
    line-height: 1;
    text-shadow: 0 4px 18px rgba(56, 189, 248, 0.30);
  }}

  .courtesy-line {{
    font-size: 30px;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: #94a3b8;
    text-align: center;
  }}

  .courtesy-line span {{
    color: #f5c542;
    margin: 0 16px;
  }}
</style>
</head>
<body>
  <div class="sign-stage">
    <!-- Background vector art: aurora glows, starfield, top C9 string lights, bottom yard silhouette -->
    <svg class="bg-svg" viewBox="0 0 2400 1800" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="glow-0" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="#ef4444" stop-opacity="0.62"/>
          <stop offset="45%" stop-color="#ef4444" stop-opacity="0.20"/>
          <stop offset="100%" stop-color="#ef4444" stop-opacity="0"/>
        </radialGradient>
        <radialGradient id="glow-1" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="#f5c542" stop-opacity="0.62"/>
          <stop offset="45%" stop-color="#f5c542" stop-opacity="0.20"/>
          <stop offset="100%" stop-color="#f5c542" stop-opacity="0"/>
        </radialGradient>
        <radialGradient id="glow-2" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.62"/>
          <stop offset="45%" stop-color="#38bdf8" stop-opacity="0.20"/>
          <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
        </radialGradient>
        <radialGradient id="glow-3" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="#10b981" stop-opacity="0.62"/>
          <stop offset="45%" stop-color="#10b981" stop-opacity="0.20"/>
          <stop offset="100%" stop-color="#10b981" stop-opacity="0"/>
        </radialGradient>
      </defs>

      {starfield}
      {silhouette}
      {lights}
    </svg>

    <div class="frame-outer"></div>

    <div class="content">
      <div class="top-main">
        <!-- LEFT COLUMN -->
        <div class="left-col">
          <div class="brand-lockup">
            <!-- Exact Lights on Radcliffe star emblem from assets/favicon.svg -->
            <svg class="brand-emblem" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
              <rect width="64" height="64" rx="14" fill="#080d1a" stroke="#f5c542" stroke-opacity="0.35" stroke-width="2"/>
              <path d="M32 8l6.2 14.2L53.5 24l-11.6 10.2 3.4 15.1L32 41.4 18.7 49.3l3.4-15.1L10.5 24l15.3-1.8z" fill="#f5c542"/>
              <circle cx="32" cy="31" r="6" fill="#38bdf8"/>
            </svg>
            <span class="brand-name">The Lights on Radcliffe</span>
          </div>

          <h1 class="headline">
            PICK THE
            <span class="headline-accent">NEXT SONG!</span>
          </h1>

          <p class="subhead">
            Control our synchronized light show right from your phone.
          </p>

          <div class="info-row">
            <div class="info-card fm-card">
              <div class="info-eyebrow">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M4.9 19.1C1 15.2 1 8.8 4.9 4.9"/>
                  <path d="M7.8 16.2c-2.3-2.3-2.3-6.1 0-8.5"/>
                  <circle cx="12" cy="12" r="2" fill="#38bdf8"/>
                  <path d="M16.2 7.8c2.3 2.3 2.3 6.1 0 8.5"/>
                  <path d="M19.1 4.9C23 8.8 23 15.2 19.1 19.1"/>
                </svg>
                Tune Car Radio
              </div>
              <div class="info-value-fm">88.3 FM</div>
              <div class="info-sub">Music synced to the lights</div>
            </div>

            <div class="info-card hours-card">
              <div class="info-eyebrow">
                <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#f5c542" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
                  <circle cx="12" cy="12" r="9.5"/>
                  <polyline points="12 6.5 12 12 15.8 14"/>
                </svg>
                Nightly Show
              </div>
              <div class="info-value-hours">5 – 10 PM</div>
              <div class="info-sub">December 1 – January 6</div>
            </div>
          </div>

          <div class="features">
            <div class="feat-item">
              <span class="feat-icon red">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#fca5a5" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M9 18V5l12-2v13"/>
                  <circle cx="6" cy="18" r="3"/>
                  <circle cx="18" cy="16" r="3"/>
                </svg>
              </span>
              <span><strong>Pick what plays next</strong> &amp; see what's playing live</span>
            </div>

            <div class="feat-item">
              <span class="feat-icon cyan">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#7dd3fc" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
                  <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
                </svg>
              </span>
              <span><strong>Explore how it works</strong> &amp; watch show videos</span>
            </div>

            <div class="feat-item">
              <span class="feat-icon green">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="#6ee7b7" stroke="#6ee7b7" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>
                </svg>
              </span>
              <span><strong>Free show</strong> · Support Second Harvest Food Bank</span>
            </div>
          </div>
        </div>

        <!-- RIGHT COLUMN: HIGH-CONTRAST SCANNABLE QR CARD -->
        <div class="right-col">
          <div class="qr-card">
            <div class="qr-card-header">
              <svg width="42" height="42" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
                <path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/>
                <circle cx="12" cy="13" r="3.5"/>
              </svg>
              Scan With Camera
            </div>
            <div class="qr-body">
              <div class="qr-frame">
                {qr_svg}
              </div>
            </div>
            <div class="qr-footer">
              <div class="qr-caption">Open Show Website</div>
              <div class="qr-subcaption">Pick a Song &bull; Show Info &bull; Donate</div>
            </div>
          </div>
        </div>
      </div>

      <!-- BOTTOM FULL-WIDTH URL BANNER -->
      <div class="bottom-zone">
        <div class="url-bar">
          <span class="url-label">Or Visit</span>
          <span class="url-text">{URL_DISPLAY}</span>
        </div>
        <div class="courtesy-line">
          Please dim headlights while parked <span>&bull;</span> Keep neighbors' driveways clear
        </div>
      </div>
    </div>
  </div>
</body>
</html>
"""


def main() -> None:
    html_path = OUT_DIR / "yard-sign-24x18.html"
    pdf_path = OUT_DIR / "yard-sign-24x18.pdf"
    png_300_prefix = OUT_DIR / "yard-sign-24x18-300dpi"
    png_150_prefix = OUT_DIR / "yard-sign-24x18-150dpi"

    html_path.write_text(build_html(), encoding="utf-8")
    print(f"Wrote {html_path}")

    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        raise RuntimeError("google-chrome not found")

    subprocess.run(
        [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--run-all-compositor-stages-before-draw",
            "--virtual-time-budget=5000",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        check=True,
    )
    print(f"Rendered vector PDF: {pdf_path}")

    # Render exact 300 DPI (7200x5400) and 150 DPI (3600x2700) PNGs from the PDF
    subprocess.run(
        ["pdftoppm", "-png", "-r", "300", "-singlefile", str(pdf_path), str(png_300_prefix)],
        check=True,
    )
    subprocess.run(
        ["pdftoppm", "-png", "-r", "150", "-singlefile", str(pdf_path), str(png_150_prefix)],
        check=True,
    )

    png_300 = Path(f"{png_300_prefix}.png")
    png_150 = Path(f"{png_150_prefix}.png")
    print(f"Rendered 300 DPI PNG: {png_300} ({png_300.stat().st_size / 1024:.0f} KB)")
    print(f"Rendered 150 DPI PNG: {png_150} ({png_150.stat().st_size / 1024:.0f} KB)")

    # Verify QR code decodes cleanly on the actual rendered PNG!
    import cv2

    img = cv2.imread(str(png_150))
    if img is None:
        raise RuntimeError(f"Failed to read {png_150}")
    h, w = img.shape[:2]
    print(f"150 DPI PNG dimensions: {w} x {h} px")

    detector = cv2.QRCodeDetector()
    decoded, pts, _ = detector.detectAndDecode(img)
    print(f"QR decoded value: {decoded!r}")
    if decoded != URL_QR:
        raise RuntimeError(f"QR verification FAILED! Expected {URL_QR!r}, got {decoded!r}")
    print("QR VERIFICATION PASSED!")


if __name__ == "__main__":
    main()
