"""Four-Kit Print Calibration Suite generator for GEOMETOR Press.

Produces standardized, vendor-neutral diagnostic PDFs and a strict 3-channel
RGBA PNG (for Prodigi ``ART-FOIL``) to evaluate Track 1 POD platforms and
Track 2 Fine Print Houses empirically across typography, geometric hairlines,
white-on-black contrast, metallic foil bridging, opacity, and registration:

- **Kit 1**: Book Interior Calibration Booklet (6" x 9", 16pp, Archival Cream/White)
- **Kit 2**: Book Cover & Cloth/Foil Calibration Sheet (6" x 9" Wrap + 100% K Foil Mask)
- **Kit 3**: Cards & Black-Stock White/Foil Calibration Kit (Tarot 2.75"x4.75" + A2 5"x7" + Masks)
- **Kit 4**: Poster & Wall-Graphics Calibration Broadside (18" x 24" PDF + Prodigi ART-FOIL PNG)
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import subprocess
import tempfile

from PIL import Image
import weasyprint

DEFAULT_CALIBRATION_DIR = (
    Path(__file__).resolve().parents[3] / "editions" / "calibration"
)

PHI = (1.0 + math.sqrt(5.0)) / 2.0


@dataclass(frozen=True)
class CalibrationStyle:
    """Configurable typography and palette tokens for regenerating calibration kits.

    Allows rapid side-by-side regeneration across competing serif/sans/mono
    typefaces and ink palettes without modifying kit geometry.
    """

    serif_font: str = '"Noto Serif", "Liberation Serif", "DejaVu Serif", serif'
    sans_font: str = '"Fira Sans", "DejaVu Sans", sans-serif'
    mono_font: str = '"Fira Mono", "DejaVu Sans Mono", monospace'
    obsidian_bg: str = "#0e1015"
    cream_bg: str = "#f6f2e9"
    gold_accent: str = "#e8b85a"
    ochre_accent: str = "#b8860b"


DEFAULT_CALIBRATION_STYLE = CalibrationStyle()


def _apply_style(html: str, style: CalibrationStyle | None) -> str:
    """Apply custom ``CalibrationStyle`` font and palette tokens to kit HTML."""
    if style is None or style == DEFAULT_CALIBRATION_STYLE:
        return html
    out = html
    out = out.replace(
        '"Noto Serif", "Liberation Serif", "DejaVu Serif", serif', style.serif_font
    )
    out = out.replace('"Noto Serif", "Liberation Serif", serif', style.serif_font)
    out = out.replace('"Noto Serif", serif', style.serif_font)
    out = out.replace("'Fira Sans',sans-serif", style.sans_font)
    out = out.replace('"Fira Sans", sans-serif', style.sans_font)
    out = out.replace('"Fira Mono", "DejaVu Sans Mono", monospace', style.mono_font)
    out = out.replace("'Fira Mono',monospace", style.mono_font)
    out = out.replace('"Fira Mono", monospace', style.mono_font)
    out = out.replace("#0e1015", style.obsidian_bg)
    out = out.replace("#f6f2e9", style.cream_bg)
    out = out.replace("#e8b85a", style.gold_accent)
    out = out.replace("#b8860b", style.ochre_accent)
    return out


def _vesica_phi_svg(
    *,
    width: str = "100%",
    bg: str | None = None,
    arc_color: str = "#ffffff",
    aux_color: str = "#8a92a4",
    gold_color: str = "#e8b85a",
    point_fill: str = "#ffffff",
    arc_sw: float = 0.75,
    aux_sw: float = 0.45,
    gold_sw: float = 1.6,
    show_arcs: bool = True,
    show_gold: bool = True,
    show_labels: bool = True,
) -> str:
    """Return an exact mathematical Vesica-to-Phi + Golden Pentagram SVG.

    Coordinates are exact in units where the fundamental segment A=(-1, 0),
    B=(+1, 0) has length 2, the Vesica circles have radius 2, the vertical
    bisector passes through (0, ±√3), and the golden section point E lies at
    x = 2*φ - 1 = √5 ≈ 2.23606798 on the extended baseline.
    """
    # Map world [-3.4, 3.4] x [-2.5, 2.5] -> SVG [0, 680] x [0, 500]
    scale = 92.0
    cx, cy = 340.0, 255.0

    def tx(x: float) -> float:
        return cx + x * scale

    def ty(y: float) -> float:
        return cy - y * scale

    r_unit = 2.0 * scale
    sqrt3 = math.sqrt(3.0)
    sqrt5 = math.sqrt(5.0)

    # Golden circle centered at M=(0,0) through top of unit square / bisector
    # Classical Hofstetter / Odom / Euclid II.11 construction points:
    # A=(-1,0), B=(1,0), C=(0, sqrt3), D=(0, -sqrt3)
    # Circle centered at B(1,0) of radius 2 passes through A(-1,0) and (3,0)
    # Golden point G along line AB from Vesica radius:
    # Using midpoint O=(0,0) and point P=(1, 2): |OP| = sqrt(5) -> G=(sqrt5, 0), G'=(-sqrt5, 0)
    # Ratio (A to G) / (A to B) = (1 + sqrt5) / 2 = PHI exactly!
    ax, ay = tx(-1.0), ty(0.0)
    bx, by = tx(1.0), ty(0.0)
    ox, oy = tx(0.0), ty(0.0)
    c1x, c1y = tx(0.0), ty(sqrt3)
    c2x, c2y = tx(0.0), ty(-sqrt3)
    gx, gy = tx(sqrt5), ty(0.0)
    glx, gly = tx(-sqrt5), ty(0.0)
    r_phi = sqrt5 * scale

    # Inscribed regular pentagon vertices on the golden circle (radius = 1.65)
    rp = 1.55 * scale
    pent_pts = []
    for k in range(5):
        ang = math.radians(90.0 + k * 72.0)
        pent_pts.append((cx + rp * math.cos(ang), cy - rp * math.sin(ang)))
    pent_poly = " ".join(f"{x:.2f},{y:.2f}" for x, y in pent_pts)
    star_order = [0, 2, 4, 1, 3, 0]
    star_poly = " ".join(f"{pent_pts[i][0]:.2f},{pent_pts[i][1]:.2f}" for i in star_order)

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 500" width="{width}">'
    ]
    if bg:
        parts.append(f'  <rect x="0" y="0" width="680" height="500" fill="{bg}"/>')

    if show_arcs:
        parts.extend(
            [
                f'  <g fill="none" stroke="{aux_color}" stroke-width="{aux_sw:.2f}">',
                f'    <line x1="24" y1="{oy:.2f}" x2="656" y2="{oy:.2f}" stroke-dasharray="4 3"/>',
                f'    <line x1="{ox:.2f}" y1="24" x2="{ox:.2f}" y2="486" stroke-dasharray="4 3"/>',
                f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r_phi:.2f}" stroke-dasharray="6 4"/>',
                f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{rp:.2f}"/>',
                f'    <polygon points="{pent_poly}"/>',
                "  </g>",
                f'  <g fill="none" stroke="{arc_color}" stroke-width="{arc_sw:.2f}">',
                f'    <circle cx="{ax:.2f}" cy="{ay:.2f}" r="{r_unit:.2f}"/>',
                f'    <circle cx="{bx:.2f}" cy="{by:.2f}" r="{r_unit:.2f}"/>',
                f'    <polygon points="{ax:.2f},{ay:.2f} {bx:.2f},{by:.2f} {c1x:.2f},{c1y:.2f}"/>',
                f'    <polygon points="{ax:.2f},{ay:.2f} {bx:.2f},{by:.2f} {c2x:.2f},{c2y:.2f}"/>',
                "  </g>",
            ]
        )

    if show_gold:
        parts.extend(
            [
                f'  <g fill="none" stroke="{gold_color}" stroke-width="{gold_sw:.2f}" stroke-linecap="round" stroke-linejoin="round">',
                f'    <line x1="{glx:.2f}" y1="{gly:.2f}" x2="{gx:.2f}" y2="{gy:.2f}"/>',
                f'    <polyline points="{star_poly}"/>',
                f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{scale:.2f}"/>',
                "  </g>",
                f'  <g fill="{point_fill}" stroke="{gold_color}" stroke-width="{max(gold_sw * 0.75, 0.7):.2f}">',
            ]
        )
        for px, py in ((ax, ay), (bx, by), (ox, oy), (c1x, c1y), (c2x, c2y), (gx, gy), (glx, gly)):
            parts.append(f'    <circle cx="{px:.2f}" cy="{py:.2f}" r="3.4"/>')
        parts.append("  </g>")

    if show_labels and show_arcs:
        parts.extend(
            [
                f'  <g fill="{arc_color}" font-family="Noto Serif, Liberation Serif, serif" font-size="11" font-style="italic">',
                f'    <text x="{ax - 14:.1f}" y="{ay + 16:.1f}">A</text>',
                f'    <text x="{bx + 8:.1f}" y="{by + 16:.1f}">B</text>',
                f'    <text x="{c1x + 7:.1f}" y="{c1y - 8:.1f}">C</text>',
                f'    <text x="{c2x + 7:.1f}" y="{c2y + 15:.1f}">D</text>',
                f'    <text x="{gx + 8:.1f}" y="{gy - 8:.1f}">φ</text>',
                f'    <text x="{glx - 18:.1f}" y="{gly - 8:.1f}">−φ</text>',
                "  </g>",
            ]
        )

    parts.append("</svg>")
    return "\n".join(parts)


def _stroke_ladder_svg(
    weights_pt: tuple[float, ...],
    *,
    stroke: str = "#000000",
    label_color: str = "#000000",
    bg: str | None = None,
    width_px: int = 440,
    row_h: int = 24,
    show_mm: bool = False,
) -> str:
    """Render a precision line-weight ladder with straight lines and circular arcs."""
    total_h = len(weights_pt) * row_h + 18
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width_px} {total_h}" width="100%">'
    ]
    if bg:
        parts.append(f'  <rect x="0" y="0" width="{width_px}" height="{total_h}" fill="{bg}"/>')

    for idx, pt in enumerate(weights_pt):
        y = 14 + idx * row_h
        mm = pt * 0.352778
        lbl = f"{pt:.2f} pt ({mm:.2f} mm)" if show_mm else f"{pt:.2f} pt"
        parts.append(
            f'  <text x="6" y="{y + 3}" fill="{label_color}" '
            f'font-family="Fira Mono, DejaVu Sans Mono, monospace" font-size="8.5">{lbl}</text>'
        )
        x0 = 118 if show_mm else 68
        x1 = width_px - 96
        parts.append(
            f'  <line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" '
            f'stroke="{stroke}" stroke-width="{pt:.2f}pt" stroke-linecap="butt"/>'
        )
        # Diagonal + small compass arc on right end of each row
        parts.append(
            f'  <line x1="{x1 + 12}" y1="{y + 7}" x2="{x1 + 36}" y2="{y - 7}" '
            f'stroke="{stroke}" stroke-width="{pt:.2f}pt"/>'
        )
        parts.append(
            f'  <path d="M {x1 + 48} {y + 6} A 14 14 0 0 1 {x1 + 78} {y + 6}" '
            f'fill="none" stroke="{stroke}" stroke-width="{pt:.2f}pt"/>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def _gap_ladder_svg(
    gaps_pt: tuple[float, ...],
    *,
    bar_color: str = "#000000",
    label_color: str = "#000000",
    bg: str | None = None,
    width_px: int = 440,
    row_h: int = 24,
) -> str:
    """Render parallel twin bars separated by calibrated gaps to expose foil bridging."""
    total_h = len(gaps_pt) * row_h + 18
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width_px} {total_h}" width="100%">'
    ]
    if bg:
        parts.append(f'  <rect x="0" y="0" width="{width_px}" height="{total_h}" fill="{bg}"/>')

    bar_thick = 3.0
    for idx, gap_pt in enumerate(gaps_pt):
        y = 14 + idx * row_h
        mm = gap_pt * 0.352778
        gap_px = gap_pt * (96.0 / 72.0)
        lbl = f"gap {gap_pt:.2f} pt ({mm:.2f} mm)"
        parts.append(
            f'  <text x="6" y="{y + 3}" fill="{label_color}" '
            f'font-family="Fira Mono, DejaVu Sans Mono, monospace" font-size="8">{lbl}</text>'
        )
        x0 = 136
        x1 = width_px - 12
        y_top = y - (gap_px / 2.0) - bar_thick
        y_bot = y + (gap_px / 2.0)
        parts.append(
            f'  <rect x="{x0}" y="{y_top:.2f}" width="{x1 - x0}" height="{bar_thick:.2f}" fill="{bar_color}"/>'
        )
        parts.append(
            f'  <rect x="{x0}" y="{y_bot:.2f}" width="{x1 - x0}" height="{bar_thick:.2f}" fill="{bar_color}"/>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def _reg_crosshair_svg(color: str = "#ffffff", size: int = 22) -> str:
    """Render a ±0.5mm duplex registration target."""
    c = size / 2.0
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
        f'<circle cx="{c}" cy="{c}" r="{c - 3}" fill="none" stroke="{color}" stroke-width="0.6"/>'
        f'<line x1="0" y1="{c}" x2="{size}" y2="{c}" stroke="{color}" stroke-width="0.6"/>'
        f'<line x1="{c}" y1="0" x2="{c}" y2="{size}" stroke="{color}" stroke-width="0.6"/>'
        f"</svg>"
    )


def _render_html_to_pdf(
    html: str,
    output_path: Path,
    style: CalibrationStyle | None = None,
) -> Path:
    """Compile HTML + CSS Paged Media to PDF via WeasyPrint."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    weasyprint.HTML(string=_apply_style(html, style)).write_pdf(output_path)
    return output_path


