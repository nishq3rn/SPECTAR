#!/usr/bin/env python3
"""
SPECTAR Research Publication Figure Generator (7 IEEE Single-Column Vector Figures):
Generates 7 high-legibility 248pt-wide (3.44 in IEEE column width) dual PDF+SVG figures
directly from verified results in research_paper/results/exp*.json so two-column layout
packs continuously without forcing half-page vertical whitespace gaps:
  1. fig1_architecture             - Domain Firewall, Tri-State Availability & Online/Offline Stack
  2. fig2_thermal_network_schematic - Lumped-Capacitance 3-Node Thermal RC & Energy Flow Schematic
  3. fig3_ekf_block_diagram        - Closed-Loop Availability-Gated Thermal EKF Control Block Diagram
  4. fig4_observer_benchmark       - Vertical 2-Panel: DYN_NOM_00 Tracking & 35-Flight FAR vs AUC
  5. fig5_ablation_calibration     - Vertical 2-Panel: 5-Step Feature Ablation & OOF Reliability
  6. fig6_real_datasets            - Vertical 2-Panel: Real NGAFID 600-Flight & LiU-ICE Transfer
  7. fig7_energy_and_fusion        - Vertical 2-Panel: First-Law ODE Closure & DS Conflict Fusion
"""

import json
import math
import xml.sax.saxutils as sax
from pathlib import Path
from typing import List, Tuple, Optional

from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor

ROOT = Path(__file__).resolve().parents[2]
RES_DIR = ROOT / "research_paper" / "results"
FIG_DIR = ROOT / "research_paper" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# IEEE Colorblind-Safe Palette
NAVY = "#0B3C5D"
BLUE = "#0072B2"
GREEN = "#009E73"
ORANGE = "#E69F00"
RED = "#D55E00"
PURPLE = "#CC79A7"
SLATE = "#475569"
LIGHT_BG = "#F8FAFC"
GRID = "#E2E8F0"
DARK = "#0F172A"
WHITE = "#FFFFFF"

COL_W = 248.0  # Exact 3.44 in IEEE single-column width


class DualVectorWriter:
    """Draws identical vector geometry simultaneously to ReportLab PDF and clean SVG."""

    def __init__(self, stem: str, width: float, height: float):
        self.pdf_path = FIG_DIR / f"{stem}.pdf"
        self.svg_path = FIG_DIR / f"{stem}.svg"
        self.w = float(width)
        self.h = float(height)
        self.c = canvas.Canvas(str(self.pdf_path), pagesize=(self.w, self.h))
        self.svg_elems: List[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w:.1f} {self.h:.1f}" '
            f'width="{self.w:.1f}pt" height="{self.h:.1f}pt" '
            f'style="background:#ffffff;font-family:Helvetica,Arial,sans-serif;">'
        ]
        self.rect(0, 0, self.w, self.h, fill=WHITE, stroke=None)

    def _y(self, y_top: float) -> float:
        return self.h - y_top

    def rect(
        self, x: float, y: float, w: float, h: float,
        fill: Optional[str] = None, stroke: Optional[str] = DARK,
        lw: float = 0.8, rx: float = 0.0, dash: Optional[Tuple[int, int]] = None,
        fill_opacity: float = 1.0
    ):
        y_rl = self.h - y - h
        self.c.saveState()
        if dash:
            self.c.setDash(dash[0], dash[1])
        if fill:
            self.c.setFillColor(HexColor(fill))
            self.c.setFillAlpha(fill_opacity)
        if stroke:
            self.c.setStrokeColor(HexColor(stroke))
            self.c.setLineWidth(lw)
        f_flag = 1 if fill else 0
        s_flag = 1 if stroke else 0
        if rx > 0:
            self.c.roundRect(x, y_rl, w, h, rx, stroke=s_flag, fill=f_flag)
        else:
            self.c.rect(x, y_rl, w, h, stroke=s_flag, fill=f_flag)
        self.c.restoreState()

        fill_attr = f'fill="{fill}" fill-opacity="{fill_opacity:.2f}"' if fill else 'fill="none"'
        stroke_attr = f'stroke="{stroke}" stroke-width="{lw:.2f}"' if stroke else 'stroke="none"'
        dash_attr = f' stroke-dasharray="{dash[0]},{dash[1]}"' if dash else ""
        rx_attr = f' rx="{rx:.1f}"' if rx > 0 else ""
        self.svg_elems.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" {rx_attr} {fill_attr} {stroke_attr}{dash_attr}/>'
        )

    def line(
        self, x1: float, y1: float, x2: float, y2: float,
        color: str = DARK, lw: float = 1.0, dash: Optional[Tuple[int, int]] = None, opacity: float = 1.0
    ):
        self.c.saveState()
        self.c.setStrokeColor(HexColor(color))
        self.c.setStrokeAlpha(opacity)
        self.c.setLineWidth(lw)
        if dash:
            self.c.setDash(dash[0], dash[1])
        self.c.line(x1, self._y(y1), x2, self._y(y2))
        self.c.restoreState()

        dash_attr = f' stroke-dasharray="{dash[0]},{dash[1]}"' if dash else ""
        self.svg_elems.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{color}" stroke-width="{lw:.2f}" stroke-opacity="{opacity:.2f}"{dash_attr}/>'
        )

    def arrow(self, x1: float, y1: float, x2: float, y2: float, color: str = NAVY, lw: float = 1.05):
        self.line(x1, y1, x2, y2, color=color, lw=lw)
        ang = math.atan2(y2 - y1, x2 - x1)
        sz = 4.0
        px1 = x2 - sz * math.cos(ang - math.pi / 6.5)
        py1 = y2 - sz * math.sin(ang - math.pi / 6.5)
        px2 = x2 - sz * math.cos(ang + math.pi / 6.5)
        py2 = y2 - sz * math.sin(ang + math.pi / 6.5)
        self.polygon([(x2, y2), (px1, py1), (px2, py2)], fill=color, stroke=None)

    def polygon(self, pts: List[Tuple[float, float]], fill: Optional[str] = BLUE, stroke: Optional[str] = None, lw: float = 0.8, fill_opacity: float = 1.0):
        self.c.saveState()
        p = self.c.beginPath()
        p.moveTo(pts[0][0], self._y(pts[0][1]))
        for x, y in pts[1:]:
            p.lineTo(x, self._y(y))
        p.close()
        if fill:
            self.c.setFillColor(HexColor(fill))
            self.c.setFillAlpha(fill_opacity)
        if stroke:
            self.c.setStrokeColor(HexColor(stroke))
            self.c.setLineWidth(lw)
        self.c.drawPath(p, stroke=1 if stroke else 0, fill=1 if fill else 0)
        self.c.restoreState()

        p_str = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        fill_attr = f'fill="{fill}" fill-opacity="{fill_opacity:.2f}"' if fill else 'fill="none"'
        stroke_attr = f'stroke="{stroke}" stroke-width="{lw:.2f}"' if stroke else 'stroke="none"'
        self.svg_elems.append(f'<polygon points="{p_str}" {fill_attr} {stroke_attr}/>')

    def polyline(self, pts: List[Tuple[float, float]], color: str = BLUE, lw: float = 1.3, dash: Optional[Tuple[int, int]] = None):
        if len(pts) < 2:
            return
        self.c.saveState()
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(lw)
        if dash:
            self.c.setDash(dash[0], dash[1])
        p = self.c.beginPath()
        p.moveTo(pts[0][0], self._y(pts[0][1]))
        for x, y in pts[1:]:
            p.lineTo(x, self._y(y))
        self.c.drawPath(p, stroke=1, fill=0)
        self.c.restoreState()

        p_str = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        dash_attr = f' stroke-dasharray="{dash[0]},{dash[1]}"' if dash else ""
        self.svg_elems.append(f'<polyline points="{p_str}" fill="none" stroke="{color}" stroke-width="{lw:.2f}"{dash_attr}/>')

    def circle(self, cx: float, cy: float, r: float, fill: str = BLUE, stroke: Optional[str] = WHITE, lw: float = 0.7):
        self.c.saveState()
        self.c.setFillColor(HexColor(fill))
        if stroke:
            self.c.setStrokeColor(HexColor(stroke))
            self.c.setLineWidth(lw)
        self.c.circle(cx, self._y(cy), r, stroke=1 if stroke else 0, fill=1)
        self.c.restoreState()
        stroke_attr = f'stroke="{stroke}" stroke-width="{lw:.2f}"' if stroke else 'stroke="none"'
        self.svg_elems.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" {stroke_attr}/>')

    def text(
        self, x: float, y: float, label: str, size: float = 7.0,
        color: str = DARK, bold: bool = False, align: str = "left", rotate: float = 0.0
    ):
        font = "Helvetica-Bold" if bold else "Helvetica"
        self.c.saveState()
        self.c.setFillColor(HexColor(color))
        self.c.setFont(font, size)
        y_rl = self._y(y)
        if rotate != 0.0:
            self.c.translate(x, y_rl)
            self.c.rotate(rotate)
            if align == "center":
                self.c.drawCentredString(0, 0, label)
            elif align == "right":
                self.c.drawRightString(0, 0, label)
            else:
                self.c.drawString(0, 0, label)
        else:
            if align == "center":
                self.c.drawCentredString(x, y_rl, label)
            elif align == "right":
                self.c.drawRightString(x, y_rl, label)
            else:
                self.c.drawString(x, y_rl, label)
        self.c.restoreState()

        anchor = {"left": "start", "center": "middle", "right": "end"}[align]
        weight = "bold" if bold else "normal"
        tf = f' transform="rotate({-rotate:.1f} {x:.2f} {y:.2f})"' if rotate != 0.0 else ""
        self.svg_elems.append(
            f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size:.1f}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}"{tf}>{sax.escape(label)}</text>'
        )

    def save(self):
        self.c.showPage()
        self.c.save()
        self.svg_elems.append("</svg>")
        self.svg_path.write_text("\n".join(self.svg_elems))


def draw_axes(
    dv: DualVectorWriter, x0: float, y0: float, w: float, h: float,
    xlim: Tuple[float, float], ylim: Tuple[float, float],
    yticks: List[float], xticks: Optional[List[Tuple[float, str]]] = None,
    ylabel: str = "", xlabel: str = "", title: str = "", yfmt: str = "{:.1f}"
):
    dv.rect(x0, y0, w, h, fill=LIGHT_BG, stroke=SLATE, lw=0.6)
    ymin, ymax = ylim
    xmin, xmax = xlim

    def sx(val):
        return x0 + (val - xmin) / max(1e-9, xmax - xmin) * w

    def sy(val):
        return y0 + h - (val - ymin) / max(1e-9, ymax - ymin) * h

    for yt in yticks:
        yp = sy(yt)
        dv.line(x0, yp, x0 + w, yp, color=GRID, lw=0.6)
        dv.line(x0 - 3, yp, x0, yp, color=SLATE, lw=0.6)
        dv.text(x0 - 4.5, yp + 2.2, yfmt.format(yt), size=6.2, color=SLATE, align="right")

    if xticks:
        for xv, xlbl in xticks:
            xp = sx(xv)
            dv.line(xp, y0 + h, xp, y0 + h + 2.5, color=SLATE, lw=0.6)
            parts = xlbl.split("\n")
            for li, part in enumerate(parts):
                dv.text(xp, y0 + h + 9.2 + li * 6.8, part, size=6.0, color=SLATE, align="center")

    if title:
        dv.text(x0 + w / 2.0, y0 - 6.0, title, size=7.4, color=NAVY, bold=True, align="center")
    if xlabel:
        has_sub = any("\n" in t[1] for t in (xticks or []))
        x_off = 23.0 if has_sub else 18.0
        dv.text(x0 + w / 2.0, y0 + h + x_off, xlabel, size=6.6, color=DARK, bold=True, align="center")
    if ylabel:
        dv.text(x0 - 25.0, y0 + h / 2.0, ylabel, size=6.6, color=DARK, bold=True, align="center", rotate=90)
    return sx, sy