# =============================================================================
# KIT 1 — BOOK INTERIOR CALIBRATION BOOKLET (6" x 9", 16pp, Archival Cream/White)
# =============================================================================


def build_kit1_book_interior_pdf(
    output_path: Path | None = None,
    *,
    style: CalibrationStyle | None = None,
) -> Path:
    """Generate Kit 1: 16-page 6in x 9in archival cream/white book interior calibration booklet."""
    out = output_path or (DEFAULT_CALIBRATION_DIR / "kit1_book_interior_6x9.pdf")

    weights = (0.15, 0.25, 0.35, 0.50, 0.60, 0.75, 1.00, 1.25, 1.50)
    ladder_svg = _stroke_ladder_svg(weights, stroke="#111111", label_color="#222222", show_mm=True)

    # Four preset geometric constructions for visual weight selection
    preset_svgs = []
    for label, arc_w, gold_w in (
        ("Preset A — Ultra-Fine (0.25pt / 0.90pt)", 0.25, 0.90),
        ("Preset B — Classic Press (0.40pt / 1.15pt)", 0.40, 1.15),
        ("Preset C — Scholarly Trade (0.60pt / 1.40pt)", 0.60, 1.40),
        ("Preset D — Bold Monograph (0.85pt / 1.80pt)", 0.85, 1.80),
    ):
        svg = _vesica_phi_svg(
            arc_color="#181818",
            aux_color="#777777",
            gold_color="#b8860b",
            point_fill="#ffffff",
            arc_sw=arc_w,
            aux_sw=max(arc_w * 0.65, 0.2),
            gold_sw=gold_w,
            show_labels=True,
        )
        preset_svgs.append(f'<div class="preset-box"><div class="preset-cap">{label}</div>{svg}</div>')

    # Typography ladder HTML
    typo_rows = []
    for sz in (6.0, 7.0, 8.0, 9.0, 9.5, 10.0, 10.5, 11.0, 12.0):
        typo_rows.append(
            f"""<div class="typo-row" style="font-size:{sz}pt; line-height:1.35;">
            <span class="mono-tag">{sz:4.1f}pt</span>
            <span>Euclid I.1 · <em>Ἐπὶ τῆς δοθείσης εὐθείας</em> · <strong>Grundlagen</strong> · φ = (1 + √5)/2 · a² + b² = c²</span>
            </div>"""
        )

    # Mineral pigment tint ramps
    series_colors = [
        ("Neutral Black", "#111111"),
        ("I. Fontes Geometrici (Ochre)", "#b8860b"),
        ("II. Bibliotheca Noetica (Venetian Red)", "#8b3a3a"),
        ("III. Synthesis & Constructio (Prussian Blue)", "#2b5b84"),
        ("IV. Morphogenesis & Natura (Viridian)", "#2e6f40"),
        ("V. Instrumenta & Machina (Spectral Violet)", "#5a4fcf"),
    ]
    tint_blocks = []
    for name, hx in series_colors:
        swatches = "".join(
            f'<div class="tint-cell" style="background:{hx}; opacity:{pct/100:.2f};"><span>{pct}%</span></div>'
            for pct in (15, 30, 50, 75, 100)
        )
        tint_blocks.append(
            f'<div class="tint-row"><div class="tint-lbl">{name} <code>{hx}</code></div>'
            f'<div class="tint-strip">{swatches}</div></div>'
        )

    nocturnal_stress_svg = _vesica_phi_svg(
        bg="#111216",
        arc_color="#f5f3ee",
        aux_color="#6f7787",
        gold_color="#e8b85a",
        point_fill="#111216",
        arc_sw=0.65,
        aux_sw=0.45,
        gold_sw=1.5,
    )
    nocturnal_ladder = _stroke_ladder_svg(
        (0.35, 0.50, 0.60, 0.75, 1.00, 1.25),
        stroke="#ffffff",
        label_color="#e8b85a",
        bg="#111216",
        show_mm=True,
    )

    css = """
    @page {
      size: 6in 9in;
      margin: 0.72in 0.62in 0.75in 0.78in;
      @top-center {
        content: "GEOMETOR PRESS · KIT 1 BOOK INTERIOR CALIBRATION (6×9)";
        font-family: "Fira Mono", "DejaVu Sans Mono", monospace;
        font-size: 6.5pt;
        letter-spacing: 0.08em;
        color: #666;
      }
      @bottom-center {
        content: counter(page) " / 16";
        font-family: "Fira Mono", "DejaVu Sans Mono", monospace;
        font-size: 7.5pt;
        color: #444;
      }
    }
    @page :left {
      margin: 0.72in 0.78in 0.75in 0.62in;
    }
    @page :first {
      @top-center { content: none; }
      @bottom-center { content: none; }
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Noto Serif", "Liberation Serif", "DejaVu Serif", serif;
      color: #161513;
      font-size: 9.5pt;
      line-height: 1.42;
    }
    .page-break { break-after: page; }
    h1 { font-size: 18pt; margin: 0 0 6pt 0; letter-spacing: 0.03em; }
    h2 { font-size: 12pt; margin: 0 0 8pt 0; border-bottom: 0.6pt solid #b8860b; padding-bottom: 3pt; }
    h3 { font-size: 9.5pt; margin: 8pt 0 4pt 0; color: #555; text-transform: uppercase; letter-spacing: 0.07em; }
    .kicker { font-family: "Fira Mono", monospace; font-size: 7pt; text-transform: uppercase; letter-spacing: 0.12em; color: #b8860b; margin-bottom: 4pt; }
    .mono-tag { font-family: "Fira Mono", monospace; font-size: 7pt; color: #7a6a52; display: inline-block; width: 34pt; }
    .typo-row { border-bottom: 0.35pt solid #e5dfd3; padding: 3pt 0; }
    .meta-grid { width: 100%; border-collapse: collapse; margin-top: 10pt; font-size: 8.5pt; }
    .meta-grid td, .meta-grid th { border: 0.5pt solid #888; padding: 5pt 6pt; text-align: left; }
    .meta-grid th { background: #f4f1ea; width: 32%; font-family: "Fira Sans", sans-serif; font-size: 7.5pt; text-transform: uppercase; }
    .rail-spread { display: flex; gap: 12pt; }
    .rail-body { flex: 1; }
    .rail-margin { width: 1.15in; border-left: 0.5pt solid #d8cfc0; padding-left: 8pt; font-size: 7.5pt; line-height: 1.32; color: #4a4339; }
    .locus { font-family: "Fira Mono", monospace; font-size: 6.8pt; color: #8b3a3a; font-weight: 700; display: block; margin-bottom: 2pt; }
    .just { font-family: "Fira Mono", monospace; font-size: 6.8pt; color: #2b5b84; display: block; margin: 6pt 0 2pt 0; }
    .preset-grid { display: flex; flex-wrap: wrap; gap: 8pt; }
    .preset-box { width: 48%; border: 0.4pt solid #d5cfc4; padding: 4pt; }
    .preset-cap { font-family: "Fira Mono", monospace; font-size: 6.5pt; color: #333; margin-bottom: 2pt; }
    .tint-row { margin-bottom: 8pt; }
    .tint-lbl { font-size: 8pt; margin-bottom: 2pt; }
    .tint-strip { display: flex; height: 22pt; border: 0.4pt solid #aaa; }
    .tint-cell { flex: 1; display: flex; align-items: center; justify-content: center; font-family: "Fira Mono", monospace; font-size: 6.5pt; color: #fff; text-shadow: 0 0 2pt #000; }
    .opacity-slab { background: #000000; color: #ffffff; height: 3.4in; padding: 14pt; display: flex; flex-direction: column; justify-content: space-between; }
    .gutter-bars { margin-top: 16pt; }
    .gbar { height: 14pt; background: #222; color: #fff; font-family: "Fira Mono", monospace; font-size: 7pt; padding: 2pt 6pt; margin-bottom: 10pt; }
    .dark-panel { background: #111216; color: #f4f1ea; padding: 12pt; border: 1pt solid #b8860b; }
    .rubric-table { width: 100%; border-collapse: collapse; font-size: 8pt; margin-top: 8pt; }
    .rubric-table th, .rubric-table td { border: 0.5pt solid #666; padding: 5pt; }
    .rubric-table th { background: #f2eee6; text-align: left; }
    .bilingual { width: 100%; border-collapse: collapse; font-size: 8.5pt; margin-top: 6pt; }
    .bilingual td { width: 50%; vertical-align: top; padding: 4pt 6pt; border: 0.35pt solid #ddd5c7; }
    """

    html = f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><style>{css}</style></head>