# ---------------------------------------------------------------------------
# FIGURE 1: ARCHITECTURE & DOMAIN FIREWALL (Single-Column 248 x 225)
# ---------------------------------------------------------------------------
def build_fig1():
    dv = DualVectorWriter("fig1_architecture", COL_W, 224)
    dv.text(COL_W / 2, 11, "SPECTAR Execution Boundary & Domain Firewall", size=7.8, color=NAVY, bold=True, align="center")

    # Online band
    dv.rect(4, 17, 240, 132, fill="#F0F9FF", stroke=BLUE, lw=0.8, rx=3)
    dv.text(10, 27, "ONLINE RUNTIME (FastAPI + WebSocket + 17 SQLite Tables)", size=6.1, color=NAVY, bold=True)

    # Row 1: 1 -> 2 -> 3
    row1 = [
        (9, 33, 70, 34, "1. Telemetry Feeds", ["NGAFID Cat A | Sim D", "ALFA Cat A- | REST Post"], "#E0F2FE", BLUE),
        (89, 33, 72, 34, "2. SI Norm & Firewall", ["Strict SI Units (OAT C)", "Quarantine Jet Proxies"], "#DCFCE7", GREEN),
        (171, 33, 68, 34, "3. Orchestrator", ["Algebraic Exp. Model", "State Purge on Switch"], "#FEF3C7", ORANGE),
    ]
    for x, y, w, h, ttl, lns, bg, brd in row1:
        dv.rect(x, y, w, h, fill=bg, stroke=brd, lw=0.75, rx=2.5)
        dv.text(x + w / 2, y + 9.5, ttl, size=5.8, color=DARK, bold=True, align="center")
        dv.text(x + w / 2, y + 18.5, lns[0], size=5.1, color=SLATE, align="center")
        dv.text(x + w / 2, y + 26.5, lns[1], size=5.1, color=SLATE, align="center")
    dv.arrow(79, 50, 89, 50, color=NAVY)
    dv.arrow(161, 50, 171, 50, color=NAVY)
    dv.arrow(205, 67, 205, 76, color=NAVY)

    # Row 2 inside online: 4 Diagnostics <- 3 & 5 Voice HMI
    dv.rect(128, 76, 111, 34, fill="#FCE7F3", stroke=RED, lw=0.75, rx=2.5)
    dv.text(183.5, 85.5, "4. Persistence, EHI & React GCS", size=5.8, color=DARK, bold=True, align="center")
    dv.text(183.5, 94.5, "3-FrameRule | Factorized EHI", size=5.1, color=SLATE, align="center")
    dv.text(183.5, 102.5, "Optional Advisory IsoForest + Risk", size=5.1, color=SLATE, align="center")

    dv.rect(9, 76, 108, 34, fill=WHITE, stroke=RED, lw=0.7, rx=2.5)
    dv.text(63, 85.5, "5. Safety-Gated 'Friday' HMI", size=5.8, color=RED, bold=True, align="center")
    dv.text(63, 94.5, "Wake-Word + 15s Confirm Lock", size=5.1, color=DARK, align="center")
    dv.text(63, 102.5, "Advisory Only (No ECU/Alert Mute)", size=5.1, color=SLATE, align="center")
    dv.arrow(128, 93, 117, 93, color=RED)

    # Tri-State Contract Box
    dv.rect(9, 115, 230, 28, fill=WHITE, stroke=BLUE, lw=0.7, rx=2.5)
    dv.text(14, 124.5, "Tri-State Provenance Contract (No Silent Zero-Padding):", size=5.7, color=NAVY, bold=True)
    dv.text(14, 134.5, "CALIBRATED_AE330 | PROVISIONAL_GA_REF | QUARANTINED/UNAVAILABLE", size=5.2, color=DARK)

    # Offline & Extensions band
    dv.rect(4, 155, 240, 64, fill="#F8FAFC", stroke=SLATE, lw=0.8, rx=3, dash=(3, 2))
    dv.text(10, 165, "OFFLINE SUBSYSTEMS & BENCHMARKED CONTROL EXTENSIONS", size=6.0, color=SLATE, bold=True)

    off_boxes = [
        (9, 171, 72, 42, "3-Node EKF", ["Thermal ODEs", "0% FAR, 99.1 us", "Sparse Masking"], GREEN),
        (88, 171, 74, 42, "Leak-Free ML", ["0 *_gt Leak", "Macro-F1 0.792", "Iso ECE 0.028"], BLUE),
        (169, 171, 70, 42, "Fusion Engine", ["DS / Bayes / Cons.", "Conflict K=0.697", "C-MAPSS Quar."], PURPLE),
    ]
    for x, y, w, h, ttl, lns, brd in off_boxes:
        dv.rect(x, y, w, h, fill=WHITE, stroke=brd, lw=0.75, rx=2, dash=(3, 2))
        dv.text(x + w / 2, y + 10, ttl, size=5.8, color=DARK, bold=True, align="center")
        for j, ln in enumerate(lns):
            dv.text(x + w / 2, y + 19.5 + j * 8.0, ln, size=5.1, color=SLATE, align="center")

    dv.save()


# ---------------------------------------------------------------------------
# FIGURE 2: 3-NODE LUMPED THERMAL RC NETWORK SCHEMATIC (248 x 162)
# ---------------------------------------------------------------------------
def build_fig2():
    dv = DualVectorWriter("fig2_thermal_network_schematic", COL_W, 164)
    dv.text(COL_W / 2, 11, "AE330 Coupled 3-Node Lumped Thermal Network Model", size=7.6, color=NAVY, bold=True, align="center")

    # Fuel energy inlet box (left)
    dv.rect(6, 26, 54, 42, fill="#FEF3C7", stroke=ORANGE, lw=0.8, rx=2.5)
    dv.text(33, 37, "Combustion", size=6.0, color=DARK, bold=True, align="center")
    dv.text(33, 46, "Q_fuel = m_f*LHV", size=5.2, color=DARK, align="center")
    dv.text(33, 55, "k_c(P_b)*(T_egt", size=5.0, color=SLATE, align="center")
    dv.text(33, 62, "- T_cht)", size=5.0, color=SLATE, align="center")

    # Exhaust & Brake sinks off bottom-left
    dv.rect(6, 84, 54, 30, fill="#F1F5F9", stroke=SLATE, lw=0.7, rx=2)
    dv.text(33, 95, "P_b & Q_exh", size=5.6, color=DARK, bold=True, align="center")
    dv.text(33, 105, "Work + Exhaust", size=5.0, color=SLATE, align="center")
    dv.arrow(33, 68, 33, 84, color=SLATE)

    # Node 1: Cylinder Head (CHT)
    dv.rect(70, 24, 58, 46, fill="#FEE2E2", stroke=RED, lw=0.9, rx=3)
    dv.text(99, 35, "Node 1: CHT", size=6.2, color=RED, bold=True, align="center")
    dv.text(99, 45, "C_cht * dT_cht/dt", size=5.2, color=DARK, align="center")
    dv.text(99, 54, "Sensors: CHT_1..4", size=5.0, color=SLATE, align="center")
    dv.text(99, 63, "(M_head * c_p)", size=4.9, color=SLATE, align="center")
    dv.arrow(60, 47, 70, 47, color=ORANGE)

    # Conductance k_hc arrow to Node 2
    dv.arrow(128, 47, 170, 47, color=DARK)
    dv.text(149, 41, "k_hc*(1-d_lk)", size=4.8, color=RED, bold=True, align="center")

    # Node 2: Coolant Jacket
    dv.rect(170, 24, 72, 46, fill="#E0F2FE", stroke=BLUE, lw=0.9, rx=3)
    dv.text(206, 35, "Node 2: Coolant", size=6.2, color=BLUE, bold=True, align="center")
    dv.text(206, 45, "C_cool*(1-d_lk)*dT/dt", size=5.0, color=DARK, align="center")
    dv.text(206, 54, "May be UNAVAILABLE", size=5.0, color=RED, bold=True, align="center")
    dv.text(206, 63, "(Masked in Sparse H)", size=4.9, color=SLATE, align="center")

    # Radiator Rejection Box bottom right
    dv.rect(166, 94, 74, 38, fill="#DCFCE7", stroke=GREEN, lw=0.8, rx=2.5)
    dv.text(203, 105, "Radiator + Thermostat", size=5.7, color=GREEN, bold=True, align="center")
    dv.text(203, 114, "phi_th(T_c)*(1-d_foul)", size=5.1, color=DARK, align="center")
    dv.text(203, 123, "* m_ram*cp*(T_c-T_amb)", size=4.9, color=SLATE, align="center")
    dv.arrow(203, 70, 203, 94, color=BLUE)
    dv.text(222, 84, "Q_rad", size=5.3, color=GREEN, bold=True)

    # Node 3: Oil Sump (bottom middle)
    dv.rect(76, 94, 66, 42, fill="#FCE7F3", stroke=PURPLE, lw=0.9, rx=3)
    dv.text(109, 105, "Node 3: Oil Sump", size=6.1, color=PURPLE, bold=True, align="center")
    dv.text(109, 114, "C_oil * dT_oil/dt", size=5.3, color=DARK, align="center")
    dv.text(109, 123, "k_fo*P_fric input", size=5.0, color=SLATE, align="center")
    dv.text(109, 131, "Probe: T_oil, P_oil", size=4.9, color=SLATE, align="center")

    # Coupling Oil <-> Coolant
    dv.arrow(142, 112, 180, 70, color=PURPLE)
    dv.text(153, 86, "k_oc", size=5.2, color=PURPLE, bold=True)

    # Bottom footer summary inside schematic
    dv.rect(6, 141, 234, 17, fill=LIGHT_BG, stroke=GRID, lw=0.6, rx=2)
    dv.text(123, 152, "Fault Couplings: d_lk = COOLANT_LEAK (0..0.80) | d_foul = RADIATOR_FOULING (0..0.65)", size=5.3, color=DARK, align="center")

    dv.save()