<body>

<!-- PAGE 1: COVER / COLOPHON -->
<div class="page-break">
  <div class="kicker">GEOMETOR Press · Print Shop Calibration Suite</div>
  <h1>Kit 1: Book Interior Calibration</h1>
  <p>Standardized 16-page <strong>6.0&Prime; &times; 9.0&Prime;</strong> archival cream/white book interior benchmark. Designed to expose press differences in multilingual serif typography, mathematical notation, right-margin rail trim safety, fine compass-and-straightedge vector hairlines, mineral pigment tints, paper opacity/show-through, and gutter lay-flat ergonomics.</p>
  <div style="margin: 10pt 0;">
    {_vesica_phi_svg(arc_color="#181818", aux_color="#777777", gold_color="#b8860b", point_fill="#ffffff", arc_sw=0.6, aux_sw=0.35, gold_sw=1.35)}
  </div>
  <table class="meta-grid">
    <tr><th>Print Vendor / Platform</th><td></td></tr>
    <tr><th>Press &amp; Paper Stock</th><td></td></tr>
    <tr><th>Binding &amp; Date</th><td></td></tr>
    <tr><th>Unit Cost &amp; Lead Time</th><td></td></tr>
  </table>
</div>

<!-- PAGE 2: MULTILINGUAL TYPOGRAPHY LADDER -->
<div class="page-break">
  <div class="kicker">Page 2 · Typography &amp; Diacritic Resolution</div>
  <h2>Multilingual Serif &amp; Math Weight Ladder (6pt – 12pt)</h2>
  <p style="font-size:8pt; color:#555;">Inspect hairline serifs, Greek breathing marks/accents, italics, bold contrast, and superscript/radical crispness under natural reading light.</p>
  {"".join(typo_rows)}
  <h3>Small Caps &amp; Tracking Benchmark</h3>
  <p style="font-variant: small-caps; letter-spacing: 0.08em; font-size: 9.5pt;">De Divina Proportione · Underweysung der Messung · Grundlagen der Geometrie · Geometria del Compasso</p>
  <p style="font-family:'Fira Sans',sans-serif; font-size:8.5pt; color:#333;">Sans-serif caption clarity (8.5pt): Fig. I.47 — Square on the hypotenuse equal to squares on the containing sides.</p>
</div>

<!-- PAGE 3: RIGHT MARGIN RAIL SIMULATION -->
<div class="page-break">
  <div class="kicker">Page 3 · Right-Margin Rail &amp; Trim Safety</div>
  <h2>GEOMETOR Right-Margin Rail Simulation</h2>
  <div class="rail-spread">
    <div class="rail-body">
      <p><strong>PROPOSITION I.1.</strong> On a given finite straight line to construct an equilateral triangle.</p>
      <p>Let <em>AB</em> be the given finite straight line. Thus it is required to construct an equilateral triangle on the straight line <em>AB</em>. With centre <em>A</em> and distance <em>AB</em> let the circle <em>BCD</em> be described; again, with centre <em>B</em> and distance <em>BA</em> let the circle <em>ACE</em> be described; and from the point <em>C</em>, in which the circles cut one another, to the points <em>A</em>, <em>B</em> let the straight lines <em>CA</em>, <em>CB</em> be joined.</p>
      <p>Now, since the point <em>A</em> is the centre of the circle <em>CDB</em>, <em>AC</em> is equal to <em>AB</em>. Again, since the point <em>B</em> is the centre of the circle <em>CAE</em>, <em>BC</em> is equal to <em>BA</em>. But <em>CA</em> was also proved equal to <em>AB</em>; therefore each of the straight lines <em>CA</em>, <em>CB</em> is equal to <em>AB</em>. And things which are equal to the same thing are also equal to one another; therefore <em>CA</em> is also equal to <em>CB</em>.</p>
      <p>Therefore the three straight lines <em>CA</em>, <em>AB</em>, <em>BC</em> are equal to one another. Therefore the triangle <em>ABC</em> is equilateral; and it has been constructed on the given finite straight line <em>AB</em>. <em>(Being) what it was required to do.</em></p>
    </div>
    <div class="rail-margin">
      <span class="locus">HEIBERG I.10</span>
      <span class="locus">STEPHANUS 509e–510a</span>
      <span class="just">[Post. 3]</span>
      <em>Describe a circle with any centre and distance.</em>
      <span class="just">[Post. 1]</span>
      <em>Draw a straight line from any point to any point.</em>
      <span class="just">[Def. 15]</span>
      <em>Radii of the same circle are equal.</em>
      <span class="just">[C. N. 1]</span>
      <em>Transitivity of equality.</em>
    </div>
  </div>
</div>

<!-- PAGE 4: VECTOR LINE-WEIGHT LADDER -->
<div class="page-break">
  <div class="kicker">Page 4 · Positive Vector Hairline Resolution</div>
  <h2>Geometric Stroke Ladder (0.15pt – 1.50pt)</h2>
  <p style="font-size:8pt; color:#555;">Check for broken hairlines at 0.15–0.25pt, jagged diagonal stair-stepping, and arc smoothness.</p>
  {ladder_svg}
  <h3>Dashed &amp; Dotted Construction Arcs</h3>
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 120" width="100%">
    <line x1="10" y1="22" x2="430" y2="22" stroke="#111" stroke-width="0.35pt" stroke-dasharray="3 2"/>
    <line x1="10" y1="44" x2="430" y2="44" stroke="#111" stroke-width="0.50pt" stroke-dasharray="4 3"/>
    <line x1="10" y1="66" x2="430" y2="66" stroke="#111" stroke-width="0.75pt" stroke-dasharray="1.5 2"/>
    <path d="M 30 112 A 190 190 0 0 1 410 112" fill="none" stroke="#111" stroke-width="0.50pt" stroke-dasharray="4 3"/>
    <path d="M 60 112 A 160 160 0 0 1 380 112" fill="none" stroke="#b8860b" stroke-width="0.75pt"/>
  </svg>
</div>

<!-- PAGE 5: 4-PRESET CONSTRUCTION WEIGHT SHOWDOWN -->
<div class="page-break">
  <div class="kicker">Page 5 · Construction Line-Weight Preference</div>
  <h2>Vesica-to-φ Weight Comparison (Select House Standard)</h2>
  <div class="preset-grid">
    {"".join(preset_svgs)}
  </div>
</div>

<!-- PAGE 6: 5-SERIES MINERAL PIGMENT TINT RAMPS -->
<div class="page-break">
  <div class="kicker">Page 6 · Color Fidelity &amp; Halftone Smoothness</div>
  <h2>Five Mineral Spine Pigments &amp; Grayscale Tints</h2>
  <p style="font-size:8pt; color:#555;">Evaluate neutrality of grays (no green/magenta drift) and smooth tint steps without coarse dithering.</p>
  {"".join(tint_blocks)}
</div>

<!-- PAGE 7: BILINGUAL FACING TEXT & PROOF SAMPLE -->
<div class="page-break">
  <div class="kicker">Page 7 · Bilingual Critical Edition Sample</div>
  <h2>Parallel Latin / English &amp; Italian / English</h2>
  <table class="bilingual">
    <tr>
      <td><strong>Giovanni Ceva (Milan, 1678)</strong><br/><em>De Lineis Rectis Se Invicem Secantibus Statica Constructio.</em> Prop. I: Si a verticibus trianguli per punctum quoddam ducantur rectae ad opposita latera, rectangula segmentorum alternorum aequalia sunt.</td>
      <td><strong>English Translation (GEOMETOR)</strong><br/><em>On Straight Lines Mutually Intersecting.</em> Prop. I: If from the vertices of a triangle straight lines are drawn through a given point to the opposite sides, the products of the alternate segments are equal.</td>
    </tr>
    <tr>
      <td><strong>Lorenzo Mascheroni (Pavia, 1797)</strong><br/><em>La Geometria del Compasso.</em> Libro I, §1: Trovare col solo compasso il punto di mezzo di un arco circolare dato.</td>
      <td><strong>English Translation (GEOMETOR)</strong><br/><em>The Geometry of the Compass.</em> Book I, §1: To find with the compass alone the midpoint of a given circular arc.</td>
    </tr>
  </table>
  <p style="font-size:7.5pt; color:#555; margin-top:10pt;"><sup>1</sup> Footnote size check (7.5pt): Verify crispness of critical apparatus citations, folio numbers (fol. 0062r), and cross-references to Euclid VI.2.</p>
</div>

<!-- PAGE 8: OPACITY & SHOW-THROUGH STRESS TEST (FRONT) -->
<div class="page-break">
  <div class="kicker">Page 8 · Paper Opacity &amp; Ink Saturation Stress</div>
  <h2>Solid Black Backing Slab (Inspect Page 7 &amp; Page 9)</h2>
  <div class="opacity-slab">
    <div style="font-family:'Fira Mono',monospace; font-size:9pt; color:#e8b85a;">SOLID 100% BLACK SHOW-THROUGH SLAB</div>
    <div style="font-size:10pt;">Turn to Page 7 (previous) and Page 9 (reverse of this leaf) under bright desk light. Grade paper opacity, show-through, and sheet waviness/cockling.</div>
    <div style="font-family:'Fira Mono',monospace; font-size:7.5pt;">Target: minimal ghosting on 100–150gsm archival stock.</div>
  </div>
  <p style="font-size:8.5pt; margin-top:12pt;">Lower half intentionally clean cream/white to contrast directly beside the saturated upper block.</p>
</div>

<!-- PAGE 9: OPACITY & SHOW-THROUGH CHECK (BACK OF PAGE 8) -->
<div class="page-break">
  <div class="kicker">Page 9 · Reverse of Solid Black Slab (Show-Through Check)</div>
  <h2>Show-Through Inspection Field</h2>
  <p>This upper region sits <strong>directly behind the solid black slab on Page 8</strong>. Read the 9.5pt serif prose below under normal reading illumination and note whether the dark block bleeds through or distracts the eye.</p>
  <p>In exact constructive geometry, every point emerges as an intersection of lines and circles rooted in two initial points in an empty field. No floating-point approximation ever enters the proof chain; each length resides in a tower of quadratic radical extensions over the rationals.</p>
  <p style="border:0.5pt dashed #bbb; padding:18pt; text-align:center; color:#888; font-size:8pt; margin-top:14pt;">[ Blank Paper Field Directly Backing Page 8 Solid Black Block — Inspect for Ghosting ]</p>
</div>

<!-- PAGE 10: GUTTER & LAY-FLAT ALIGNMENT (VERSO) -->
<div class="page-break">
  <div class="kicker">Page 10 · Spine Gutter &amp; Binding Swallow (Verso)</div>
  <h2>Inner-Margin &amp; Lay-Flat Test (Left Page)</h2>
  <p style="font-size:8.5pt;">Open the book flat on a table without forcing the spine. Check whether these alignment bars visually meet Page 11 cleanly across the center gutter.</p>
  <div class="gutter-bars" style="text-align:right;">
    <div class="gbar">← 1.00&Prime; — 0.75&Prime; — 0.50&Prime; — 0.25&Prime; — SPINE GUTTER →</div>
    <div class="gbar" style="background:#b8860b;">ALIGNMENT BAR B — CHECK VERTICAL SHIFT ACROSS SPREAD →</div>
    <div class="gbar" style="background:#2b5b84;">ALIGNMENT BAR C — CHECK GLUED TIGHT-JOINT VS SMYTH SEWN →</div>
  </div>
</div>

<!-- PAGE 11: GUTTER & LAY-FLAT ALIGNMENT (RECTO) -->
<div class="page-break">
  <div class="kicker">Page 11 · Spine Gutter &amp; Binding Swallow (Recto)</div>
  <h2>Inner-Margin &amp; Lay-Flat Test (Right Page)</h2>
  <p style="font-size:8.5pt;">Measure how much inner text disappears into the binding curve on glued POD vs. 180&deg; Smyth-sewn signatures.</p>
  <div class="gutter-bars">
    <div class="gbar">← SPINE GUTTER — 0.25&Prime; — 0.50&Prime; — 0.75&Prime; — 1.00&Prime; →</div>
    <div class="gbar" style="background:#b8860b;">← ALIGNMENT BAR B — CHECK VERTICAL SHIFT ACROSS SPREAD</div>
    <div class="gbar" style="background:#2b5b84;">← ALIGNMENT BAR C — CHECK GLUED TIGHT-JOINT VS SMYTH SEWN</div>
  </div>
</div>