# ---------------------------------------------------------------------------
# FIGURE 3: CLOSED-LOOP AVAILABILITY-GATED EKF BLOCK DIAGRAM (248 x 162)
# ---------------------------------------------------------------------------
def build_fig3():
    dv = DualVectorWriter("fig3_ekf_block_diagram", COL_W, 162)
    dv.text(COL_W / 2, 11, "Availability-Gated 3-Node EKF & Huber-Joseph Loop", size=7.6, color=NAVY, bold=True, align="center")

    # Left Input Block
    dv.rect(6, 22, 54, 48, fill="#F1F5F9", stroke=SLATE, lw=0.75, rx=2.5)
    dv.text(33, 33, "Flight Inputs u_t", size=5.7, color=DARK, bold=True, align="center")
    dv.text(33, 42, "RPM, FuelFlow", size=5.0, color=SLATE, align="center")
    dv.text(33, 50, "T_amb, P_amb", size=5.0, color=SLATE, align="center")
    dv.text(33, 58, "IAS, EGT_avg", size=5.0, color=SLATE, align="center")

    # Heun Predictor + Jacobian
    dv.rect(72, 22, 74, 48, fill="#E0F2FE", stroke=BLUE, lw=0.85, rx=2.5)
    dv.text(109, 32, "Heun ODE Predict", size=5.8, color=NAVY, bold=True, align="center")
    dv.text(109, 42, "x_{t|t-1} (n_sub >= 5)", size=5.1, color=DARK, align="center")
    dv.text(109, 51, "Jacobian F_t = I+dt*df/dx", size=5.0, color=DARK, align="center")
    dv.text(109, 60, "P_{t|t-1} = F P F^T + Q", size=5.0, color=SLATE, align="center")
    dv.arrow(60, 46, 72, 46, color=NAVY)

    # Dynamic Masking Gate (Top Right)
    dv.rect(160, 22, 82, 48, fill="#DCFCE7", stroke=GREEN, lw=0.85, rx=2.5)
    dv.text(201, 32, "Mask Matrix H_t(M_t)", size=5.8, color=GREEN, bold=True, align="center")
    dv.text(201, 42, "Select ACTIVE probes:", size=5.0, color=DARK, align="center")
    dv.text(201, 51, "Full: [CHT, Cool, Oil]", size=5.0, color=DARK, align="center")
    dv.text(201, 60, "Sparse: Drop Cool row!", size=5.0, color=RED, bold=True, align="center")
    dv.arrow(146, 46, 160, 46, color=NAVY)

    # Innovation + Huber Gain Limiter (Bottom Right)
    dv.rect(144, 86, 98, 44, fill="#FEF3C7", stroke=ORANGE, lw=0.85, rx=2.5)
    dv.text(193, 96, "Normalized Innovation & Gate", size=5.7, color=DARK, bold=True, align="center")
    dv.text(193, 106, "z_i = (y_i - H x_pred) / sqrt(S_ii)", size=5.1, color=DARK, align="center")
    dv.text(193, 115, "g_i = min(1.0, 1.8 / |z_i|) [Huber]", size=5.1, color=RED, bold=True, align="center")
    dv.text(193, 124, "K_eff = K * diag(g)  [No Fault Absorb]", size=4.9, color=SLATE, align="center")
    dv.arrow(201, 70, 201, 86, color=GREEN)

    # Joseph Update & Diagnostics Output (Bottom Left)
    dv.rect(6, 86, 122, 44, fill="#FCE7F3", stroke=PURPLE, lw=0.85, rx=2.5)
    dv.text(67, 96, "Joseph Update & Persistence", size=5.8, color=PURPLE, bold=True, align="center")
    dv.text(67, 106, "P = (I-K_eff H)P(I-K_eff H)^T + K_eff R K_eff^T", size=4.8, color=DARK, align="center")
    dv.text(67, 115, "Retains P[1,0], P[1,2] Cross-Coupling", size=5.0, color=NAVY, align="center")
    dv.text(67, 124, "3-Frame |z| >= 3.0 -> Alert / DS Fusion", size=5.0, color=SLATE, align="center")
    dv.arrow(144, 108, 128, 108, color=ORANGE)

    # Feedback Loop arrow x_{t|t}, P_{t|t} -> Predictor
    dv.polyline([(67, 86), (67, 77), (109, 77)], color=NAVY, lw=1.0)
    dv.arrow(109, 77, 109, 70, color=NAVY)
    dv.text(88, 75, "x_{t|t}, P_{t|t}", size=5.0, color=NAVY, bold=True, align="center")

    dv.rect(6, 137, 236, 18, fill=LIGHT_BG, stroke=GRID, lw=0.6, rx=2)
    dv.text(124, 149, "Verified Timing: 99.1 us/step (10.09 kHz CPU) | 0.00% Nominal FAR | 0.9350 All-Fault ROC-AUC", size=5.2, color=NAVY, bold=True, align="center")

    dv.save()