<!-- PAGE 12: INVERTED PLATE / NOCTURNAL DIAGNOSTIC -->
<div class="page-break">
  <div class="kicker">Page 12 · Optional Inverted Archival Plate Diagnostic</div>
  <h2>Dark-Ground Plate Test on Book Stock</h2>
  <div class="dark-panel">
    <div style="font-family:'Fira Mono',monospace; font-size:7pt; color:#e8b85a; margin-bottom:6pt;">OBSIDIAN PANEL (#111216) · CHECK BANDING, SCUFFING &amp; WHITE REVERSE LINES</div>
    {nocturnal_stress_svg}
  </div>
</div>

<!-- PAGE 13: REVERSE HAIRLINE DIAGNOSTIC ON BOOK STOCK -->
<div class="page-break">
  <div class="kicker">Page 13 · Reverse Hairline Floor on Book Paper</div>
  <h2>White-on-Obsidian Line Floor (0.35pt – 1.25pt)</h2>
  <div class="dark-panel">
    {nocturnal_ladder}
    <p style="font-size:8pt; color:#f4f1ea; margin-top:10pt;">Reverse 8pt serif text check: <em>De Divina Proportione</em> — inspect whether ink spread fills small counters or blurs white hairlines below 0.60pt.</p>
  </div>
</div>

<!-- PAGE 14: FORMULA & TABLE STRESS TEST -->
<div class="page-break">
  <div class="kicker">Page 14 · Symbolic Formulas &amp; Hairline Table Rules</div>
  <h2>Exact Radical Towers &amp; Fine Tabular Rules</h2>
  <p>Gaussian heptadecagon radical tower: cos(2&pi;/17) = (&minus;1 + &radic;17 + &radic;(34 &minus; 2&radic;17) + 2&radic;(17 + 3&radic;17 &minus; &radic;(34 &minus; 2&radic;17) &minus; 2&radic;(34 + 2&radic;17))) / 16.</p>
  <table class="rubric-table">
    <thead><tr><th>Solid</th><th>V</th><th>E</th><th>F</th><th>Dihedral / Ratio</th></tr></thead>
    <tbody>
      <tr><td>Tetrahedron</td><td>4</td><td>6</td><td>4</td><td>arccos(1/3)</td></tr>
      <tr><td>Octahedron</td><td>6</td><td>12</td><td>8</td><td>arccos(&minus;1/3)</td></tr>
      <tr><td>Icosahedron</td><td>12</td><td>30</td><td>20</td><td>Edge / Circumradius = &radic;(10 &minus; 2&radic;5) / 2</td></tr>
      <tr><td>Dodecahedron</td><td>20</td><td>30</td><td>12</td><td>Inradius / Edge = &phi;² / (2&radic;(3 &minus; &phi;))</td></tr>
    </tbody>
  </table>
</div>

<!-- PAGE 15: NOTES & PRESS OBSERVATIONS -->
<div class="page-break">
  <div class="kicker">Page 15 · Press Check Notes</div>
  <h2>Bench Notes &amp; Loupe Inspection</h2>
  <p style="font-size:8.5pt; color:#555;">Record 8&times; loupe observations on ink registration, edge trim cleanliness, paper grain direction (bend test parallel to spine), and cover hinge behavior.</p>
  <div style="border:0.5pt solid #bbb; height:5.4in; margin-top:10pt; background:repeating-linear-gradient(to bottom, transparent, transparent 21.5pt, #e5e0d6 22pt);"></div>
</div>

<!-- PAGE 16: FINAL GRADING SCORECARD -->
<div>
  <div class="kicker">Page 16 · GEOMETOR Press Vendor Grading Card</div>
  <h2>Print Shop Evaluation Rubric (1 – 5 Scale)</h2>
  <table class="rubric-table">
    <thead><tr><th>Criterion</th><th>Target Standard</th><th>Score (1–5)</th></tr></thead>
    <tbody>
      <tr><td><strong>Serif &amp; Greek Crispness</strong></td><td>Clean diacritics &amp; hairlines down to 7.5pt</td><td></td></tr>
      <tr><td><strong>Geometric Hairlines</strong></td><td>Unbroken 0.25–0.40pt arcs, smooth curves</td><td></td></tr>
      <tr><td><strong>Mineral Color &amp; Gray Neutrality</strong></td><td>Zero cast on grays; clean ochre/red/blue tints</td><td></td></tr>
      <tr><td><strong>Paper Opacity &amp; Feel</strong></td><td>Minimal show-through on Page 9; warm tooth</td><td></td></tr>
      <tr><td><strong>Gutter &amp; Lay-Flat Binding</strong></td><td>Clean spread alignment; opens flat effortlessly</td><td></td></tr>
      <tr><td><strong>Cover &amp; Trim Accuracy</strong></td><td>Square trim, centered spine, clean hinges</td><td></td></tr>
      <tr><td><strong>OVERALL VERDICT</strong></td><td>PASS / CONDITIONAL / REJECT</td><td></td></tr>
    </tbody>
  </table>
</div>

</body>
</html>
"""
    return _render_html_to_pdf(html, out, style=style)


# =============================================================================
# KIT 2 — BOOK COVER & CLOTH/FOIL CALIBRATION SHEET (6"x9" WRAP + FOIL MASK)
# =============================================================================


def build_kit2_book_cover_pdfs(
    output_dir: Path | None = None,
    spine_width_in: float = 0.75,
    *,
    style: CalibrationStyle | None = None,
) -> tuple[Path, Path]:
    """Generate Kit 2: Full-bleed obsidian wrap cover PDF + separate 100% K Foil Mask PDF."""
    out_dir = output_dir or DEFAULT_CALIBRATION_DIR
    wrap_pdf = out_dir / "kit2_book_cover_6x9.pdf"
    mask_pdf = out_dir / "kit2_book_cover_foil_mask.pdf"

    bleed = 0.125
    trim_w, trim_h = 6.0, 9.0
    total_w = trim_w * 2 + spine_width_in + bleed * 2
    total_h = trim_h + bleed * 2

    foil_weights = (0.25, 0.35, 0.50, 0.60, 0.75, 1.00, 1.25, 1.50, 2.00)
    foil_gaps = (0.30, 0.50, 0.75, 1.00, 1.50, 2.00)

    def _build_wrap(is_mask: bool) -> str:
        bg_main = "#ffffff" if is_mask else "#0e1015"
        fg = "#000000" if is_mask else "#e8b85a"
        fg_sec = "#000000" if is_mask else "#f3efe6"
        panel_bg = "#ffffff" if is_mask else "#14171f"
        border_col = "#000000" if is_mask else "#e8b85a"
        spine_bg = "#ffffff" if is_mask else "#1a1610"

        emblem_svg = _vesica_phi_svg(
            arc_color=fg,
            aux_color=fg if is_mask else "#8e7340",
            gold_color=fg,
            point_fill="#ffffff" if is_mask else "#0e1015",
            arc_sw=0.85,
            aux_sw=0.55 if is_mask else 0.45,
            gold_sw=1.7,
            show_labels=False,
        )
        stroke_svg = _stroke_ladder_svg(
            foil_weights, stroke=fg, label_color=fg, width_px=400, row_h=20, show_mm=True
        )
        gap_svg = _gap_ladder_svg(
            foil_gaps, bar_color=fg, label_color=fg, width_px=400, row_h=20
        )

        tac_html = ""
        if not is_mask:
            tac_html = """
            <div class="subhead">Obsidian Rich-Black Swatches (CMYK / Digital Compare)</div>
            <div class="swatch-row">
              <div class="swatch" style="background:#000000;"><span>PURE #000000<br/>K100 / Max Dmax</span></div>
              <div class="swatch" style="background:#0e1015;"><span>OBSIDIAN #0E1015<br/>Cool Nocturnal</span></div>
              <div class="swatch" style="background:#161412;"><span>CHARCOAL #161412<br/>Warm Ink Black</span></div>
            </div>
            """
        else:
            tac_html = """
            <div class="subhead">FOIL TYPOGRAPHY LEGIBILITY LADDER (100% K MASK)</div>
            <div style="margin:6pt 0 10pt 0; line-height:1.45;">
              <div style="font-size:6pt;">6pt Serif — GEOMETOR PRESS · DE DIVINA PROPORTIONE</div>
              <div style="font-size:8pt;">8pt Serif — GEOMETOR PRESS · DE DIVINA PROPORTIONE</div>
              <div style="font-size:10pt; letter-spacing:0.06em;">10pt Tracked — GEOMETOR PRESS</div>
              <div style="font-size:14pt; font-weight:700; letter-spacing:0.1em;">14pt DISPLAY — GEOMETOR PRESS</div>
            </div>
            """

        mode_label = (
            "100% SOLID-K VECTOR FOIL MASK (NO GRADIENTS · BOOKVAULT / SCODIX / BRASS DIE)"
            if is_mask
            else "COMPOSITE COVER PREVIEW (OBSIDIAN BOARD + GOLD FOIL VISUAL)"
        )

        return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><style>
  @page {{ size: {total_w:.3f}in {total_h:.3f}in; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 0; background: {bg_main}; color: {fg_sec}; font-family: "Noto Serif", "Liberation Serif", serif; }}
  .sheet {{ width: {total_w:.3f}in; height: {total_h:.3f}in; display: flex; padding: {bleed:.3f}in; }}
  .back, .front {{ width: {trim_w:.3f}in; height: {trim_h:.3f}in; padding: 0.45in; display: flex; flex-direction: column; justify-content: space-between; position: relative; }}
  .spine {{ width: {spine_width_in:.3f}in; height: {trim_h:.3f}in; background: {spine_bg}; border-left: 0.5pt dashed {border_col}; border-right: 0.5pt dashed {border_col}; display: flex; flex-direction: column; align-items: center; justify-content: space-between; padding: 0.45in 0; overflow: hidden; }}
  .spine-title-wrap {{ flex: 1; display: flex; align-items: center; justify-content: center; width: 100%; }}
  .spine-title {{ transform: rotate(90deg); white-space: nowrap; font-size: 9.5pt; letter-spacing: 0.16em; text-transform: uppercase; color: {fg}; font-weight: 700; }}
  .drift-ruler {{ width: 100%; border-top: 0.6pt solid {fg}; border-bottom: 0.6pt solid {fg}; font-family: "Fira Mono", monospace; font-size: 5.5pt; text-align: center; color: {fg}; padding: 2pt 0; }}
  .frame {{ border: 1.2pt solid {border_col}; padding: 0.32in; height: 100%; display: flex; flex-direction: column; justify-content: space-between; background: {panel_bg}; }}
  .kicker {{ font-family: "Fira Mono", monospace; font-size: 6.8pt; letter-spacing: 0.12em; text-transform: uppercase; color: {fg}; text-align: center; }}
  .title {{ font-size: 22pt; letter-spacing: 0.12em; text-transform: uppercase; text-align: center; color: {fg}; margin: 8pt 0 4pt 0; }}
  .subtitle {{ font-size: 9pt; text-align: center; color: {fg_sec}; font-style: italic; margin: 0; }}
  .subhead {{ font-family: "Fira Mono", monospace; font-size: 7pt; text-transform: uppercase; letter-spacing: 0.08em; color: {fg}; border-bottom: 0.5pt solid {fg}; padding-bottom: 2pt; margin: 6pt 0 4pt 0; }}
  .swatch-row {{ display: flex; gap: 6pt; height: 46pt; margin-bottom: 8pt; }}
  .swatch {{ flex: 1; border: 0.6pt solid #e8b85a; display: flex; align-items: center; justify-content: center; text-align: center; font-family: "Fira Mono", monospace; font-size: 6pt; color: #f3efe6; }}
</style></head>
<body>
  <div class="sheet">
    <!-- BACK COVER: DIAGNOSTIC FOIL & TAC CALIBRATION -->
    <div class="back">
      <div>
        <div class="kicker" style="text-align:left;">GEOMETOR Press · Kit 2 Cover &amp; Foil Calibration</div>
        <div style="font-family:'Fira Mono',monospace; font-size:6pt; color:{fg}; margin:2pt 0 6pt 0;">{mode_label}</div>
        {tac_html}
        <div class="subhead">Foil Vector Stroke Ladder (0.25pt – 2.00pt)</div>
        {stroke_svg}
        <div class="subhead">Foil Gap-Bridging Ladder (0.30pt – 2.00pt)</div>
        {gap_svg}
      </div>
      <div style="font-family:'Fira Mono',monospace; font-size:6.2pt; color:{fg}; display:flex; justify-content:space-between; border-top:0.5pt solid {fg}; padding-top:4pt;">
        <span>TRIM: 6.00&Prime;&times;9.00&Prime; · SPINE: {spine_width_in:.2f}&Prime;</span>
        <span>BLEED: 0.125&Prime; ALL SIDES</span>
      </div>
    </div>

    <!-- SPINE: CENTERING & HINGE-DRIFT GAUGE -->
    <div class="spine">
      <div class="drift-ruler">&plusmn;2mm | 0 | &plusmn;2mm</div>
      <div class="spine-title-wrap"><div class="spine-title">GEOMETOR PRESS &middot; CALIBRATION II</div></div>
      <div class="drift-ruler">VESICA &rarr; &phi;</div>
    </div>

    <!-- FRONT COVER: NOCTURNAL FOIL BENCHMARK -->
    <div class="front">
      <div class="frame">
        <div>
          <div class="kicker">Fontes Geometrici &middot; Calibration Edition</div>
          <div class="title">GEOMETOR</div>
          <p class="subtitle">Book Cover, Spine Drift &amp; Metallic Foil Calibration</p>
        </div>
        <div style="margin: 10pt 0;">{emblem_svg}</div>
        <div>
          <div class="kicker">Exact Symbolic &amp; Classical Editions</div>
          <div style="font-family:'Fira Mono',monospace; font-size:6.5pt; text-align:center; color:{fg}; margin-top:4pt;">6pt / 8pt / 10pt / 14pt FOIL &middot; 0.85pt ARCS &middot; 1.70pt GOLD</div>
        </div>
      </div>
    </div>
  </div>
</body>
</html>"""

    _render_html_to_pdf(_build_wrap(is_mask=False), wrap_pdf, style=style)
    _render_html_to_pdf(_build_wrap(is_mask=True), mask_pdf, style=style)
    return wrap_pdf, mask_pdf


# =============================================================================
# KIT 3 — CARDS & BLACK-STOCK WHITE/FOIL CALIBRATION KIT (TAROT + A2 + MASKS)
# =============================================================================


def build_kit3_cards_pdfs(
    output_dir: Path | None = None,
    *,
    style: CalibrationStyle | None = None,
) -> tuple[Path, Path, Path]:
    """Generate Kit 3: Tarot 2.75x4.75in deck test, 5x7in A2 card test, and Spot White/Foil masks."""
    out_dir = output_dir or DEFAULT_CALIBRATION_DIR
    tarot_pdf = out_dir / "kit3_card_tarot_275x475.pdf"
    a2_pdf = out_dir / "kit3_card_a2_5x7.pdf"
    masks_pdf = out_dir / "kit3_card_foil_white_masks.pdf"

    # MPC / card foil tolerances: 0.15mm(0.43pt), 0.20mm(0.57pt floor), 0.30mm(0.85pt), 0.50mm(1.42pt), 0.75mm(2.13pt)
    card_strokes = (0.43, 0.57, 0.85, 1.42, 2.13)
    card_gaps = (0.85, 1.13, 1.70, 2.83)  # 0.30mm, 0.40mm (MPC floor), 0.60mm, 1.00mm

    cross_w = _reg_crosshair_svg("#ffffff", 18)
    cross_g = _reg_crosshair_svg("#e8b85a", 18)
    cross_k = _reg_crosshair_svg("#000000", 18)

    # --- 1. TAROT 2.75" x 4.75" (+ 0.125" bleed = 3.0" x 5.0", 4 pages = 2 duplex cards) ---
    tarot_html = f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><style>
  @page {{ size: 3.0in 5.0in; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: #000000; color: #ffffff; font-family: "Noto Serif", serif; }}
  .card {{ width: 3.0in; height: 5.0in; padding: 0.24in; break-after: page; position: relative; background: #000000; display: flex; flex-direction: column; justify-content: space-between; }}
  .frame {{ border: 1.1pt solid #e8b85a; padding: 0.12in; height: 100%; display: flex; flex-direction: column; justify-content: space-between; }}
  .reg-tl {{ position: absolute; top: 0.14in; left: 0.14in; }}
  .reg-tr {{ position: absolute; top: 0.14in; right: 0.14in; }}
  .reg-bl {{ position: absolute; bottom: 0.14in; left: 0.14in; }}
  .reg-br {{ position: absolute; bottom: 0.14in; right: 0.14in; }}
  .hdr {{ font-family: "Fira Mono", monospace; font-size: 6pt; letter-spacing: 0.1em; color: #e8b85a; text-transform: uppercase; border-bottom: 0.5pt solid #444; padding-bottom: 3pt; display: flex; justify-content: space-between; }}
  .lbl {{ font-family: "Fira Mono", monospace; font-size: 5.5pt; color: #e8b85a; text-transform: uppercase; margin: 4pt 0 2pt 0; }}
</style></head>
<body>
  <!-- CARD 1 FRONT: WHITE & GOLD HAIRLINE + GAP DIAGNOSTIC -->
  <div class="card">
    <div class="reg-tl">{cross_w}</div><div class="reg-tr">{cross_w}</div>
    <div class="reg-bl">{cross_w}</div><div class="reg-br">{cross_w}</div>
    <div class="frame">
      <div class="hdr"><span>KIT 3 · TAROT</span><span>FRONT 1/2</span></div>
      <div>
        <div class="lbl">White-on-Black Strokes (0.15–0.75mm)</div>
        {_stroke_ladder_svg(card_strokes, stroke="#ffffff", label_color="#ffffff", width_px=230, row_h=14, show_mm=True)}
        <div class="lbl">Gold-Foil Strokes (MPC floor: 0.20mm)</div>
        {_stroke_ladder_svg(card_strokes, stroke="#e8b85a", label_color="#e8b85a", width_px=230, row_h=14, show_mm=True)}
        <div class="lbl">Foil Gap Floor (MPC floor: 0.40mm)</div>
        {_gap_ladder_svg(card_gaps, bar_color="#e8b85a", label_color="#e8b85a", width_px=230, row_h=14)}
        <div class="lbl">Reversed Micro-Text (5pt – 8pt)</div>
        <div style="font-size:5pt; line-height:1.25;">5pt Serif: Vesica to φ = (1+√5)/2</div>
        <div style="font-size:6.5pt; line-height:1.25;">6.5pt Serif: Euclid I.1 · Golden Ratio</div>
        <div style="font-size:7.5pt; line-height:1.25; font-family:'Fira Sans',sans-serif;">7.5pt Sans: GEOMETOR PRESS · 0.57pt MIN</div>
      </div>
      <div style="font-family:'Fira Mono',monospace; font-size:5pt; color:#aaa; text-align:center;">SAFE: 0.125&Prime; · HOLD TO LIGHT FOR DUPLEX SHIFT</div>
    </div>
  </div>

  <!-- CARD 1 BACK: DUPLEX REGISTRATION MIRROR -->
  <div class="card">
    <div class="reg-tl">{cross_g}</div><div class="reg-tr">{cross_g}</div>
    <div class="reg-bl">{cross_g}</div><div class="reg-br">{cross_g}</div>
    <div class="frame" style="justify-content:center; align-items:center; text-align:center;">
      <div style="font-family:'Fira Mono',monospace; font-size:6.5pt; letter-spacing:0.14em; color:#e8b85a; margin-bottom:10pt;">GEOMETOR PRESS</div>
      {_vesica_phi_svg(arc_color="#ffffff", aux_color="#666", gold_color="#e8b85a", point_fill="#000000", arc_sw=0.7, aux_sw=0.45, gold_sw=1.6, show_labels=False)}
      <div style="font-family:'Fira Mono',monospace; font-size:5.5pt; color:#bbb; margin-top:10pt;">DUPLEX MIRROR · CHECK ±0.5mm CORNER TARGETS</div>
    </div>
  </div>

  <!-- CARD 2 FRONT: REAL COLLECTOR CARD BENCHMARK -->
  <div class="card">
    <div class="frame">
      <div class="hdr"><span>THE GOLDEN DECK</span><span>&phi; · 01</span></div>
      <div style="margin: 8pt 0;">
        {_vesica_phi_svg(arc_color="#ffffff", aux_color="#7b8394", gold_color="#e8b85a", point_fill="#000000", arc_sw=0.75, aux_sw=0.5, gold_sw=1.8, show_labels=True)}
      </div>
      <div style="text-align:center;">
        <div style="font-size:11pt; color:#e8b85a; letter-spacing:0.06em;">Vesica to Golden Section</div>
        <div style="font-size:7pt; color:#d7d2c8; margin-top:3pt;">From two points in an empty field: |AG| / |AB| = (1 + &radic;5) / 2</div>
      </div>
    </div>
  </div>

  <!-- CARD 2 BACK: PROOF CERTIFICATE -->
  <div class="card">
    <div class="frame">
      <div class="hdr"><span>EXACT CERTIFICATE</span><span>Q(&radic;5)</span></div>
      <div style="font-size:7.5pt; line-height:1.45; color:#eee;">
        <p><strong style="color:#e8b85a;">Given:</strong> Points A(&minus;1, 0), B(1, 0).</p>
        <p><strong style="color:#e8b85a;">Construct:</strong> Circles (A, AB) and (B, BA) intersecting at C, D; bisector O(0, 0); golden circle (O, &radic;5) cutting line AB at &plusmn;&phi;.</p>
        <p><strong style="color:#e8b85a;">Verify:</strong> Exact symbolic equality over Q(&radic;5) with zero floating-point error.</p>
      </div>
      <div style="font-family:'Fira Mono',monospace; font-size:5.5pt; color:#e8b85a; text-align:center; border-top:0.5pt solid #444; padding-top:4pt;">GEOMETOR.COM &middot; TAROT 2.75&Prime;&times;4.75&Prime;</div>
    </div>
  </div>
</body>
</html>"""
    _render_html_to_pdf(tarot_html, tarot_pdf, style=style)

    # --- 2. A2 / 5"x7" GREETING CARD (+ 0.125" bleed = 5.25" x 7.25") ---
    def _build_a2(mode: str) -> str:
        # mode in ("composite", "mask_white", "mask_foil")
        is_mask = mode != "composite"
        bg = "#ffffff" if is_mask else "#000000"
        show_arcs = mode in ("composite", "mask_white")
        show_gold = mode in ("composite", "mask_foil")
        arc_col = "#000000" if mode == "mask_white" else "#ffffff"
        aux_col = "#000000" if mode == "mask_white" else "#7b8394"
        gold_col = "#000000" if mode == "mask_foil" else "#e8b85a"
        txt_col = "#000000" if is_mask else "#ffffff"
        accent = "#000000" if is_mask else "#e8b85a"
        border_style = (
            "1.4pt solid #000000"
            if mode == "mask_foil"
            else ("1.4pt solid #e8b85a" if mode == "composite" else "none")
        )
        badge = {
            "composite": "COMPOSITE PREVIEW · WHITE + GOLD FOIL ON SIRIO ULTRA BLACK / COLORPLAN EBONY",
            "mask_white": "SEPARATION MASK 1 — OPAQUE WHITE INK / MATTE WHITE FOIL (100% K VECTOR)",
            "mask_foil": "SEPARATION MASK 2 — METALLIC GOLD FOIL STAMP / SLEEKING (100% K VECTOR)",
        }[mode]
        cross = cross_k if is_mask else cross_w

        white_ladder = (
            _stroke_ladder_svg(
                (0.43, 0.57, 0.75, 1.00, 1.50, 2.00),
                stroke=arc_col,
                label_color=arc_col,
                width_px=380,
                row_h=15,
                show_mm=True,
            )
            if show_arcs
            else ""
        )
        foil_ladder = (
            _gap_ladder_svg(
                (0.85, 1.13, 1.70, 2.83, 4.25),
                bar_color=gold_col,
                label_color=gold_col,
                width_px=380,
                row_h=15,
            )
            if show_gold
            else ""
        )

        return f"""
  <div class="sheet" style="background:{bg}; color:{txt_col};">
    <div class="reg-tl">{cross}</div><div class="reg-tr">{cross}</div>
    <div class="reg-bl">{cross}</div><div class="reg-br">{cross}</div>
    <div class="frame" style="border:{border_style};">
      <div>
        <div class="kicker" style="color:{accent};">GEOMETOR Objects &middot; Kit 3 Stationery Calibration (5&Prime;&times;7&Prime;)</div>
        <div class="badge" style="color:{txt_col};">{badge}</div>
      </div>
      <div style="margin:4pt auto; width:3.15in;">
        {_vesica_phi_svg(arc_color=arc_col, aux_color=aux_col, gold_color=gold_col, point_fill=bg, arc_sw=0.80, aux_sw=0.55, gold_sw=1.75, show_arcs=show_arcs, show_gold=show_gold, show_labels=show_arcs)}
      </div>
      <div>
        {f'<div class="sub" style="color:{arc_col};">White Ink / Matte White Foil Stroke Ladder (0.43pt – 2.00pt)</div>{white_ladder}' if show_arcs else ''}
        {f'<div class="sub" style="color:{gold_col};">Gold Foil Gap-Bridging Ladder (0.30mm – 1.50mm)</div>{foil_ladder}' if show_gold else ''}
        <div style="font-size:6.5pt; color:{txt_col}; margin-top:4pt; display:flex; justify-content:space-between;">
          <span>6pt / 8pt / 10pt Reversed Serif &amp; Sans Test</span>
          <span>5.00&Prime;&times;7.00&Prime; (+0.125&Prime; Bleed)</span>
        </div>
      </div>
    </div>
  </div>"""

    a2_css = """
    @page { size: 5.25in 7.25in; margin: 0; }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: "Noto Serif", serif; }
    .sheet { width: 5.25in; height: 7.25in; padding: 0.32in; break-after: page; position: relative; }
    .frame { height: 100%; padding: 0.22in; display: flex; flex-direction: column; justify-content: space-between; }
    .reg-tl { position: absolute; top: 0.14in; left: 0.14in; }
    .reg-tr { position: absolute; top: 0.14in; right: 0.14in; }
    .reg-bl { position: absolute; bottom: 0.14in; left: 0.14in; }
    .reg-br { position: absolute; bottom: 0.14in; right: 0.14in; }
    .kicker { font-family: "Fira Mono", monospace; font-size: 6.8pt; letter-spacing: 0.1em; text-transform: uppercase; text-align: center; }
    .badge { font-family: "Fira Mono", monospace; font-size: 5.8pt; text-align: center; margin-top: 3pt; opacity: 0.85; }
    .sub { font-family: "Fira Mono", monospace; font-size: 6.2pt; text-transform: uppercase; letter-spacing: 0.06em; margin: 4pt 0 2pt 0; }
    """

    a2_back = f"""
  <div class="sheet" style="background:#000000; color:#ffffff;">
    <div class="reg-tl">{cross_g}</div><div class="reg-tr">{cross_g}</div>
    <div class="reg-bl">{cross_g}</div><div class="reg-br">{cross_g}</div>
    <div class="frame" style="border:0.8pt solid #e8b85a; justify-content:space-between;">
      <div>
        <div class="kicker" style="color:#e8b85a;">Kit 3 Back &middot; Duplex Alignment &amp; Shop Log</div>
        <p style="font-size:8pt; color:#ddd; text-align:center;">Inspect white opacity (no milky gray sink-in!), gold foil edge sharpness, zero gap bridging below 0.40mm, and clean back-to-front registration.</p>
      </div>
      <div style="font-family:'Fira Mono',monospace; font-size:7pt; line-height:2.1; color:#e8b85a; border:0.5pt solid #444; padding:10pt;">
        SHOP: ____________________________________<br/>
        BLACK STOCK: _____________________________<br/>
        WHITE PROCESS: ___________________________<br/>
        FOIL PROCESS: ____________________________<br/>
        MIN CLEAN LINE / GAP: ____________________<br/>
        VERDICT (1–5): ___________________________
      </div>
      <div class="kicker" style="color:#aaa;">GEOMETOR PRESS &middot; SIRIO ULTRA BLACK / COLORPLAN EBONY BENCHMARK</div>
    </div>
  </div>"""

    _render_html_to_pdf(
        f'<!doctype html><html><head><meta charset="utf-8"><style>{a2_css}</style></head><body>'
        f'{_build_a2("composite")}{a2_back}</body></html>',
        a2_pdf,
        style=style,
    )
    _render_html_to_pdf(
        f'<!doctype html><html><head><meta charset="utf-8"><style>{a2_css}</style></head><body>'
        f'{_build_a2("mask_white")}{_build_a2("mask_foil")}</body></html>',
        masks_pdf,
        style=style,
    )
    return tarot_pdf, a2_pdf, masks_pdf


# =============================================================================
# KIT 4 — POSTER & WALL-GRAPHICS BROADSIDE (18"x24" PDF + PRODIGI ART-FOIL PNG)
# =============================================================================


def build_kit4_poster_and_prodigi_foil(
    output_dir: Path | None = None,
    *,
    prodigi_dpi: int = 300,
    style: CalibrationStyle | None = None,
) -> tuple[Path, Path]:
    """Generate Kit 4: 18x24in Poster Calibration PDF + 3-channel Prodigi ART-FOIL RGBA PNG.

    Prodigi ``ART-FOIL`` pixel contract (strictly enforced):
    - ``RGBA(255, 255, 255, 0)`` (transparent): exposes raw 350gsm brushed Gold/Silver foil
    - ``RGBA(254, 254, 254, 255)`` (``#FEFEFE``): opaque white underbase ink
    - ``RGBA(0, 0, 0, 255)`` (``#000000``): solid matte UV black background
    """
    out_dir = output_dir or DEFAULT_CALIBRATION_DIR
    poster_pdf = out_dir / "kit4_poster_18x24.pdf"
    prodigi_png = out_dir / "kit4_prodigi_art_foil_18x24.png"

    poster_strokes = (0.25, 0.50, 0.75, 1.00, 1.50, 2.00, 3.00)
    shadow_steps = [
        ("0%", "#000000"),
        ("2%", "#050505"),
        ("4%", "#0a0a0a"),
        ("6%", "#0f0f0f"),
        ("8%", "#141414"),
        ("10%", "#1a1a1a"),
        ("15%", "#262626"),
        ("20%", "#333333"),
    ]
    shadow_cells = "".join(
        f'<div class="sh-cell" style="background:{hx};"><span>{pct}<br/>{hx}</span></div>'
        for pct, hx in shadow_steps
    )

    dist_rows = "".join(
        f'<div style="font-size:{pt}pt; line-height:1.18; margin-bottom:4pt;">'
        f'<span style="font-family:\'Fira Mono\',monospace; font-size:9pt; color:#e8b85a; margin-right:8pt;">{pt:2d}pt ({dist})</span>'
        f'<span>GEOMETOR · Euclid I.1 · φ = (1 + √5)/2</span></div>'
        for pt, dist in (
            (6, "1 FT"),
            (8, "1 FT"),
            (10, "2 FT"),
            (12, "3 FT"),
            (16, "4 FT"),
            (24, "6 FT"),
            (36, "8 FT"),
            (48, "12 FT"),
        )
    )

    poster_html = f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><style>
  @page {{ size: 18.25in 24.25in; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 0; font-family: "Noto Serif", "Liberation Serif", serif; background: #000000; color: #ffffff; }}
  .canvas {{ width: 18.25in; height: 24.25in; display: flex; flex-direction: column; }}
  .dark-zone {{ flex: 1; background: #000000; padding: 0.75in 0.85in 0.55in 0.85in; display: flex; flex-direction: column; justify-content: space-between; }}
  .cream-zone {{ height: 6.2in; background: #f6f2e9; color: #161513; padding: 0.45in 0.85in 0.65in 0.85in; border-top: 3pt solid #e8b85a; display: flex; flex-direction: column; justify-content: space-between; }}
  .top-bar {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1.2pt solid #e8b85a; padding-bottom: 10pt; }}
  .brand {{ font-size: 30pt; letter-spacing: 0.16em; color: #e8b85a; font-weight: 700; }}
  .meta {{ font-family: "Fira Mono", monospace; font-size: 10pt; letter-spacing: 0.1em; color: #c7c1b5; }}
  .hero-grid {{ display: flex; gap: 0.45in; align-items: center; margin: 0.25in 0; }}
  .hero-svg {{ flex: 1.35; border: 1.5pt solid #e8b85a; padding: 0.25in; background: #000000; }}
  .hero-side {{ flex: 1; }}
  .sec-hd {{ font-family: "Fira Mono", monospace; font-size: 10pt; letter-spacing: 0.1em; text-transform: uppercase; color: #e8b85a; border-bottom: 0.8pt solid #555; padding-bottom: 4pt; margin: 12pt 0 8pt 0; }}
  .sh-strip {{ display: flex; height: 0.72in; border: 1pt solid #666; }}
  .sh-cell {{ flex: 1; display: flex; align-items: center; justify-content: center; text-align: center; font-family: "Fira Mono", monospace; font-size: 8.5pt; color: #d8d3c8; }}
  .cream-cols {{ display: flex; gap: 0.5in; align-items: flex-start; }}
  .cream-col {{ flex: 1; }}
</style></head>
<body>
  <div class="canvas">
    <!-- TOP DARK-GROUND ZONE (NOCTURNAL POSTER / METAL / SILKSCREEN TEST) -->
    <div class="dark-zone">
      <div class="top-bar">
        <div class="brand">GEOMETOR</div>
        <div class="meta">KIT 4 &middot; POSTER &amp; WALL-GRAPHICS CALIBRATION &middot; 18&Prime;&times;24&Prime; (+0.125&Prime; BLEED)</div>
      </div>

      <div class="hero-grid">
        <div class="hero-svg">
          {_vesica_phi_svg(arc_color="#ffffff", aux_color="#7d8799", gold_color="#e8b85a", point_fill="#000000", arc_sw=1.35, aux_sw=0.75, gold_sw=2.5, show_labels=True)}
        </div>
        <div class="hero-side">
          <div class="sec-hd">White-on-Black Poster Strokes (0.25pt – 3.00pt)</div>
          {_stroke_ladder_svg(poster_strokes, stroke="#ffffff", label_color="#ffffff", width_px=460, row_h=28, show_mm=True)}
          <div class="sec-hd">Metallic Gold / Accent Strokes (0.25pt – 3.00pt)</div>
          {_stroke_ladder_svg(poster_strokes, stroke="#e8b85a", label_color="#e8b85a", width_px=460, row_h=28, show_mm=True)}
        </div>
      </div>

      <div>
        <div class="sec-hd">Viewing-Distance Typography Legibility (Reversed White on Obsidian Black)</div>
        {dist_rows}
      </div>

      <div>
        <div class="sec-hd">Obsidian Matte-Black Dmax &amp; Shadow-Separation Steps (Inspect for Crushing, Banding, or Color Cast)</div>
        <div class="sh-strip">{shadow_cells}</div>
      </div>
    </div>

    <!-- BOTTOM LIGHT-GROUND ARCHIVAL COMPARISON STRIP -->
    <div class="cream-zone">
      <div class="cream-cols">
        <div class="cream-col">
          <div style="font-family:'Fira Mono',monospace; font-size:9.5pt; letter-spacing:0.1em; color:#8b3a3a; border-bottom:0.8pt solid #b8860b; padding-bottom:4pt; margin-bottom:8pt;">ARCHIVAL CREAM COMPARISON · POSITIVE LINES (0.25pt – 3.00pt)</div>
          {_stroke_ladder_svg(poster_strokes, stroke="#111111", label_color="#111111", width_px=480, row_h=25, show_mm=True)}
        </div>
        <div class="cream-col">
          <div style="font-family:'Fira Mono',monospace; font-size:9.5pt; letter-spacing:0.1em; color:#8b3a3a; border-bottom:0.8pt solid #b8860b; padding-bottom:4pt; margin-bottom:8pt;">WALL-GRAPHIC SHOP BENCHMARK TARGETS</div>
          <p style="font-size:11pt; line-height:1.45; margin:0 0 8pt 0;">Compare this single broadside across: <strong>Prodigi Hahnemühle 308gsm</strong> (Matte Black pigment), <strong>Prodigi ART-FOIL 350gsm</strong> (companion PNG), <strong>WhiteWall Brushed Gold Aluminum</strong>, <strong>FinerWorks ChromaLuxe</strong>, <strong>Seizure Palace / Pragmatic Prints</strong> (PDX silkscreen), <strong>Premier Press VUTEk H5</strong>, and <strong>MC Laser Labs</strong> (anodized aluminum).</p>
          <div style="display:flex; gap:10pt; margin-top:10pt;">
            <div style="flex:1; height:0.65in; background:#000000; color:#fff; font-family:'Fira Mono',monospace; font-size:8pt; padding:6pt;">NEUTRAL BLACK<br/>#000000</div>
            <div style="flex:1; height:0.65in; background:#14100d; color:#e8b85a; font-family:'Fira Mono',monospace; font-size:8pt; padding:6pt;">WARM OBSIDIAN<br/>#14100D</div>
            <div style="flex:1; height:0.65in; background:#0d1016; color:#cde; font-family:'Fira Mono',monospace; font-size:8pt; padding:6pt;">COOL OBSIDIAN<br/>#0D1016</div>
            <div style="flex:1; height:0.65in; background:#b8860b; color:#fff; font-family:'Fira Mono',monospace; font-size:8pt; padding:6pt;">FONTES GOLD<br/>#B8860B</div>
          </div>
        </div>
      </div>
      <div style="font-family:'Fira Mono',monospace; font-size:8.5pt; color:#555; display:flex; justify-content:space-between; border-top:0.6pt solid #c8bfae; padding-top:6pt;">
        <span>GEOMETOR PRESS &middot; KIT 4 POSTER &amp; WALL GRAPHICS CALIBRATION</span>
        <span>EXACT VECTOR CALIBRATION &middot; VIEW AT 1 FT, 3 FT &amp; 8 FT</span>
      </div>
    </div>
  </div>
</body>
</html>"""
    _render_html_to_pdf(poster_html, poster_pdf, style=style)

    # --- 2. PRODIGI ART-FOIL 3-CHANNEL RGBA PNG (18" x 24" @ prodigi_dpi) ---
    # Render two crisp pure B&W PDFs (foil mask + white-ink mask) at exact 18"x24",
    # rasterize via pdftoppm at prodigi_dpi, and threshold cleanly into strict
    # Prodigi channels:
    #   - foil mask ON      -> RGBA(255, 255, 255, 0)   (transparent = exposed metallic foil)
    #   - white-ink mask ON -> RGBA(254, 254, 254, 255) (#FEFEFE = opaque white underbase)
    #   - background        -> RGBA(0, 0, 0, 255)       (#000000 = matte UV black)
    foil_strokes = (0.50, 0.75, 1.00, 1.50, 2.00, 3.00)
    foil_gaps = (0.85, 1.13, 1.70, 2.83, 4.25)

    def _prodigi_layer_html(layer: str) -> str:
        # layer == "foil" or "white"
        show_arcs = layer == "white"
        show_gold = layer == "foil"
        k = "#000000"
        foil_vis = "visible" if layer == "foil" else "hidden"
        white_vis = "visible" if layer == "white" else "hidden"
        header_block = (
            f'<div class="brand" style="visibility:{foil_vis};">GEOMETOR</div>'
            f'<div class="sub" style="visibility:{foil_vis};">PRODIGI ART-FOIL 3-CHANNEL CALIBRATION</div>'
            f'<div class="sub" style="visibility:{white_vis};">OPAQUE WHITE (#FEFEFE) &middot; BARE FOIL (TRANSPARENT) &middot; MATTE BLACK (#000000)</div>'
        )
        left_panel = (
            f'<div class="sec">EXPOSED METALLIC FOIL STROKES (0.50pt – 3.00pt)</div>'
            f'{_stroke_ladder_svg(foil_strokes, stroke=k, label_color=k, width_px=460, row_h=30, show_mm=True)}'
            f'<div class="sec">EXPOSED FOIL GAP-BRIDGING LADDER (0.30mm – 1.50mm)</div>'
            f'{_gap_ladder_svg(foil_gaps, bar_color=k, label_color=k, width_px=460, row_h=30)}'
            if layer == "foil"
            else ""
        )
        right_panel = (
            f'<div class="sec">OPAQUE WHITE INK (#FEFEFE) STROKES (0.50pt – 3.00pt)</div>'
            f'{_stroke_ladder_svg(foil_strokes, stroke=k, label_color=k, width_px=460, row_h=30, show_mm=True)}'
            f'<div class="sec">OPAQUE WHITE DISTANCE TYPOGRAPHY (8pt – 36pt)</div>'
            f'<div style="font-size:8pt;margin:4pt 0;">8pt (1 FT) — Euclid I.1 · Vesica to φ = (1+√5)/2</div>'
            f'<div style="font-size:12pt;margin:4pt 0;">12pt (3 FT) — Exact Symbolic Constructions</div>'
            f'<div style="font-size:18pt;margin:4pt 0;">18pt (5 FT) — GEOMETOR Objects</div>'
            f'<div style="font-size:32pt;margin:4pt 0;">32pt (8 FT) — φ = 1.61803</div>'
            if layer == "white"
            else ""
        )
        frame_border = "2.5pt solid #000000" if layer == "foil" else "2.5pt solid transparent"

        return f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  @page {{ size: 18in 24in; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: #ffffff; color: #000000; font-family: "Noto Serif", serif; }}
  .wrap {{ width: 18in; height: 24in; padding: 0.75in; }}
  .frame {{ width: 100%; height: 100%; border: {frame_border}; padding: 0.55in; display: flex; flex-direction: column; justify-content: space-between; }}
  .hdr {{ text-align: center; }}
  .brand {{ font-size: 46pt; letter-spacing: 0.2em; font-weight: 700; }}
  .sub {{ font-family: "Fira Mono", monospace; font-size: 11pt; letter-spacing: 0.1em; margin-top: 6pt; }}
  .cols {{ display: flex; gap: 0.5in; height: 6.4in; }}
  .col {{ flex: 1; }}
  .sec {{ font-family: "Fira Mono", monospace; font-size: 10pt; letter-spacing: 0.08em; margin: 10pt 0 6pt 0; font-weight: 700; }}
</style></head>
<body>
  <div class="wrap">
    <div class="frame">
      <div class="hdr">{header_block}</div>
      <div style="margin: 0.2in auto; width: 14.5in;">
        {_vesica_phi_svg(arc_color=k, aux_color=k, gold_color=k, point_fill="#ffffff", arc_sw=1.5, aux_sw=0.95, gold_sw=2.8, show_arcs=show_arcs, show_gold=show_gold, show_labels=show_arcs)}
      </div>
      <div class="cols">
        <div class="col">{left_panel}</div>
        <div class="col">{right_panel}</div>
      </div>
    </div>
  </div>
</body></html>"""

    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        foil_layer_pdf = _render_html_to_pdf(
            _prodigi_layer_html("foil"), tmp_path / "foil.pdf", style=style
        )
        white_layer_pdf = _render_html_to_pdf(
            _prodigi_layer_html("white"), tmp_path / "white.pdf", style=style
        )

        for tag, pdf_file in (("foil", foil_layer_pdf), ("white", white_layer_pdf)):
            subprocess.run(
                [
                    "pdftoppm",
                    "-png",
                    "-gray",
                    "-r",
                    str(prodigi_dpi),
                    "-singlefile",
                    str(pdf_file),
                    str(tmp_path / tag),
                ],
                check=True,
            )

        foil_gray = Image.open(tmp_path / "foil.png").convert("L")
        white_gray = Image.open(tmp_path / "white.png").convert("L")
        w, h = foil_gray.size
        if white_gray.size != (w, h):
            white_gray = white_gray.resize((w, h))

        # Threshold cleanly (ink pixels are dark < 180 on white background)
        # Priority: Foil (transparent) > Opaque White (#FEFEFE) > Matte Black (#000000)
        foil_mask = foil_gray.point(lambda p: 255 if p < 180 else 0, mode="1")
        white_mask = white_gray.point(lambda p: 255 if p < 180 else 0, mode="1")

        out_img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        white_fill = Image.new("RGBA", (w, h), (254, 254, 254, 255))
        foil_fill = Image.new("RGBA", (w, h), (255, 255, 255, 0))

        out_img.paste(white_fill, (0, 0), white_mask)
        out_img.paste(foil_fill, (0, 0), foil_mask)
        out_img.save(prodigi_png, format="PNG", dpi=(prodigi_dpi, prodigi_dpi))

    return poster_pdf, prodigi_png


def build_all_calibration_kits(
    output_dir: Path | None = None,
    *,
    kit: str = "all",
    prodigi_dpi: int = 300,
    style: CalibrationStyle | None = None,
) -> list[Path]:
    """Build one or all four GEOMETOR Press print calibration kits."""
    out_dir = output_dir or DEFAULT_CALIBRATION_DIR
    generated: list[Path] = []
    if kit in ("all", "kit1"):
        generated.append(
            build_kit1_book_interior_pdf(
                out_dir / "kit1_book_interior_6x9.pdf", style=style
            )
        )
    if kit in ("all", "kit2"):
        generated.extend(build_kit2_book_cover_pdfs(out_dir, style=style))
    if kit in ("all", "kit3"):
        generated.extend(build_kit3_cards_pdfs(out_dir, style=style))
    if kit in ("all", "kit4"):
        generated.extend(
            build_kit4_poster_and_prodigi_foil(
                out_dir, prodigi_dpi=prodigi_dpi, style=style
            )
        )
    return generated