# ---------------------------------------------------------------------------
# FIGURE 4: VERTICAL 2-PANEL OBSERVER TRACKING & BENCHMARK (248 x 252)
# ---------------------------------------------------------------------------
def build_fig4(exp1: dict):
    dv = DualVectorWriter("fig4_observer_benchmark", COL_W, 252)
    trace = exp1["sample_nominal_trace"]
    obs = exp1["observer_comparison"]

    # Panel A (Top): Dynamic tracking
    sx, sy = draw_axes(
        dv, 34, 16, 206, 88,
        xlim=(0, 240), ylim=(100, 225),
        yticks=[110, 140, 170, 200],
        xticks=[(0, "0s"), (60, "60s"), (120, "120s"), (180, "180s"), (240, "240s")],
        ylabel="CHT (deg C)", xlabel="Flight Time on DYN_NOM_00",
        title="A. Dynamic CHT Tracking During Climb/Cruise/Descent", yfmt="{:.0f}",
    )
    dv.polyline([(sx(r["t"]), sy(r["cht_meas"])) for r in trace[::2]], color="#94A3B8", lw=2.2)
    dv.polyline([(sx(r["t"]), sy(r["cht_cal_alg"])) for r in trace[::2]], color=RED, lw=1.1, dash=(3, 2))
    dv.polyline([(sx(r["t"]), sy(r["cht_ekf"])) for r in trace[::2]], color=GREEN, lw=1.2)

    dv.rect(134, 19, 102, 31, fill=WHITE, stroke=GRID, lw=0.5, rx=2)
    dv.line(138, 25, 150, 25, color="#94A3B8", lw=2.2)
    dv.text(154, 27.3, "Measured CHT", size=5.4, color=DARK)
    dv.line(138, 34, 150, 34, color=GREEN, lw=1.2)
    dv.text(154, 36.3, "3-Node EKF", size=5.4, color=GREEN, bold=True)
    dv.line(138, 43, 150, 43, color=RED, lw=1.1, dash=(3, 2))
    dv.text(154, 45.3, "Cal. Alg MVEM", size=5.4, color=RED)

    # Panel B (Bottom): FAR vs AUC Bars
    sx2, sy2 = draw_axes(
        dv, 34, 138, 206, 82,
        xlim=(0, 5), ylim=(0, 112),
        yticks=[0, 25, 50, 75, 100],
        xticks=[(0.5, "Redline"), (1.5, "Uncal."), (2.5, "Cal.Alg"), (3.5, "EKF\nFull"), (4.5, "EKF\nSparse")],
        ylabel="Score / FAR (%)", xlabel="Observer Mode (35 AE330 Flights, +/-6% Mismatch)",
        title="B. Nominal False Alarm Rate (%) vs. Fault ROC-AUC (%)", yfmt="{:.0f}",
    )
    full = obs["FULL_AE330_SENSORS"]
    spr = obs["SPARSE_NO_MAP_NO_COOLANT"]
    cats = [
        (full["nominal_thermal_far_pct"]["redline"]["mean"], full["all_faults_roc_auc"]["redline"] * 100, full["thermal_cooling_fault_roc_auc"]["redline"] * 100),
        (full["nominal_thermal_far_pct"]["uncal_mvem"]["mean"], full["all_faults_roc_auc"]["uncal_mvem"] * 100, 0.0),
        (full["nominal_thermal_far_pct"]["cal_alg"]["mean"], full["all_faults_roc_auc"]["cal_alg"] * 100, full["thermal_cooling_fault_roc_auc"]["cal_alg"] * 100),
        (full["nominal_thermal_far_pct"]["thermal_ekf"]["mean"], full["all_faults_roc_auc"]["thermal_ekf"] * 100, full["thermal_cooling_fault_roc_auc"]["thermal_ekf"] * 100),
        (spr["nominal_thermal_far_pct"]["thermal_ekf"]["mean"], spr["all_faults_roc_auc"]["thermal_ekf"] * 100, spr["thermal_cooling_fault_roc_auc"]["thermal_ekf"] * 100),
    ]
    bw = 9.0
    for i, (far_v, auc_all, auc_cool) in enumerate(cats):
        cx = 34 + (i + 0.5) * (206 / 5.0)
        y1 = sy2(far_v)
        dv.rect(cx - 1.5 * bw, y1, bw, sy2(0) - y1, fill=RED, stroke=None)
        dv.text(cx - 1.0 * bw, y1 - 2.2, f"{far_v:.0f}", size=5.0, color=RED, bold=True, align="center")
        y2 = sy2(auc_all)
        dv.rect(cx - 0.45 * bw, y2, bw, sy2(0) - y2, fill=NAVY, stroke=None)
        dv.text(cx + 0.05 * bw, y2 - 2.2, f"{auc_all:.0f}", size=5.0, color=NAVY, bold=True, align="center")
        if auc_cool > 0:
            y3 = sy2(auc_cool)
            dv.rect(cx + 0.6 * bw, y3, bw, sy2(0) - y3, fill=GREEN, stroke=None)
            dv.text(cx + 1.1 * bw, y3 - 2.2, f"{auc_cool:.0f}", size=5.0, color=GREEN, bold=True, align="center")

    dv.save()


# ---------------------------------------------------------------------------
# FIGURE 5: VERTICAL 2-PANEL ABLATION & CALIBRATION (248 x 252)
# ---------------------------------------------------------------------------
def build_fig5(exp2: dict):
    dv = DualVectorWriter("fig5_ablation_calibration", COL_W, 252)
    ab = exp2["feature_ablation"]
    cal = exp2["calibration"]

    steps = ["step1_raw", "step2_rolling", "step3_algebraic_res", "step4_ekf_innov", "step5_cyl_disp"]
    labels = ["1.Raw\n(19)", "2.+Roll\n(35)", "3.+Alg\n(41)", "4.+EKF\n(50)", "5.+Cyl\n(58)"]

    sx1, sy1 = draw_axes(
        dv, 34, 16, 206, 86,
        xlim=(0.5, 5.5), ylim=(0.55, 1.02),
        yticks=[0.60, 0.70, 0.80, 0.90, 1.00],
        xticks=[(i + 1, lbl) for i, lbl in enumerate(labels)],
        ylabel="5-Fold CV Score", xlabel="Cumulative Feature Stage (AE330 8-Class)",
        title="A. Feature Ablation (Macro-F1 Solid / PR-AUC Dashed)", yfmt="{:.2f}",
    )
    f1_pts, pr_pts = [], []
    for i, st in enumerate(steps):
        xv = i + 1.0
        m_f1, s_f1 = ab[st]["macro_f1"]["mean"], ab[st]["macro_f1"]["std"]
        m_pr = ab[st]["pr_auc"]["mean"]
        f1_pts.append((sx1(xv), sy1(m_f1)))
        pr_pts.append((sx1(xv), sy1(m_pr)))
        top_y, bot_y = sy1(min(1.0, m_f1 + s_f1)), sy1(m_f1 - s_f1)
        dv.line(sx1(xv), bot_y, sx1(xv), top_y, color=BLUE, lw=0.8)
        dv.line(sx1(xv) - 2.5, bot_y, sx1(xv) + 2.5, bot_y, color=BLUE, lw=0.8)
        dv.line(sx1(xv) - 2.5, top_y, sx1(xv) + 2.5, top_y, color=BLUE, lw=0.8)
    dv.polyline(pr_pts, color=GREEN, lw=1.3, dash=(3, 2))
    dv.polyline(f1_pts, color=BLUE, lw=1.4)
    for (px, py), st in zip(f1_pts, steps):
        dv.circle(px, py, 2.4, fill=BLUE)
        dv.text(px + 10.5, py + 7.5, f"{ab[st]['macro_f1']['mean']:.3f}", size=5.2, color=BLUE, bold=True, align="center")
    for (px, py), st in zip(pr_pts, steps):
        dv.circle(px, py, 2.2, fill=GREEN)
        dv.text(px, py - 5.0, f"{ab[st]['pr_auc']['mean']:.3f}", size=5.2, color=GREEN, bold=True, align="center")

    sx2, sy2 = draw_axes(
        dv, 34, 140, 206, 86,
        xlim=(0.0, 1.0), ylim=(0.0, 1.0),
        yticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        xticks=[(0.0, "0.0"), (0.2, "0.2"), (0.4, "0.4"), (0.6, "0.6"), (0.8, "0.8"), (1.0, "1.0")],
        ylabel="Empirical Acc.", xlabel="Predicted Anomaly Probability (Out-of-Fold)",
        title="B. Reliability Diagram (Isotonic Cuts ECE 0.114 -> 0.028)", yfmt="{:.1f}",
    )
    dv.line(sx2(0), sy2(0), sx2(1), sy2(1), color=SLATE, lw=0.9, dash=(4, 3))
    for key, col in [("hgb_raw", RED), ("rf_raw", ORANGE), ("hgb_isotonic_oof", GREEN)]:
        pts = [(sx2(b["mean_confidence"]), sy2(b["empirical_accuracy"])) for b in cal[key]["reliability_diagram"] if b["sample_count"] > 0]
        dv.polyline(pts, color=col, lw=1.3)
        for px, py in pts:
            dv.circle(px, py, 2.0, fill=col)

    dv.rect(128, 193, 108, 31, fill=WHITE, stroke=GRID, lw=0.5, rx=2)
    dv.circle(134, 200, 2.0, fill=RED)
    dv.text(139, 202.2, f"HGB Raw (ECE={cal['hgb_raw']['expected_calibration_error']:.3f})", size=5.1, color=RED, bold=True)
    dv.circle(134, 209, 2.0, fill=ORANGE)
    dv.text(139, 211.2, f"RF Raw (ECE={cal['rf_raw']['expected_calibration_error']:.3f})", size=5.1, color=ORANGE, bold=True)
    dv.circle(134, 218, 2.0, fill=GREEN)
    dv.text(139, 220.2, f"HGB+Iso (ECE={cal['hgb_isotonic_oof']['expected_calibration_error']:.3f})", size=5.1, color=GREEN, bold=True)

    dv.save()


# ---------------------------------------------------------------------------
# FIGURE 6: VERTICAL 2-PANEL NGAFID FLEET & LiU-ICE HARDWARE (248 x 252)
# ---------------------------------------------------------------------------
def build_fig6(exp3: dict):
    dv = DualVectorWriter("fig6_real_datasets", COL_W, 252)
    ng = exp3["ngafid_real_fleet"]
    liu = exp3["liuice_real_hardware_transfer"]["unseen_physical_intake_leak_zeroshot"]
    iso_fix = exp3["domain_and_cmapss"]["anomaly_domain_isolation"]

    sx1, sy1 = draw_axes(
        dv, 34, 16, 206, 86,
        xlim=(0, 4), ylim=(0.45, 0.85),
        yticks=[0.50, 0.60, 0.70, 0.80],
        xticks=[(0.5, "POH"), (1.5, "LogReg"), (2.5, "RF"), (3.5, "HGB")],
        ylabel="Group ROC-AUC", xlabel="FAA/UND NGAFID (600 Flights: Pre vs. Post Maint.)",
        title="A. NGAFID 600-Flight Maint. (Orn=Raw, Navy=Phys)", yfmt="{:.2f}",
    )
    poh_auc = ng["static_poh_redline"]["roc_auc"]
    dv.rect(34 + 17, sy1(poh_auc), 18, sy1(0.45) - sy1(poh_auc), fill=SLATE, stroke=None)
    dv.text(34 + 26, sy1(poh_auc) - 2.5, f"{poh_auc:.3f}", size=5.4, color=SLATE, bold=True, align="center")
    for idx, mname in enumerate(["LogisticRegression", "RandomForest", "HistGradientBoosting"]):
        cx = 34 + (idx + 1.5) * (206 / 4.0)
        r_m, r_s = ng["raw_telemetry_models"][mname]["roc_auc"]["mean"], ng["raw_telemetry_models"][mname]["roc_auc"]["std"]
        p_m, p_s = ng["physics_conditioned_models"][mname]["roc_auc"]["mean"], ng["physics_conditioned_models"][mname]["roc_auc"]["std"]
        dv.rect(cx - 11.5, sy1(r_m), 10.5, sy1(0.45) - sy1(r_m), fill=ORANGE, stroke=None)
        dv.line(cx - 6.2, sy1(r_m - r_s), cx - 6.2, sy1(r_m + r_s), color=DARK, lw=0.7)
        dv.text(cx - 8.5, sy1(r_m + r_s) - 2.5, f"{r_m:.3f}", size=5.1, color=ORANGE, bold=True, align="center")
        dv.rect(cx + 1.0, sy1(p_m), 10.5, sy1(0.45) - sy1(p_m), fill=NAVY, stroke=None)
        dv.line(cx + 6.2, sy1(p_m - p_s), cx + 6.2, sy1(p_m + p_s), color=DARK, lw=0.7)
        dv.text(cx + 8.5, sy1(p_m + p_s) - 2.5, f"{p_m:.3f}", size=5.1, color=NAVY, bold=True, align="center")

    sx2, sy2 = draw_axes(
        dv, 34, 138, 206, 86,
        xlim=(0, 3), ylim=(0.0, 1.00),
        yticks=[0.0, 0.25, 0.50, 0.75, 1.00],
        xticks=[(0.5, "LiU 4mm\nIntake Leak"), (1.5, "LiU 6mm\nIntake Leak"), (2.5, "Anomaly\nDomain Audit")],
        ylabel="ROC-AUC", xlabel="Zero-Shot Transfer & Domain Quarantine (Red=Raw, Green=Phys)",
        title="B. Real LiU-ICE FTP-75 -> WLTP Leak & Anomaly Firewall", yfmt="{:.2f}",
    )
    dv.line(34, sy2(0.50), 240, sy2(0.50), color=SLATE, lw=0.7, dash=(3, 2))
    pairs = [
        (liu["wltp_f_iml_4mm.csv"]["raw_isoforest_roc_auc"], liu["wltp_f_iml_4mm.csv"]["speed_density_maf_residual_roc_auc"]),
        (liu["wltp_f_iml_6mm.csv"]["raw_isoforest_roc_auc"], liu["wltp_f_iml_6mm.csv"]["speed_density_maf_residual_roc_auc"]),
        (iso_fix["pooled_zero_imputed_auc"], iso_fix["isolated_domain_roc_auc"]),
    ]
    for i, (bv, pv) in enumerate(pairs):
        cx = 34 + (i + 0.5) * (206 / 3.0)
        dv.rect(cx - 14, sy2(bv), 13, sy2(0.0) - sy2(bv), fill=RED, stroke=None)
        dv.text(cx - 7.5, sy2(bv) - 2.5, f"{bv:.3f}", size=5.4, color=RED, bold=True, align="center")
        dv.rect(cx + 1, sy2(pv), 13, sy2(0.0) - sy2(pv), fill=GREEN, stroke=None)
        dv.text(cx + 7.5, sy2(pv) - 2.5, f"{pv:.3f}", size=5.4, color=GREEN, bold=True, align="center")

    dv.save()


# ---------------------------------------------------------------------------
# FIGURE 7: VERTICAL 2-PANEL ENERGY AUDIT & FUSION CONFLICT (248 x 252)
# ---------------------------------------------------------------------------
def build_fig7(exp1: dict, exp2: dict):
    dv = DualVectorWriter("fig7_energy_and_fusion", COL_W, 252)
    cases = exp1["first_law_audit"]["cases"]
    fus = exp2["fusion_conflict_scenarios"]

    sx1, sy1 = draw_axes(
        dv, 34, 16, 206, 86,
        xlim=(0, 4), ylim=(0, 112),
        yticks=[0, 25, 50, 75, 100],
        xticks=[(0.5, "Takeoff\n112s"), (1.5, "Cruise\n112s"), (2.5, "Climb\n112s"), (3.5, "Cruise\n600s")],
        ylabel="% Q_fuel", xlabel="Operating Point (Navy=P_b Blue=Q_rad Orn=Exh Grn=Stor Red=Err)",
        title="A. True First-Law ODE Energy Closure Balance", yfmt="{:.0f}",
    )
    for i, c in enumerate(cases):
        qf = c["q_fuel_kw"]
        segs = [
            (100.0 * c["p_brake_kw"] / qf, NAVY),
            (100.0 * c["q_rad_block_kw"] / qf, BLUE),
            (100.0 * c["q_exh_kw"] / qf, ORANGE),
            (100.0 * c["q_stored_kw"] / qf, GREEN),
            (c["closure_error_pct"], RED),
        ]
        cx = 34 + (i + 0.5) * (206 / 4.0) - 12
        cum = 0.0
        for pct, col in segs:
            yb, yt = sy1(cum), sy1(cum + pct)
            dv.rect(cx, yt, 24, yb - yt, fill=col, stroke=WHITE, lw=0.4)
            cum += pct
        dv.text(cx + 12, sy1(cum) - 2.5, f"{c['closure_error_pct']:.1f}%", size=5.2, color=RED, bold=True, align="center")

    sx2, sy2 = draw_axes(
        dv, 34, 138, 206, 86,
        xlim=(0, 3), ylim=(0.0, 1.15),
        yticks=[0.0, 0.25, 0.50, 0.75, 1.00],
        xticks=[(0.5, "Unanimous\nFault"), (1.5, "Sensor\nConflict"), (2.5, "Sparse\nMissing")],
        ylabel="Belief / K", xlabel="Scenario (Navy=DS Blue=Bayes Green=Cons Red=Conflict K)",
        title="B. Evidential Fusion Under Conflict (K=0.697) & Sparsity", yfmt="{:.2f}",
    )
    for i, sk in enumerate(["Unanimous_Fault_Agreement", "Conflicting_Single_Sensor_Drift", "Sparse_Airframe_Degraded_Evidence"]):
        cx = 34 + (i + 0.5) * (206 / 3.0)
        d = fus[sk]
        vals = [
            (d["DempsterShafer"]["p_fault"], NAVY),
            (d["WeightedBayesian"]["p_fault"], BLUE),
            (d["ConsensusHybrid"]["p_fault"], GREEN),
            (d["DempsterShafer"]["conflict_K"], RED),
        ]
        for j, (v, col) in enumerate(vals):
            bx = cx - 20 + j * 10.5
            dv.rect(bx, sy2(max(0.01, v)), 9.0, sy2(0) - sy2(max(0.01, v)), fill=col, stroke=None)
            if v >= 0.05 or j == 1:
                y_off = -2.5 if not (i == 1 and j == 2) else -8.0
                dv.text(bx + 4.5, sy2(max(0.01, v)) + y_off, f"{v:.2f}", size=4.9, color=col, bold=True, align="center")

    dv.save()


def main():
    exp1 = json.loads((RES_DIR / "exp1_observer_and_physics.json").read_text())
    exp2 = json.loads((RES_DIR / "exp2_leakfree_ae330_ml.json").read_text())
    exp3 = json.loads((RES_DIR / "exp3_real_ngafid_and_liuice.json").read_text())

    # Remove old wide figure names if superseded so no stale refs linger
    for old_stem in ("fig2_observer_benchmark", "fig3_ablation_calibration", "fig4_real_datasets", "fig5_energy_and_fusion"):
        for ext in (".pdf", ".svg"):
            p = FIG_DIR / f"{old_stem}{ext}"
            if p.exists():
                p.unlink()

    build_fig1()
    build_fig2()
    build_fig3()
    build_fig4(exp1)
    build_fig5(exp2)
    build_fig6(exp3)
    build_fig7(exp1, exp2)
    print(f"Generated 7 IEEE column-width (248pt) dual PDF+SVG figures in {FIG_DIR}")


if __name__ == "__main__":
    main()
