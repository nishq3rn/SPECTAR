#!/usr/bin/env python3
"""
Complete Zero-Whitespace Two-Column IEEE Research Paper Builder (ReportLab + sips):
Renders the full 10+ page IEEE two-column manuscript matching research_paper/latex/main.tex
and references.bib, embedding all 7 single-column diagrams/plots, 13 IEEE booktabs tables,
32 numbered equations, 6 explicit worked calculations, and 24 references using a deferred
[t]-float column packer that prevents blank column-bottom whitespace.

Layout features strictly enforced per IEEE conference format:
  - Email placed cleanly on its own line below Lovely Professional University
  - Zero meta-preview disclaimer notes, zero running surname header, zero Xplore watermarks
  - Dynamic Page-1 title+author height measurement eliminating dead header whitespace
  - Pure continuous two-column greedy packing (zero premature manual FrameBreaks)
"""

import json
import shutil
import subprocess
from pathlib import Path
from typing import List, Tuple

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    BaseDocTemplate,
    PageTemplate,
    Frame,
    NextPageTemplate,
    ActionFlowable,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    FrameBreak,
    KeepTogether,
)

ROOT = Path(__file__).resolve().parents[2]
RES_DIR = ROOT / "research_paper" / "results"
FIG_DIR = ROOT / "research_paper" / "figures"
DELIV_DIR = ROOT / "research_paper" / "deliverables"
DELIV_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = DELIV_DIR / "SPECTAR_IEEE_Paper_Preview.pdf"
OUT_PDF_ALIAS = DELIV_DIR / "SPECTAR_IEEE_Research_Paper.pdf"

NAVY = HexColor("#0B3C5D")
DARK = HexColor("#111827")
MUTED = HexColor("#475569")
LIGHT_BG = HexColor("#F8FAFC")
CALC_BG = HexColor("#F1F5F9")
BORDER = HexColor("#CBD5E1")


def _rasterize_figs() -> dict:
    tmp_dir = Path("/tmp/spectar_fig_pngs_v2")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for stem in (
        "fig1_architecture",
        "fig2_thermal_network_schematic",
        "fig3_ekf_block_diagram",
        "fig4_observer_benchmark",
        "fig5_ablation_calibration",
        "fig6_real_datasets",
        "fig7_energy_and_fusion",
    ):
        pdf_p = FIG_DIR / f"{stem}.pdf"
        png_p = tmp_dir / f"{stem}.png"
        subprocess.run(
            ["/usr/bin/sips", "-s", "format", "png", "-Z", "1800", str(pdf_p), "--out", str(png_p)],
            check=True,
            capture_output=True,
        )
        paths[stem] = png_p
    return paths


def _page_num_only(canvas_obj, doc):
    canvas_obj.saveState()
    w, _ = letter
    canvas_obj.setFont("Times-Roman", 8.5)
    canvas_obj.setFillColor(MUTED)
    canvas_obj.drawCentredString(w / 2.0, 0.34 * inch, f"{doc.page}")
    canvas_obj.restoreState()


class _FlushFloats(ActionFlowable):
    """Forces any queued deferred floats to drain before major structural boundaries (e.g., References)."""
    def apply(self, doc):
        pass


class FloatIEEEDocTemplate(BaseDocTemplate):
    """
    Two-column IEEE BaseDocTemplate implementing LaTeX-style [t] float deferral:
    When a table or figure exceeds remaining height in the current column, it defers
    to the next fitting slot while prose or smaller tables fill the remainder of the
    current column—eliminating bottom-of-column white gaps.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._float_queue = []
        self._frame_tag = None
        self._deferred_ids = set()

    @staticmethod
    def _true_height(flow, canv, aw, ah):
        if hasattr(flow, "_content"):
            total = 0.0
            for child in flow._content:
                _, ch = child.wrapOn(canv, aw, ah)
                total += ch
            return total
        _, fh = flow.wrapOn(canv, aw, ah)
        return fh

    def filterFlowables(self, flowables):
        if not flowables:
            return
        frame = getattr(self, "frame", None)
        if frame is None:
            return

        ftag = (self.page, frame.id)
        if ftag != self._frame_tag:
            self._frame_tag = ftag
            self._deferred_ids.clear()

        # At FlushFloats sentinel, dump all remaining deferred floats right ahead of the sentinel
        if isinstance(flowables[0], _FlushFloats):
            if self._float_queue:
                pending = list(self._float_queue)
                self._float_queue.clear()
                for idx, item in enumerate(pending):
                    flowables.insert(idx, item)
            return

        # Place the earliest queued float that fits current column space (first-fit atTop or best-fit mid-column)
        if self._float_queue and not isinstance(flowables[0], ActionFlowable):
            avail_y = frame._y - frame._y1
            for qi, qf in enumerate(self._float_queue):
                if id(qf) in self._deferred_ids:
                    continue
                qh = self._true_height(qf, self.canv, frame._aW, frame._aH)
                if frame._atTop or qh <= avail_y + 1.0:
                    flowables.insert(0, self._float_queue.pop(qi))
                    return

        # Defer oversize float when not at top of column and either prose OR a smaller fitting float follows
        while (
            flowables
            and getattr(flowables[0], "_is_float", False)
            and (not frame._atTop)
            and id(flowables[0]) not in self._deferred_ids
            and len(self._float_queue) < 12
        ):
            cand = flowables[0]
            h_f = self._true_height(cand, self.canv, frame._aW, frame._aH)
            avail_y = frame._y - frame._y1
            if h_f <= avail_y + 1.0:
                break
            can_fill = False
            for nxt in flowables[1:]:
                if isinstance(nxt, ActionFlowable):
                    break
                if not getattr(nxt, "_is_float", False):
                    can_fill = True
                    break
                nh = self._true_height(nxt, self.canv, frame._aW, frame._aH)
                if nh <= avail_y + 1.0:
                    can_fill = True
                    break
            if not can_fill:
                break
            self._deferred_ids.add(id(cand))
            self._float_queue.append(flowables.pop(0))


def build_paper():
    exp1 = json.loads((RES_DIR / "exp1_observer_and_physics.json").read_text())
    exp2 = json.loads((RES_DIR / "exp2_leakfree_ae330_ml.json").read_text())
    exp3 = json.loads((RES_DIR / "exp3_real_ngafid_and_liuice.json").read_text())
    figs = _rasterize_figs()

    w, h = letter
    lm, rm, tm, bm = 0.60 * inch, 0.60 * inch, 0.56 * inch, 0.54 * inch
    col_gap = 0.24 * inch
    usable_w = w - lm - rm
    col_w = (usable_w - col_gap) / 2.0
    usable_h = h - tm - bm

    # Styles aligned to IEEEtran two-column proportions (9.6pt Times body)
    s_title = ParagraphStyle("title", fontName="Times-Bold", fontSize=18.0, leading=21.0, alignment=TA_CENTER, textColor=DARK, spaceAfter=8)
    s_auth_col = ParagraphStyle("auth_col", fontName="Times-Roman", fontSize=7.9, leading=9.7, alignment=TA_CENTER, textColor=DARK)

    s_sec = ParagraphStyle("sec", fontName="Times-Bold", fontSize=9.8, leading=11.8, alignment=TA_CENTER, textColor=NAVY, spaceBefore=8, spaceAfter=3.5, keepWithNext=True)
    s_sub = ParagraphStyle("sub", fontName="Times-Italic", fontSize=9.4, leading=11.3, alignment=TA_LEFT, textColor=NAVY, spaceBefore=5.5, spaceAfter=2.2, keepWithNext=True)
    s_body = ParagraphStyle("body", fontName="Times-Roman", fontSize=9.35, leading=11.2, alignment=TA_JUSTIFY, textColor=DARK, spaceAfter=4.0)
    s_bul = ParagraphStyle("bul", fontName="Times-Roman", fontSize=9.2, leading=11.0, alignment=TA_JUSTIFY, textColor=DARK, leftIndent=11, firstLineIndent=-8, spaceAfter=3.4)
    s_cap = ParagraphStyle("cap", fontName="Times-Roman", fontSize=7.9, leading=9.3, alignment=TA_CENTER, textColor=MUTED, spaceBefore=2.0, spaceAfter=4.5)
    s_tcap = ParagraphStyle("tcap", fontName="Times-Roman", fontSize=7.9, leading=9.3, alignment=TA_CENTER, textColor=DARK, spaceBefore=4.5, spaceAfter=2.0)
    s_eq = ParagraphStyle("eq", fontName="Times-Italic", fontSize=8.8, leading=10.6, alignment=TA_CENTER, textColor=DARK)
    s_eqn = ParagraphStyle("eqn", fontName="Times-Roman", fontSize=8.6, leading=10.6, alignment=TA_RIGHT, textColor=DARK)
    s_calc = ParagraphStyle("calc", fontName="Times-Roman", fontSize=8.5, leading=10.2, alignment=TA_JUSTIFY, textColor=DARK)
    s_tbl_h = ParagraphStyle("tbl_h", fontName="Times-Bold", fontSize=6.85, leading=8.0, alignment=TA_LEFT, textColor=DARK)
    s_tbl_c = ParagraphStyle("tbl_c", fontName="Times-Roman", fontSize=6.75, leading=7.9, alignment=TA_LEFT, textColor=DARK)
    s_bib = ParagraphStyle("bib", fontName="Times-Roman", fontSize=7.8, leading=8.9, alignment=TA_JUSTIFY, textColor=DARK, leftIndent=14, firstLineIndent=-14, spaceAfter=1.8)

    def eq_row(expr_html: str, num: int):
        t = Table(
            [["", Paragraph(expr_html, s_eq), Paragraph(f"({num})", s_eqn)]],
            colWidths=[0.20 * inch, col_w - 0.52 * inch, 0.32 * inch],
        )
        t.setStyle(TableStyle([
            ("TOPPADDING", (0, 0), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return t

    def worked_box(title_txt: str, body_html: str):
        p = Paragraph(f"<font color='#0B3C5D'><b><i>{title_txt}</i></b></font> {body_html}", ParagraphStyle(
            "calc_inl", fontName="Times-Roman", fontSize=8.9, leading=10.8, alignment=TA_JUSTIFY,
            textColor=DARK, leftIndent=6, rightIndent=3, spaceBefore=2.5, spaceAfter=4.0,
        ))
        return [p]

    def ieee_table(caption_str: str, headers: List[str], rows: List[List[str]], widths: List[float], bold_rows: Tuple[int, ...] = ()):
        data = [[Paragraph(f"<b>{h_txt}</b>", s_tbl_h) for h_txt in headers]]
        for r_i, r in enumerate(rows):
            is_b = r_i in bold_rows
            data.append([Paragraph(f"<b>{c}</b>" if is_b else c, s_tbl_c) for c in r])
        tbl = Table(data, colWidths=widths, repeatRows=1)
        tbl.setStyle(TableStyle([
            ("LINEABOVE", (0, 0), (-1, 0), 1.1, DARK),
            ("LINEBELOW", (0, 0), (-1, 0), 0.7, DARK),
            ("LINEBELOW", (0, -1), (-1, -1), 1.1, DARK),
            ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
            ("TOPPADDING", (0, 0), (-1, -1), 1.8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.8),
            ("LEFTPADDING", (0, 0), (-1, -1), 3.0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3.0),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        kt = KeepTogether([Paragraph(caption_str, s_tcap), tbl, Spacer(1, 5)])
        kt._is_float = True
        return kt

    def fig_block(stem: str, caption_str: str, img_h_in: float):
        im = Image(str(figs[stem]), width=col_w - 0.04 * inch, height=img_h_in * inch, kind="proportional")
        kt = KeepTogether([Spacer(1, 3), im, Paragraph(caption_str, s_cap)])
        kt._is_float = True
        return kt

    # Measure Title + 4-Column Horizontal IEEE Author Row height dynamically (zero dead gap!)
    p_title = Paragraph("Physics-Informed Digital Twin, Availability-Gated Thermal Observer, and Calibrated Evidential Fault Diagnosis for Aero-Piston UAV Propulsion", s_title)
    auth_cells = [
        Paragraph(
            "<font size='9.4'>Nishant Prajapati</font><br/>"
            "<i>B.Tech. Computer Science and Engineering (AI and ML)<br/>"
            "Lovely Professional University</i><br/>Phagwara, India<br/>"
            "<font size='7.8'>nishantprajapati875@gmail.com</font>",
            s_auth_col,
        ),
        Paragraph(
            "<font size='9.4'>Aman Choudhary</font><br/>"
            "<i>B.Tech. Computer Science and Engineering (AI and ML)<br/>"
            "Lovely Professional University</i><br/>Phagwara, India<br/>"
            "<font size='7.8'>amanchoudhary2801@gmail.com</font>",
            s_auth_col,
        ),
        Paragraph(
            "<font size='9.4'>Saket Kumar Jha</font><br/>"
            "<i>B.Tech. Computer Science and Engineering (AI and ML)<br/>"
            "Lovely Professional University</i><br/>Phagwara, India<br/>"
            "<font size='7.8'>saketkumar89153@gmail.com</font>",
            s_auth_col,
        ),
        Paragraph(
            "<font size='9.4'>Dr. Vidhi Sood</font><br/>"
            "<i>Associate Professor<br/>"
            "School of Computing and AI<br/>"
            "Lovely Professional University</i><br/>Phagwara, India<br/>"
            "<font size='7.8'>vidhi.sood88@gmail.com</font>",
            s_auth_col,
        ),
    ]
    auth_tbl = Table([auth_cells], colWidths=[usable_w / 4.0] * 4)
    auth_tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 2.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2.5),
    ]))

    header_flow = [p_title, auth_tbl]
    measured_hdr_h = sum(f.wrap(usable_w, 4 * inch)[1] for f in header_flow) + 14.0
    p1_top_h = measured_hdr_h
    p1_bot_h = usable_h - p1_top_h - 0.04 * inch

    p1_frames = [
        Frame(lm, h - tm - p1_top_h, usable_w, p1_top_h, topPadding=0, bottomPadding=0, leftPadding=0, rightPadding=0, id="p1_hdr"),
        Frame(lm, bm, col_w, p1_bot_h, topPadding=0, bottomPadding=0, leftPadding=0, rightPadding=0, id="p1_c1"),
        Frame(lm + col_w + col_gap, bm, col_w, p1_bot_h, topPadding=0, bottomPadding=0, leftPadding=0, rightPadding=0, id="p1_c2"),
    ]
    two_col_frames = [
        Frame(lm, bm, col_w, usable_h, topPadding=0, bottomPadding=0, leftPadding=0, rightPadding=0, id="c1"),
        Frame(lm + col_w + col_gap, bm, col_w, usable_h, topPadding=0, bottomPadding=0, leftPadding=0, rightPadding=0, id="c2"),
    ]

    doc = FloatIEEEDocTemplate(
        str(OUT_PDF),
        pagesize=letter,
        pageTemplates=[
            PageTemplate(id="FirstPage", frames=p1_frames, onPage=_page_num_only),
            PageTemplate(id="TwoCol", frames=two_col_frames, onPage=_page_num_only),
        ],
    )

    story: List = []
    story.extend(header_flow)
    story.append(NextPageTemplate("TwoCol"))
    story.append(FrameBreak())

    # Abstract & Index Terms
    story.append(Paragraph(
        "<b><i>Abstract</i>—Medium-altitude long-endurance unmanned aerial vehicles powered by four-stroke compression-ignition aero-piston engines, such as the Austro Engine E4P/AE330, require real-time fault diagnostics resilient to dynamic thermal maneuvers, absent cockpit sensors, and heterogeneous training archives. Existing diagnostic pipelines experience three recurring failure modes: steady-state algebraic surrogates trigger false alarms during climb and descent thermal transients; pooling diverse bench and fleet datasets induces missingness-mask collapse when manifold absolute pressure (MAP) or liquid coolant probes are absent; and retaining ground-truth target columns or pre-onset flight labels leaks future fault status. This study investigates and extends SPECTAR, explicitly separating its active FastAPI/WebSocket execution loop from standalone offline ODE solvers, supervised pipelines, and validated observer upgrades. Across 35 randomized dynamic AE330 trajectories perturbed by ±6% observer structural-conductance mismatch, an availability-gated 3-node discrete Extended Kalman Filter (EKF) with Huber innovation gating (γ = 1.8) and Joseph covariance preservation cuts nominal false alarms from 79.96% (calibrated algebraic surrogate) and 100.0% (uncalibrated cross-module surrogate) down to 0.00%, attaining 0.9350 all-fault ROC-AUC (0.9447 PR-AUC) at 99.10 µs/step and detecting coolant leaks 25.8 s ahead of certified limits even under masked MAP and coolant telemetry (0.8791 ROC-AUC). Across 56 strictly leak-free trajectories (12,040 steps, zero ground-truth leakage, eliminating 43.01% pre-onset mislabeling), cumulative physical features lift 8-class HistGradientBoosting macro-F1 from 0.6885 to 0.7918, while out-of-fold isotonic calibration lowers expected calibration error (ECE) by 75.3% (0.1138 to 0.0281). Validation across 600 real FAA/UND NGAFID piston flights elevates maintenance detection over aircraft redlines (0.7378 vs. 0.5412 ROC-AUC), and zero-shot hardware transfer on LiU-ICE (FTP-75 to WLTP) delivers 0.7807–0.8608 ROC-AUC on physical intake leaks versus 0.2391–0.2868 raw Isolation Forest, alongside explicit empirical bounds on unseen sensor channels and thermostat masking.</b>",
        s_body,
    ))
    story.append(Paragraph(
        "<b><i>Index Terms</i>—Aero-piston UAV propulsion, Extended Kalman Filter, digital twin, domain firewall, NGAFID, LiU-ICE, Dempster–Shafer fusion, isotonic calibration.</b>",
        s_body,
    ))

    # I. INTRODUCTION
    story.append(Paragraph("I. INTRODUCTION", s_sec))
    story.append(Paragraph(
        "Reliable propulsion monitoring for long-endurance unmanned aircraft requires separating incipient mechanical degradation from routine flight-envelope maneuvers.",
        s_body,
    ))
    story.append(Paragraph(
        "Turbocharged four-stroke compression-ignition reciprocating engines equip medium-altitude long-endurance (MALE) unmanned aerial vehicles (UAVs) with favorable brake-specific fuel consumption, Jet A-1 logistic commonality, and sustained altitude power margin relative to carbureted air-cooled units or small turboprops. Under European Union Aviation Safety Agency (EASA) Type-Certificate Data Sheet (TCDS) No. E.200 Issue 12 [1], the Austro Engine E4P/AE330 operates inside narrow certified limits: 132 kW takeoff power at 3880 RPM (5-min limit), 126 kW maximum continuous power at 3720 RPM, 100 °C maximum coolant temperature, and 139 °C maximum lubrication oil temperature. Converting those static certification limits into continuous real-time anomaly detection and multi-fault isolation proves difficult once diagnostic software must handle dynamic flight profiles, differing sensor packages across airframes, and heterogeneous historical data sources.",
        s_body,
    ))
    story.append(Paragraph(
        "Three physical and statistical mechanisms degrade conventional aero-piston prognostics and health management (PHM) systems. First, zero-state algebraic mean-value engine models (MVEMs) predict expected cylinder-head, coolant, and oil temperatures directly from instantaneous throttle, ambient conditions, and shaft speed [2], [3]. Because aluminum cylinder assemblies, coolant jackets, and oil sumps hold substantial thermal capacitance, instantaneous temperatures lag commanded power transitions during steep climbs and rapid descents. Without differential heat-storage terms (C dT/dt), algebraic residuals grow largest during completely healthy power maneuvers, raising false alarm rates (FAR) to operationally unusable levels.",
        s_body,
    ))
    story.append(Paragraph(
        "Second, training data contamination occurs whenever distinct propulsion regimes are pooled without strict boundary governance. Real AE330 UAV logs rarely appear in public archives, whereas open databases originate from disparate mechanical domains: air-cooled spark-ignition general-aviation piston aircraft in NGAFID lacking boost manifold pressure and liquid coolant sensors [5]; fixed-wing electric UAV actuator and motor cutoffs in ALFA [7]; turbocharged automotive air-path dynamometer cycles in LiU-ICE [8]; automotive emissions testbeds in EngineFaultDB [9]; heavy marine diesel rigs [10]; bearing acoustic rigs [11]; and axial gas-turbine turbofans in NASA C-MAPSS [14]. Concatenating mismatched feature spaces via zero-imputation forces tree learners and anomaly detectors to separate dataset identities rather than mechanical faults.",
        s_body,
    ))
    story.append(Paragraph(
        "Third, target leakage and probability miscalibration obscure real predictive performance. Exporting oracle simulation ground-truth fields (*_gt) alongside noisy sensor measurements or back-propagating fault-flight labels onto healthy pre-onset flight segments artificially inflates validation scores offline while inducing constant nuisance alerts prior to fault onset. Equally, raw gradient-boosted confidence margins are frequently uncalibrated [22], [23], skewing downstream multi-source uncertainty fusion [18]–[20].",
        s_body,
    ))
    story.append(Paragraph(
        "This paper audits and strengthens <b>SPECTAR</b>, an integrated aero-piston propulsion digital twin and Ground Control Station (GCS) diagnostic suite. To maintain clear accountability between deployed software and research prototypes, our evaluation traces three distinct execution tiers: (a) SPECTAR's active FastAPI/WebSocket/SQLite runtime pipeline, (b) standalone offline ODE, machine-learning, and evidential fusion packages stored inside the workspace, and (c) newly derived control-loop observers and leak-free cross-dataset protocols tested in this work. Our primary engineering contributions are:",
        s_body,
    ))
    for item in [
        "1) <i>Tri-State Sensor Provenance and Domain Quarantine Firewall:</i> Formalizes strict boundary isolation blocking incompatible jet-turbine C-MAPSS proxies, auditing Imperial-to-SI transformations (catching Celsius OAT representation in NGAFID), classifying absent MAP/coolant sensors under an explicit CALIBRATED_AE330 / PROVISIONAL_GA_REF / UNAVAILABLE contract, and governing operator queries via a dual-constraint safety-gated voice state machine ('Friday').",
        "2) <i>Availability-Gated Closed-Loop 3-Node Thermal EKF Observer:</i> Derives a Heun-integrated discrete EKF over [T_cht, T_cool, T_oil]^T equipped with observation-matrix masking (H_t, R_t), Huber gain damping (gamma = 1.8) against fault energy absorption, and Joseph covariance stabilization. Under ±6% structural-conductance plant mismatch across 35 dynamic flights, the observer lowers nominal false alarms from 79.96%–100.0% to 0.00%, attaining 0.9350 all-fault ROC-AUC (Full) and 0.8791 (Sparse without coolant/MAP) at 99.10 µs/step.",
        "3) <i>Forensic Parquet Audit, Leak-Free 8-Class ML, Out-of-Fold Calibration, and Conflict Analysis:</i> Documents 46 leaked *_gt oracle columns, 24.62% pre-onset contamination, and 233/267 pooled NaN columns in legacy repository artifacts; quantifies 5-step causal feature ablation (Macro-F1: 0.6885 to 0.7918), 75.3% ECE reduction via out-of-fold isotonic calibration (0.1138 to 0.0281), Dempster–Shafer conflict gating (K=0.6973), and an explicit negative result demonstrating failure of unseen-channel supervised disambiguation (0.2905–0.4555 AUC).",
        "4) <i>External Multi-Corpus Physical Validation:</i> Evaluates 600 real FAA/UND NGAFID piston flights (0.7378 ROC-AUC vs. 0.5412 POH redlines) and real LiU-ICE hardware drive-cycle transfer (FTP-75 to WLTP: 0.7807–0.8608 ROC-AUC on unseen 4 mm and 6 mm manifold leaks vs. 0.2391–0.2868 raw Isolation Forest).",
    ]:
        story.append(Paragraph(item, s_bul))

    # II. RELATED WORK
    story.append(Paragraph("II. BACKGROUND AND RELATED PROPULSION DIAGNOSTIC SYSTEMS", s_sec))
    story.append(Paragraph(
        "Reciprocating aviation fault detection and isolation spans physics-based observers, cross-domain fleet learning, probability calibration, and evidential sensor fusion.",
        s_body,
    ))
    story.append(Paragraph("A. Physics-Based Observers and Component Modeling", s_sub))
    story.append(Paragraph(
        "Mean-value engine modeling couples compressor boost thermodynamics, cylinder volumetric efficiency, combustion enthalpy, and Millington–Hartles ring/bearing friction [2]–[4].",
        s_body,
    ))
    story.append(Paragraph(
        "Detailed fluid-mechanical subsystem modeling has also demonstrated value across flight fuel-delivery hardware: Hang et al. [15] formulated AMESim transient chamber equations with constant-pressure velocity damping for high-flow aero-engine metering valves, while Zhou et al. [16] derived analytical Laplace transfer models connecting centrifugal flyweight dynamics, pendulum-valve pressure sensitivity, and inlet-temperature cam linkages to fuel regulator chamber pressure oscillations during factory open-loop tests.",
        s_body,
    ))
    story.append(Paragraph(
        "In the UAV compression-ignition community, the open-source RQ-4 Dragonfly monitor [24] targets the AE330 directly via a Rust/React stack implementing a continuous Unscented Kalman Filter (UKF) across ten engine health states, cumulative sum (CUSUM) sequential tests, and a nine-fault signature matrix over DroneCAN v0 telemetry. While closely aligned in engine class, RQ-4 Dragonfly assumes complete AE330 CAN probe availability and lacks missing-coolant matrix masking, real-fleet NGAFID validation, and domain firewall controls separating incompatible proxy datasets.",
        s_body,
    ))

    story.append(Paragraph("B. Domain Shift Benchmarks, Calibration, and Evidential Fusion", s_sub))
    story.append(Paragraph(
        "Cross-domain engine diagnostics suffers sharp distributional shifts when training benches differ from operational profiles. Jung et al. [8] exposed drive-cycle shift in turbocharged engines using LiU-ICE (contrasting urban FTP-75 cycles against highway WLTP maneuvers under physical air leaks and gain drifts), while Shen et al. [12], [13] quantified vibration domain divergence on piston aero test rigs and introduced generative augmentation under severe class imbalance. In general aviation, Yang et al. [5], [6] mined raw time-series patterns from NGAFID maintenance records without coupled thermal differential observers. Table I contrasts SPECTAR against these established baselines.",
        s_body,
    ))

    story.append(ieee_table(
        "TABLE I. Scholarly Comparison Against Closely Related Propulsion FDI Frameworks",
        ["Study / System", "Propulsion Domain", "Physics & ML Method", "Identified Limitation / Gap"],
        [
            ["RQ-4 Dragonfly [24]", "AE330 UAV (Sim)", "Joint UKF + 10 params + CUSUM", "Assumes intact DroneCAN bus; no real fleet or sparse fallback"],
            ["Yang et al. [5], [6]", "GA Piston (NGAFID)", "Conv-Transformers on raw logs", "Uncalibrated logits; omits thermal ODE state observers"],
            ["Jung et al. [8]", "Turbo SI/ICE (LiU-ICE)", "Air-path MVEM + parity eqs.", "Dyno air-path focus; lacks CHT/Coolant/Oil nodes"],
            ["Shen et al. [12], [13]", "Piston Aero Rigs", "MMD distance + generative GAN", "Requires high-rate accelerometers absent in GA telemetry"],
            ["Hang [15] / Zhou [16]", "Aero Valve / Regulator", "Hydraulic ODE & Laplace TFs", "Single-component rig study; not multi-fault engine twin"],
            ["SPECTAR (This Study)", "AE330 + NGAFID + LiU", "Masked 3-Node EKF + HGB/Iso + DS", "Zero field AE330 flights on disk; EKF pending online wiring"],
        ],
        [0.95 * inch, 0.80 * inch, 0.85 * inch, 0.91 * inch],
        bold_rows=(5,),
    ))

    # III. ARCHITECTURE
    story.append(Paragraph("III. SYSTEM ARCHITECTURE, DOMAIN FIREWALL, AND COCKPIT GOVERNANCE", s_sec))
    story.append(Paragraph(
        "Source-level verification across backend/, telemetry/, physics/, diagnostics/, ml/, mission_reliability/, voice_assistant/, and frontend/ confirms an asymmetric architectural boundary (Fig. 1). Explicitly documenting what executes synchronously during live telemetry replay versus what executes only inside offline modules ensures complete scientific fidelity.",
        s_body,
    ))
    story.append(fig_block("fig1_architecture", "Fig. 1. Implemented SPECTAR execution stack separating the synchronous live FastAPI/WebSocket/SQLite path (top solid border) from standalone offline ODE, leak-free ML, and Dempster–Shafer modules (bottom dashed border).", 3.05))

    story.append(Paragraph("A. Online Playback Pipeline vs. Offline Subsystems", s_sub))
    story.append(Paragraph(
        "On initialization, FastAPI creates a singleton FlightStreamOrchestrator linked to a 17-table SQLite database and React 19 / Vite GCS interface.",
        s_body,
    ))
    story.append(Paragraph(
        "Whenever an operator selects a catalog flight or streams hardware packets over POST /api/v1/flights/hardware/ingest, the orchestrator atomically clears prior sliding windows, persistence counters, and fuel integrals to guarantee zero state bleed across airframes. Inside each WebSocket tick, live execution comprises: (1) strict SI unit normalization (temperature Celsius, bar pressure, L/h fuel rate, m/s airspeed, RPM); (2) steady-state ExpectedBehaviourModel lookup; (3) deterministic 3-frame persistence transitions (NORMAL to SUSPECT to CONFIRMED, resetting immediately on single healthy frames due to missing asymmetric hysteresis); (4) factorized Engine Health Index (EHI) computation; (5) provisional climb power-margin and range estimates; and (6) optional advisory inference using the cached IsolationForest artifact.",
        s_body,
    ))
    story.append(Paragraph(
        "Three major analytical packages reside outside the live WebSocket playback tick as standalone offline modules verified independently via automated tests: (i) the coupled RK4 ODE DigitalTwinCore (physics/digital_twin/twin_core.py); (ii) the multi-algorithm supervised classifiers and quarantined C-MAPSS RUL pipeline (ml/); and (iii) the evidential DecisionFusionEngine (diagnostics/fusion/) implementing Dempster–Shafer, Weighted Bayesian, and Consensus Hybrid strategies.",
        s_body,
    ))

    story.append(Paragraph("B. Tri-State Provenance Contract and EASA TCDS Parameter Audit", s_sub))
    story.append(Paragraph(
        "To eliminate silent zero-padding hazards across dissimilar powerplants, SPECTAR classifies channel availability explicitly at frame ingestion:",
        s_body,
    ))
    for t_item in [
        "• <b>CALIBRATED_AE330:</b> Active when full turbocharged diesel channels (coolant, boost MAP, 4-cylinder CHT/EGT, oil temperature/pressure, fuel flow, RPM) are present.",
        "• <b>PROVISIONAL_GA_REF:</b> Assigned to general-aviation fleets (NGAFID) lacking MAP, liquid coolant, and vibration transducers; missing channels remain strictly flagged UNAVAILABLE, locking provisional banners on GCS risk cards.",
        "• <b>QUARANTINED / UNAVAILABLE:</b> Assigned to ALFA electric propulsion runs (zero internal combustion states) and NASA C-MAPSS turbofan trajectories, blocking cross-domain inference.",
    ]:
        story.append(Paragraph(t_item, s_bul))

    story.append(Paragraph(
        "Auditing repository configuration artifacts against EASA TCDS E.200 Issue 12 (dated 30 June 2020) [1] exposed two concrete parameter discrepancies listed in Table II. First, physics/engine/engine_parameters.py and configs/reference_engine.yaml mix Austro E4 thermal limits (105 °C coolant, 140 °C oil) and continuous RPM (3880 RPM) alongside E4P 132 kW takeoff power, whereas digital_twin/simulation/reference_engine.py accurately implements TCDS Issue 12 E4P limits (100 °C coolant, 139 °C oil, 3720 RPM continuous rating note). Second, lumped thermal capacitances in EngineParameters (45/60/35 kJ/K) differ from ReferenceEngineAE330 (16.2/28.5/12.0 kJ/K), while algebraic ExpectedBehaviourModel expects 5.20 bar nominal oil pressure versus 1.66 bar settled inside LubricationModel—explaining uncalibrated cross-module divergence.",
        s_body,
    ))

    story.append(ieee_table(
        "TABLE II. Parameter Reconciliation Across EASA TCDS E.200 Issue 12 and SPECTAR Modules",
        ["Specification", "EASA E.200 (Iss. 12) [1]", "physics/ EngineParams", "digital_twin/ AE330"],
        [
            ["Takeoff Power / RPM", "132 kW / 3880 RPM", "132 kW / 3880", "132 kW / 3880"],
            ["Max Cont. Power / RPM", "126 kW / 3720 RPM", "126 kW / 3880", "126 kW / 3880"],
            ["Bore / Stroke / Disp.", "83 / 92 mm / 1.991 L", "83 / 92 / 1.991 L", "83 / 92 / 1.991 L"],
            ["Max Coolant Temp.", "100.0 °C (E4P)", "105.0 °C (E4 Mix)", "100.0 °C (Matched)"],
            ["Max Oil Temp.", "139.0 °C (E4P)", "140.0 °C (E4 Mix)", "139.0 °C (Matched)"],
            ["Oil Press (Idle/Norm/Max)", "0.9 / 2.5 / 6.5 bar", "0.9 / 2.5 / 6.5 bar", "1.0 / 2.5 / 6.5 bar"],
            ["Thermal Cap. C (CHT/Cool/Oil)", "Not Specified", "45.0 / 60.0 / 35.0 kJ/K", "16.2 / 28.5 / 12.0 kJ/K"],
            ["Fuel Density (Jet A-1)", "ASTM D1655", "840 kg/m³ ref", "800 kg/m³ ref"],
        ],
        [0.95 * inch, 0.85 * inch, 0.86 * inch, 0.85 * inch],
    ))

    story.append(Paragraph("C. Safety-Gated Cockpit Voice Assistant ('Friday')", s_sub))
    story.append(Paragraph(
        "The cockpit assistant module (voice_assistant/) enforces dual architectural guards around speech automation: (1) any telemetry view switch or diagnostic confirmation action requires wake-word activation plus spoken verification ('confirm' or 'yes') within an expiring 15-second guard timer; and (2) an invariant execution whitelist prohibits voice routines from muting active redlines or transmitting fuel/throttle actuator commands.",
        s_body,
    ))

    story.append(Paragraph("D. SQLite Persistence Schema, WebSocket Replay, and Runtime Latency", s_sub))
    story.append(Paragraph(
        "Flight telemetry logs, configuration history, diagnostic hypotheses, and audit events persist locally inside data/spectar.db (4.30 MB across 17 SQLite WAL tables initialized under PRAGMA journal_mode=WAL and synchronous=NORMAL), while active streaming retains a bounded 180-frame circular memory buffer.",
        s_body,
    ))
    story.append(Paragraph(
        "During replay across catalog or live hardware packets, FlightStreamOrchestrator anchors simulation time to a monotonic time.perf_counter clock, compresses idle gaps exceeding 2.0 s to avoid dashboard stalls, and throttles WebSocket frame pushes at a 45 ms cap (~22.2 Hz). Table III reports single-step CPU latency measured across all synchronous and offline subsystems on Apple Silicon (Darwin arm64).",
        s_body,
    ))
    story.append(ieee_table(
        "TABLE III. Verified Single-Step CPU Execution Latency Across SPECTAR Modules",
        ["Subsystem / Routine", "Latency (µs)", "Throughput (Hz)", "Execution Scope"],
        [
            ["DecisionFusionEngine.fuse", "2.85", "350,411", "Offline (DS Fusion)"],
            ["ExpectedBehaviourModel", "3.63", "275,595", "Live WebSocket Loop"],
            ["HistGradientBoosting (58 ft.)", "25.59", "39,078", "Offline / Batch Eval"],
            ["3-Node Thermal EKF (5 sub.)", "99.10", "10,091", "Proposed Control Loop"],
            ["Cal. Alg MVEM (Deg-2)", "485.33", "2,060", "Comparator Baseline"],
            ["DigitalTwinCore (RK4 ODE)", "1,095.22", "913", "Offline ODE Engine"],
            ["FlightStreamOrchestrator.step", "1,832.84", "545.6", "End-to-End Live Tick"],
        ],
        [1.32 * inch, 0.50 * inch, 0.64 * inch, 1.05 * inch],
        bold_rows=(3,),
    ))

    story.append(Paragraph("E. Mission Reliability, Power-Margin Derating, and Fuel-Endurance Gating", s_sub))
    story.append(Paragraph(
        "Operational safety in mission_reliability/ and diagnostics/temporal/ ties propulsion health directly to flight-envelope feasibility through three deterministic safeguards:",
        s_body,
    ))
    for mr_pt in [
        "• <i>Dual-Condition Persistence Filtering:</i> PersistenceMonitor triggers alerts only when both sample count (n >= 3) and dwell duration (>= 1.5 s) satisfy sustained deviation, clearing immediately on nominal recovery.",
        "• <i>Altitude & Thermal Power Margin:</i> PowerMarginCalculator scales the 126.0 kW AE330 maximum continuous baseline by fault derating, altitude lapse above 3000 m (-8% per 1000 m, floor 0.40), and super-ISA heating (-1% per 5 °C, floor 0.85), explicitly returning UNAVAILABLE whenever inputs are absent.",
        "• <i>Fuel-Reserve-Guarded Endurance:</i> EnduranceEstimator deducts mandatory landing reserves (20.0 L default audit margin; 15.0 L mission helper) before computing remaining endurance hours, keeping fuel capacity flagged UNAVAILABLE if tank capacity is unconfigured.",
    ]:
        story.append(Paragraph(mr_pt, s_bul))

    story.append(Paragraph("F. Alert Severity Escalation, Bistable Hysteresis, and Idempotent Voice API", s_sub))
    story.append(Paragraph(
        "Risk triage inside diagnostics/alerts/severity_engine.py and diagnostics/temporal/hysteresis.py complements the synchronous WebSocket pipeline across three verified boundaries:",
        s_body,
    ))
    for sev_pt in [
        "• <i>Velocity-Scaled Severity Hierarchy:</i> SeverityEngine maps hypotheses onto five levels (INFO, ADVISORY, CAUTION, WARNING, EMERGENCY), downgrading unconfirmed SUSPECTED states to ADVISORY/INFO to suppress nuisance spikes, locking EMERGENCY immediately once active, and escalating by one tier whenever EHI falls faster than -5.0 pts/min.",
        "• <i>Schmitt-Trigger Hysteresis Ratio:</i> Offline HysteresisFilter eliminates boundary flicker using a 0.85 clearing ratio: upper alarms trip at v >= theta_hi and clear below 0.85·theta_hi, whereas low-pressure trips fire at v <= theta_lo and clear above theta_lo / 0.85.",
        "• <i>Idempotent Voice Co-Pilot Gateway:</i> FastAPI routes /voice/query, /voice/confirm, and /voice/cancel enforce request_id idempotency tokens, bind ClientAppContext UI state, and broadcast immediate WebSocket resynchronization strictly on Class-2 flight-switch actions.",
    ]:
        story.append(Paragraph(sev_pt, s_bul))

    # IV. MATHEMATICAL FORMULATION & WORKED CALCULATIONS
    story.append(Paragraph("IV. MATHEMATICAL MODELING AND WORKED VERIFICATION", s_sec))
    story.append(Paragraph(
        "This section formulates coupled gas-path, mechanical, hydraulic, three-node thermal, Kalman filtering, calibration, evidential fusion, and mission-margin equations paired with exact numerical verifications.",
        s_body,
    ))
    story.append(Paragraph("A. Atmospheric Lapse, Intake Speed-Density, and Air-Path Invariance", s_sub))
    story.append(Paragraph(
        "Tropospheric ambient states vary with altitude h and non-standard thermal deviation dISA under ideal gas air constant R_a = 287.05 J/(kg·K), lapse rate L = 0.0065 K/m, g_0 = 9.80665 m/s², and sea-level reference T_0 = 288.15 K, p_0 = 101,325 Pa:",
        s_body,
    ))
    story.append(eq_row("T_amb(h) = T_0 - L·h + dISA,    rho_a(h) = p_amb(h) / (R_a · T_amb(h))", 1))
    story.append(eq_row("m_dot_sd = [ p_im · V_d · (N / 120) ] / (R_a · T_im)", 2))
    story.append(eq_row("m_dot_a = eta_v(N, p_im) · m_dot_sd - m_dot_leak(d_iml)", 3))
    story.append(eq_row("eta_v_eff = m_dot_a_meas / m_dot_sd,    r_MAF = (m_dot_a_meas - f_SD) / max(0.003, |f_SD|)", 4))

    story.extend(worked_box(
        "Worked Calculation 1 (Takeoff Induction & Cross-Cycle VE Invariance):",
        "Substituting AE330 displacement V_d = 0.001991 m³, N = 3880 RPM, p_im = 2.85 bar (285,000 Pa), and T_im = 325 K into (2) yields ideal flow m_dot_sd = (285,000 × 0.001991 × 32.333) / (287.05 × 325) = 18,342.4 / 93,291.25 = 0.1966 kg/s. With volumetric efficiency eta_v = 0.94, cylinder intake airflow equals m_dot_a = 0.1848 kg/s. Applying (4) on physical LiU-ICE hardware (V_d = 0.0020 m³) verifies cycle-to-cycle invariance: nominal eta_v_eff averages 0.603 ± 0.066 on urban FTP-75 (max p_ic = 113.7 kPa) and 0.610 ± 0.092 on highway WLTP (max p_ic = 165.5 kPa) despite a +50% boost increase."
    ))

    story.append(Paragraph("B. Mechanical Friction, Vogel Oil Hydraulics, Fuel Power, and Shaft Torque", s_sub))
    story.append(Paragraph(
        "Following Millington and Hartles [4], friction mean effective pressure (FMEP, bar) depends on sump oil temperature, mean piston speed S_p = 2·L_s·N/60 (stroke L_s = 0.092 m), and compression ratio r_c = 18.0, driving oil viscosity via the Vogel equation and Poiseuille gallery pressure:",
        s_body,
    ))
    story.append(eq_row("FMEP = c_0[1 + max(0, (90 - T_oil,C)/45)] + c_1·S_p + c_2·S_p² + c_3·p_im·r_c^1.34", 5))
    story.append(eq_row("T_fric = V_d · (FMEP + PMEP) · 10^5 / (4·pi),    P_fric = T_fric · (2·pi·N / 60)", 6))
    story.append(eq_row("mu(T_oil,K) = clip( A_v · exp( B_v / (T_oil,K - C_v) ), 0.003, 0.800 )", 7))
    story.append(eq_row("p_gal = min( p_crack + 0.15·ln(1 + dP_+),  R_b · mu · q_pump · (1 - d_oil) )", 8))
    story.append(eq_row("m_dot_f = (V_dot_f / 3.6e6) · rho_f(T_f),    Q_dot_fuel = m_dot_f · LHV", 9))
    story.append(eq_row("(d omega)/(dt) = [ T_ind(m_dot_f, lambda) - T_fric - T_prop(omega) ] / (J_crk + J_prp / i_gb²)", 10))
    story.append(Paragraph(
        "Here A_v = 1.8e-4 Pa·s, B_v = 850 K, C_v = 180 K, bearing resistance R_b = 4.5e10 m^-3, relief cracking ceiling p_crack = 6.2 bar, Jet A-1 lower heating value LHV = 43.1 MJ/kg, and gearbox reduction ratio i_gb = 1.69.",
        s_body,
    ))

    story.append(Paragraph("C. Coupled Three-Node Thermal ODEs and First-Law Control Volume Closure", s_sub))
    story.append(Paragraph(
        "Thermal evolution across cylinder head, liquid coolant, and engine oil states inside ThermalModel is represented by the lumped equivalent circuit in Fig. 2:",
        s_body,
    ))
    story.append(fig_block("fig2_thermal_network_schematic", "Fig. 2. Coupled three-node lumped-capacitance thermal network connecting combustion heat transfer, metal-to-jacket conduction, thermostat-regulated radiator convection, and oil-sump cooling.", 2.25))

    story.append(eq_row("Q_dot_ch = k_c · clip(P_b / 132, 0.1, 1.1) · max(0, T_egt - T_cht)", 11))
    story.append(eq_row("Q_dot_hc = k_hc · (1 - d_leak) · (T_cht - T_cool)", 12))
    story.append(eq_row("phi_th(T_cool) = clip( (T_cool - 348.15) / 10.0,  0.05,  1.0 )", 13))
    story.append(eq_row("Q_dot_rad = phi_th · eta_rad · (1 - d_foul) · (rho_a · A_rad · v_ram) · c_p,a · (T_cool - T_amb)", 14))
    story.append(eq_row("C_cht·dT_cht/dt = Q_dot_ch - Q_dot_hc,   C_cool(1-d_lk)·dT_cool/dt = Q_dot_hc - Q_dot_rad,   C_oil·dT_oil/dt = k_fo·P_fric - k_oc(T_oil - T_cool)", 15))
    story.append(eq_row("eps_1st = | Q_dot_fuel - (P_b + Q_dot_rad + Q_dot_block + Q_dot_exh + sum C_j·dT_j/dt) | / Q_dot_fuel × 100%", 16))

    story.extend(worked_box(
        "Worked Calculation 2 (Audit Proof of Part-Load First-Law Discrepancy in DigitalTwinCore):",
        "Integrating DigitalTwinCore ODEs for 112.5 s at Cruise (75% throttle, 2000 m) yields N = 3084.0 RPM, fuel flow 26.38 L/h (Q_dot_fuel = 264.14 kW), brake power P_b = 72.30 kW, friction P_fric = 12.98 kW, radiator/block rejection 24.42 kW, fixed exhaust 0.35×Q_fuel = 92.45 kW, and thermal storage 43.43 kW. Direct substitution into (16) gives eps_1st = |264.14 - (72.30 + 24.42 + 92.45 + 43.43)| / 264.14 = 31.55 / 264.14 = 11.94% (exceeding the 10% conservation threshold). At full-load Takeoff (Q_fuel = 373.88 kW), indicated efficiency improves from 32.29% to 37.67%, shrinking eps_1st to 6.80% (25.42 kW). Legacy benchmark scripts masked this part-load deficit by passing hardcoded 132/115/78 kW constants rather than state derivatives."
    ))

    story.append(Paragraph(
        "<i>Differential Structural Comparison (ThermalNetworkModel vs. ThermalModel):</i> Two structurally distinct lumped thermal formulations inhabit the codebase. Inside offline physics/thermodynamics/thermal_model.py, combustion heat input enters cylinder head metal as a constant fraction (0.18 × Q_dot_fuel) paired with fuel-proportional oil heating (0.75·P_fric + 0.04·Q_dot_fuel) and block exterior convection 15·(T_cool - T_amb), whereas digital_twin/simulation/thermal_model.py scales combustion head heating with power fraction and exhaust gas enthalpy difference via (11). Reconciling structural capacitance mismatch confirms why cross-module observers fail uncalibrated while closed-loop EKF feedback absorbs ±6% to multi-fold parametric spread smoothly.",
        s_body,
    ))
    story.extend(worked_box(
        "Worked Calculation 5 (Cross-Module Thermal Heat-Split Divergence):",
        "Evaluating ThermalNetworkModel (physics/) against ThermalModel (digital_twin/simulation/) at the identical Cruise state (T_cht = 168.3 °C, T_cool = 87.6 °C, T_oil = 98.4 °C, T_amb = 2.0 °C, T_egt = 580.0 °C, Q_dot_fuel = 264.14 kW, P_b = 72.30 kW, V = 45 m/s) explains uncalibrated cross-module divergence: ThermalNetworkModel injects Q_comb = 0.18 × 264.14 = 47.55 kW against jacket conduction Q_hc = 850 × 80.7 = 68.60 kW into head capacity C_cht = 45.0 kJ/K (dT_cht/dt = -0.468 K/s), whereas ThermalModel computes Q_comb = 45·(72.30/132)·(580.0 - 168.3) = 10.15 kW against Q_hc = 280 × 80.7 = 22.60 kW into C_cht = 16.2 kJ/K (dT_cht/dt = -0.768 K/s). Feedback from active CHT/Oil sensors inside the EKF absorbs these model structural differences without false alarms."
    ))

    story.append(Paragraph("D. Availability-Gated Closed-Loop 3-Node Discrete Thermal EKF", s_sub))
    story.append(Paragraph(
        "To track transient temperature states across sparse and full telemetry suites without diverging under structural mismatch (±6%), we formulate a discrete observer over x_t = [T_cht,t, T_cool,t, T_oil,t]^T (Fig. 3). At 0.5 s cadence, two-stage Heun sub-stepping (n_sub = 5 steps of 0.1 s) integrates nominal derivatives (d_leak = d_foul = 0) and updates discrete transition Jacobian F_t:",
        s_body,
    ))
    story.append(fig_block("fig3_ekf_block_diagram", "Fig. 3. Signal-flow block diagram of the availability-gated closed-loop 3-node EKF showing dynamic probe row masking H_t(M_t), Huber gain limiting, and Joseph covariance stabilization.", 2.25))

    story.append(eq_row("x_pred = Phi_Heun(x_{t-1|t-1}, u_t, dt),    F_t = I_3 + dt · (df / dx)|_{x_{t-1|t-1}}", 17))
    story.append(eq_row("P_pred = F_t · P_{t-1|t-1} · F_t^T + Q · dt,    Q = diag(0.20, 0.08, 0.10) K²/s", 18))
    story.append(eq_row("nu_t = y_{t,M_t} - H_t · x_pred,    S_t = H_t · P_pred · H_t^T + R_t,    R_full = diag(1.20², 0.65², 0.85²)", 19))
    story.append(eq_row("z_{t,i} = nu_{t,i} / sqrt(S_{t,ii}),    g_{t,i} = min(1.0,  gamma / max(1e-6, |z_{t,i}|)),   gamma = 1.8", 20))
    story.append(eq_row("K_t = P_pred · H_t^T · S_t^{-1},    K_eff = K_t · diag(g_t)", 21))
    story.append(eq_row("x_{t|t} = x_pred + K_eff · nu_t", 22))
    story.append(eq_row("P_{t|t} = (I_3 - K_eff · H_t) · P_pred · (I_3 - K_eff · H_t)^T + K_eff · R_t · K_eff^T", 23))

    story.extend(worked_box(
        "Worked Calculation 3 (Sparse Coolant Masking & Huber Gain Bounding):",
        "Under SPARSE_NO_MAP_NO_COOLANT, active probe set M_t = {1, 3} removes row 2, giving 2×3 matrix H_t = [[1,0,0],[0,0,1]]. Suppose P_pred = [[3.2, 0.9, 0.2], [0.9, 2.8, 0.7], [0.2, 0.7, 2.4]]. Innovation covariance evaluates S_t = [[3.2 + 1.44, 0.2], [0.2, 2.4 + 0.7225]] = [[4.64, 0.2], [0.2, 3.1225]]. If unmeasured coolant loss causes CHT to drift +8.6 K above nominal prediction (nu_1 = +8.6 K, nu_3 = 0 K), standardized innovation z_1 = 8.6 / sqrt(4.64) = +3.99 crosses the 3.0-sigma alert threshold immediately without a coolant sensor. Huber gain scaling g_1 = min(1.0, 1.8 / 3.99) = 0.451 limits filter correction on CHT from +5.93 K down to +2.68 K, preserving fault visibility while updating unmeasured coolant state x_pred[1] cleanly via cross-covariance gain K_eff[1,0] = 0.451 × (0.9 / 4.64)."
    ))

    story.append(Paragraph("E. Health Indexing, Isotonic Calibration, and Evidential Conflict Combination", s_sub))
    story.append(Paragraph(
        "Engine Health Index (EHI) aggregates bounded penalties across four physical subsystems, while probabilistic classifiers are evaluated via Brier error and 10-bin Expected Calibration Error (ECE) [22] after out-of-fold nonparametric isotonic calibration. Standalone DecisionFusionEngine fuses atomic belief assignments over frame Theta = {F, ~F} via Dempster's rule, Yager's ignorance reallocation, and log-odds Bayesian updating:",
        s_body,
    ))
    story.append(eq_row("EHI_t = clip( 100 - sum_{m=1}^4 w_m · min(P_{m,max}, max(0, z_{m,t} - tau_0)),  0,  100 )", 24))
    story.append(eq_row("ECE = sum_{b=1}^{B} (|B_b| / n) · |acc(B_b) - conf(B_b)|,    BS = (1/n) · sum_i (p_hat_i - y_i)²", 25))
    story.append(eq_row("K = m_1(F)·m_2(~F) + m_1(~F)·m_2(F)", 26))
    story.append(eq_row("m_{1+2}(F) = [ m_1(F)m_2(F) + m_1(F)m_2(Theta) + m_2(F)m_1(Theta) ] / (1 - K)", 27))
    story.append(eq_row("logit(P_Bayes) = logit(pi_0) + sum_k w_k · ln[ p_k / (1 - p_k) ]", 28))

    story.extend(worked_box(
        "Worked Calculation 4 (Dempster–Shafer Conflict Suppression on EGT_3 Drift):",
        "Starting from prior m_0(F)=0.05, m_0(Theta)=0.95: (1) nominal physical check supports ~F with m_1(~F) = min(0.95, 0.86×0.90) = 0.774, yielding K_1 = 0.0387 and post-step [m(F), m(~F), m(Theta)] = [0.0118, 0.7647, 0.2235]; (2) sensor quality check negates with m_2(~F) = 0.80×0.85 = 0.680 (K_2 = 0.0080 -> [0.0038, 0.9225, 0.0737]); (3) an isolated EGT_3 classifier triggers SUPPORTING m_3(F) = 0.88×0.80 = 0.704. Conflict surges to K_3 = 0.9225×0.704 = 0.6494 (accumulated sum K = 0.6973), reducing final belief via (27) to P_DS(F) = (0.0038·0.704 + 0.0038·0.296 + 0.0737·0.704)/(1 - 0.6494) = 0.1560 instead of raising a false fault alert (whereas unanimous agreement outputs 0.9893)."
    ))

    story.append(Paragraph("F. Correlation-Discounted Weighting and Mission Margin Equations", s_sub))
    story.append(Paragraph(
        "To eliminate double-counting across coupled thermal probes inside CorrelationManager, evidence weights decay multiplicatively using Table XIII couplings.",
        s_body,
    ))
    story.append(Paragraph(
        "Mission climb and loiter feasibility concurrently tracks altitude and hot-day power derating:",
        s_body,
    ))
    story.append(eq_row("w_k^eff = w_k · clip( prod_{j&lt;k} (1 - 0.5·rho_{jk}),  0.40,  1.0 )", 29))
    story.append(eq_row("f_alt(h) = max(0.40,  1 - 0.08 · max(0, h - 3000) / 1000)", 30))
    story.append(eq_row("P_avail = 126.0 · (1 - d_p) · f_alt(h) · max(0.85,  1 - 0.01 · dT_+ / 5)", 31))
    story.append(eq_row("M_P,rel = (P_avail - P_req)/P_req × 100%,    E_rem = max(0, V_rem - V_res) / max(0.1, V_dot_f)", 32))
    story.append(ieee_table(
        "TABLE XIII. Evidential Correlation Discount Matrix & Mission Envelope Limits",
        ["Coupled Channel / Mission Rule", "Constant", "Operational Function / Safety Guard"],
        [
            ["(coolant_temp, oil_temp)", "rho = 0.35", "Prevents thermal heat-sink double counting"],
            ["(manifold_press, air_mass_flow)", "rho = 0.40", "Attenuates coupled speed-density basis"],
            ["(PHYSICS_RES, AI_CLASSIFIER)", "rho = 0.30", "Discounts shared physics residual features"],
            ["(AI_CLASSIFIER, AI_ANOMALY)", "rho = 0.45", "Bounds correlated tree-feature support"],
            ["Correlation Weight Floor", ">= 0.40", "Retains independent evidence contribution"],
            ["Altitude / Temp Derate Onset", "3000m / ISA", "-8%/km >3km; -1%/5K hot ISA excess"],
            ["Mandatory Fuel Reserve", "15.0–20.0 L", "Flags UNAVAILABLE when capacity unset"],
        ],
        [1.36 * inch, 0.58 * inch, 1.57 * inch],
    ))
    story.extend(worked_box(
        "Worked Calculation 6 (Altitude Power Margin & Correlation Attenuation):",
        "Suppose a MALE UAV loiters at h = 5500 m (+10 °C hot ISA deviation, required thrust P_req = 68.0 kW, mild d_p = 0.10 fault derating, V_rem = 95.0 L, reserve V_res = 20.0 L, fuel rate 24.0 L/h). From (30)–(32), f_alt(5500) = 1 - 0.08×2.5 = 0.80 and hot-day factor = 0.98, giving P_avail = 126.0×0.90×0.80×0.98 = 88.91 kW, surplus margin M_P = +20.91 kW (+30.7%), and reserve-guarded endurance E_rem = (95.0 - 20.0)/24.0 = 3.125 h (187.5 min). Simultaneously, co-firing physics, fault-classifier (rho=0.30), and anomaly (rho=0.45) items attenuate anomaly weight to w_3^eff = (1 - 0.15)(1 - 0.225)·w_3 = 0.659·w_3 via (29)."
    ))

    # V. PROVENANCE & AUDIT
    story.append(Paragraph("V. MULTI-DATASET PROVENANCE AND FORENSIC LEGACY AUDIT", s_sec))
    story.append(Paragraph(
        "Table IV inventories all eight repository datasets alongside measured disk scope, sensor subsets, and domain firewall classification.",
        s_body,
    ))
    story.append(Paragraph(
        "Critically, the repository holds zero actual telemetry recordings from an Austro AE330 UAV engine; Category D dynamic AE330 simulations provide fault-isolation coverage, corroborated against genuine physical recordings from FAA/UND NGAFID general-aviation flights and Linkoping University LiU-ICE hardware bench trajectories. External repository rq-4-dragonfly-main and legacy prototype CSVs remain strictly excluded from SPECTAR capability attribution.",
        s_body,
    ))

    story.append(ieee_table(
        "TABLE IV. Cataloged Workspace Datasets, Physical Scope, and Firewall Rules",
        ["Dataset", "Origin / Disk Scale", "Active Sensors", "Firewall Policy"],
        [
            ["NGAFID [5]", "FAA/UND (401 parq, 28,935 flts)", "RPM, CHT1–4, EGT1–4, OilT/P, OAT (°C)", "Cat A Live & 600-Flt Maint. Eval"],
            ["LiU-ICE [8]", "41 Train + 17 Test CSV (20 Hz)", "p_ic, T_ic, p_im, MAF, N, fuel, WG", "Real Hardware 0-Shot Transfer"],
            ["ALFA [7]", "CMU AirLab (1,902 files, 11.96 GB)", "Electric actuators, voltage, current", "Cat A- Missing Test"],
            ["EngineFaultDB [9]", "55,999 × 15 Dyno CSV", "Auto SI torque + emissions (CO/HC)", "Offline Isolated Component"],
            ["Marine [10]", "22 files (76.1 MB)", "Large >250 kW marine diesel", "Quarantined Offline Archive"],
            ["3500-DEFault", "4 .mat files (2500 RPM)", "Acoustic & bearing vibration", "Offline Frequency Archive"],
            ["C-MAPSS [14]", "29 files (98.3 MB, FD001–004)", "Turbofan gas-path cycles", "Quarantined Jet Proxy (Blocked)"],
            ["AE330 Sim", "EngineDynSim (1–2 Hz)", "Full 4-cyl diesel + Cool/MAP + ±6% err", "Cat D Verified Simulation"],
        ],
        [0.80 * inch, 0.98 * inch, 0.92 * inch, 0.81 * inch],
    ))

    story.append(Paragraph(
        "Inspecting pre-existing files inside data/model_ready/ exposed severe data-hygiene flaws summarized in Table V: (1) fault_diagnosis_model_ready.parquet (13,400 × 175) and sensor_disambiguation_model_ready.parquet (6,600 × 175) expose 46 unmasked ground-truth columns (*_gt), triggering 52 FeatureLeakageAuditor flags; (2) back-propagating flight-level fault labels onto pre-onset segments contaminated 3,299 healthy rows (24.62%) in the legacy fault parquet—and when tested dynamically across our 56-flight suite, mislabeled 4,353 of 10,120 fault-flight rows (43.01%), causing flight-labeled models to wrongly alert on 78.76% of healthy pre-onset frames; and (3) pooling 13,000 rows across 267 sparse columns in anomaly_detection_model_ready.parquet introduced 233 NaN-contaminated columns where NGAFID and Synthetic rows were 100% negative and only AERO_PISTON_TESTBED held positive anomalies.",
        s_body,
    ))

    story.append(ieee_table(
        "TABLE V. Forensic Defects Verified Inside Legacy Model-Ready Parquets",
        ["Defect Mechanism", "Inspected Artifact", "Measured Magnitude", "Resolution / Gain"],
        [
            ["Oracle *_gt Leakage", "fault_diagnosis (13400×175)", "46 *_gt cols (52 audit warnings)", "Purged 100% *_gt (0 flags)"],
            ["Pre-Onset Label Contam.", "Legacy / 56-Flight Suite", "3,299 (24.6%) / 4,353 (43.0%)", "Eliminates 78.76% pre-onset FAs"],
            ["Pooled NaN Domain Bias", "anomaly_detection (13000×267)", "233/267 sparse NaN cols", "Isolates schema (AUC 0.582 -> 0.729)"],
            ["Cross-Module Drift", "ExpectedBehaviourModel", "5.20 vs 1.66 bar oil (sim)", "Explains 100% uncal. MVEM FAR"],
        ],
        [0.90 * inch, 0.88 * inch, 0.88 * inch, 0.85 * inch],
    ))

    # VI. EXPERIMENTAL PROTOCOLS
    story.append(Paragraph("VI. EXPERIMENTAL PROTOCOL AND HARDWARE NORMALIZATION", s_sec))
    story.append(Paragraph(
        "Every benchmark obeys three invariants: zero *_gt target leakage verified via FeatureLeakageAuditor, causal strictly backward within-flight rolling features (10 s windows plus 5 s slopes and 1 s jitter differences), and non-overlapping flight splits via 5-fold StratifiedGroupKFold.",
        s_body,
    ))
    story.append(Paragraph(
        "In <b>Exp 1</b>, DigitalTwinCore conservation is evaluated dynamically before running 35 randomized AE330 flights (240 s duration, dt=0.5 s, 10 nominal flights spanning dISA in [-10, +22] K plus 25 faults equally split across COOLANT_LEAK, RADIATOR_FOULING, CYLINDER_3_MISFIRE, INJECTOR_3_COKING, and OIL_PRESSURE_LOSS). Observers include static EASA redlines, uncalibrated ExpectedBehaviourModel, a 48-point nominal-fitted degree-2 polynomial MVEM (Cal. Alg), and the 3-node Thermal EKF with ±6% structural-conductance plant mismatch under both FULL and SPARSE (no MAP/Coolant) modes. TTD counts only pre-onset-clean flights after M=3 persistent frames.",
        s_body,
    ))
    story.append(Paragraph(
        "In <b>Exp 2</b>, 56 randomized AE330 flights (220 s, dt=1.0 s; 10 nominal, 30 physical faults across 6 classes, and 16 sensor faults across bias/drift/stuck/noise on egt_3_c, cht_2_c, manifold_pressure_bar, and oil_pressure_bar; 12,040 valid samples after a 5 s settle exclusion) benchmark six classifiers, a 5-stage feature ablation, out-of-fold Isotonic calibration, 15-feature sparse masking, <b>zero-shot unseen-channel disambiguation</b> (trained solely on egt_3_c and oil_pressure_bar sensor faults, evaluated on completely unseen cht_2_c and manifold_pressure_bar faults), and conflict fusion scenarios.",
        s_body,
    ))
    story.append(Paragraph(
        "In <b>Exp 3</b>, 600 distinct balanced Master Index flights from FAA/UND NGAFID (300 pre-maintenance within [-5, 0] days vs. 300 post-maintenance >= +2 days, engine speed >= 1200 RPM, Imperial-to-SI normalization preserving native Celsius OAT and finite AltMSL) are evaluated with out-of-fold nominal thermal ridge conditioning and Mann–Whitney U tests. On real 20 Hz LiU-ICE hardware (downsampled cleanly to 2 Hz), speed-density expectations fit strictly on urban ftp75city2_NF.csv (19 FTP files, 33,320 rows) are tested zero-shot on highway WLTP trajectories (18 test files, 64,993 rows) covering unseen 4 mm and 6 mm physical intake leaks and 4-class ±5–15% gain drifts. Finally, AERO_PISTON_TESTBED anomaly domain isolation and quarantined NASA C-MAPSS FD001 RUL metrics are logged.",
        s_body,
    ))

    # VII. RESULTS & ANALYSIS
    story.append(Paragraph("VII. EXPERIMENTAL RESULTS AND TECHNICAL ANALYSIS", s_sec))
    story.append(Paragraph(
        "Quantitative results span First-Law ODE conservation, 35-flight closed-loop EKF benchmarks, 56-flight leak-free diagnostics, and external NGAFID and LiU-ICE hardware verification.",
        s_body,
    ))
    story.append(Paragraph("A. First-Law Conservation Audit & 35-Flight Dynamic EKF Benchmark (Exp 1)", s_sub))
    story.append(Paragraph(
        "Table VI and Fig. 7A confirm that Takeoff achieves 6.80% energy closure error (passing the 10% conservation threshold), whereas Cruise and Climb retain an exact 11.94% unclosed residual (31.55–38.40 kW) across both 112.5 s transient and 600 s near-steady states.",
        s_body,
    ))
    story.append(ieee_table(
        "TABLE VI. True First-Law Conservation Audit on DigitalTwinCore ODE States",
        ["Case", "Q_fuel", "P_brk", "Q_rej+exh", "Q_stor", "Err (%)"],
        [
            ["Takeoff (100%, 112.5s)", "373.88 kW", "118.92", "157.12", "72.43", "6.80%"],
            ["Climb (90%, 112.5s)", "321.51 kW", "88.02", "137.88", "57.22", "11.94%"],
            ["Cruise (75%, 112.5s)", "264.14 kW", "72.30", "116.87", "43.43", "11.94%"],
            ["Cruise (75%, 600.0s)", "264.14 kW", "72.30", "126.39", "33.91", "11.94%"],
        ],
        [1.03 * inch, 0.54 * inch, 0.43 * inch, 0.59 * inch, 0.45 * inch, 0.47 * inch],
    ))

    obs_f = exp1["observer_comparison"]["FULL_AE330_SENSORS"]
    obs_s = exp1["observer_comparison"]["SPARSE_NO_MAP_NO_COOLANT"]
    story.append(ieee_table(
        "TABLE VII. 35-Flight Dynamic AE330 Observer Benchmark (±6% Plant Mismatch)",
        ["Mode / Observer", "Nom. FAR", "All ROC / PR", "Cool ROC", "Clean TTD (n/10)"],
        [
            ["Full: Redline [1]", "0.00%", "0.820 / 0.811", f"{obs_f['thermal_cooling_fault_roc_auc']['redline']:.4f}", "47.28s (3/10)"],
            ["Full: Uncal. MVEM", "100.0%", "0.873 / 0.792", "---", "N/A (25 Pre-FA)"],
            ["Full: Cal. Alg MVEM", "79.96%", "0.600 / 0.612", f"{obs_f['thermal_cooling_fault_roc_auc']['cal_alg']:.4f}", "0/10 (25 Pre-FA)"],
            ["Full: Thermal EKF", "0.00%", "0.935 / 0.945", f"{obs_f['thermal_cooling_fault_roc_auc']['thermal_ekf']:.4f}", "21.45s (5/10)"],
            ["Sparse: Redline", "0.00%", "0.820 / 0.811", f"{obs_s['thermal_cooling_fault_roc_auc']['redline']:.4f}", "47.28s (3/10)"],
            ["Sparse: Cal. Alg", "79.96%", "0.591 / 0.603", f"{obs_s['thermal_cooling_fault_roc_auc']['cal_alg']:.4f}", "0/10 (25 Pre-FA)"],
            ["Sparse: Thermal EKF", "0.00%", "0.879 / 0.905", f"{obs_s['thermal_cooling_fault_roc_auc']['thermal_ekf']:.4f}", "35.05s (5/10)"],
        ],
        [0.98 * inch, 0.50 * inch, 0.72 * inch, 0.56 * inch, 0.75 * inch],
        bold_rows=(3, 6),
    ))
    story.append(fig_block("fig4_observer_benchmark", "Fig. 4. (A) Dynamic nominal tracking on DYN_NOM_00 illustrating zero-state algebraic lag vs. closed-loop EKF accuracy. (B) Nominal FAR (%) and Fault ROC-AUC (%) across Full and Sparse profiles.", 2.58))

    story.append(Paragraph(
        f"As quantified in Table VII and Fig. 4, steady-state Cal. Alg MVEM produces {obs_f['nominal_thermal_far_pct']['cal_alg']['mean']:.2f}% ± {obs_f['nominal_thermal_far_pct']['cal_alg']['std']:.2f}% false alarms due to dynamic thermal lag during altitude and throttle steps. Our closed-loop 3-node Thermal EKF holds 0.00% FAR and 0/25 pre-onset false alarms under ±6% observer uncertainty, reaching 0.9350 all-fault ROC-AUC (0.9447 PR-AUC) in Full mode and detecting all five COOLANT_LEAK cases in 21.45 s mean (21.43 s median)—25.8 s earlier than certified redlines (47.28 s). Under Sparse telemetry without MAP or coolant probes, off-diagonal covariance propagation retains 0.8791 ROC-AUC and 35.05 s mean detection (26.93 s median), running in {exp1['timing_us']['thermal_ekf_mean_us']:.2f} µs/step ({exp1['timing_us']['ekf_throughput_hz']:.1f} Hz), 4.9× faster than degree-2 polynomial MVEM ({exp1['timing_us']['calibrated_alg_mvem_mean_us']:.2f} µs). Thermostat expansion masks moderate sub-saturation RADIATOR_FOULING below 3-sigma (5/10 clean triggers overall).",
        s_body,
    ))

    story.append(Paragraph("B. Leak-Free 8-Class ML, Ablation, Calibration, and Unseen-Channel Limits (Exp 2)", s_sub))
    story.append(Paragraph(
        "Evaluating 5-fold StratifiedGroupKFold cross-validation across 56 leak-free AE330 flights (12,040 valid post-settling samples across 58 clean features) confirms clear accuracy advantages for tree ensembles paired with causal physics (Table VIII).",
        s_body,
    ))
    story.append(Paragraph(
        "Across candidate architectures, boosted ensembles isolate nonlinear cross-channel fault boundaries reliably while preserving compact CPU inference budgets suited to edge deployment.",
        s_body,
    ))
    cc = exp2["classifier_comparison"]
    story.append(ieee_table(
        "TABLE VIII. 5-Fold StratifiedGroupKFold Classifier Benchmark (56 Flights, 12,040 Rows)",
        ["Model (58 Clean Feats)", "Acc.", "Bal. Acc", "Macro-F1", "ROC / PR", "Lat(µs)"],
        [
            ["MLP (64, 32)", f"{cc['MLP']['accuracy']['mean']:.4f}", f"{cc['MLP']['balanced_accuracy']['mean']:.4f}", f"{cc['MLP']['macro_f1']['mean']:.4f}±.061", "0.941 / 0.943", "0.86"],
            ["DecisionTree (d=10)", f"{cc['DecisionTree']['accuracy']['mean']:.4f}", f"{cc['DecisionTree']['balanced_accuracy']['mean']:.4f}", f"{cc['DecisionTree']['macro_f1']['mean']:.4f}±.070", "0.918 / 0.889", "0.49"],
            ["LogisticRegression", f"{cc['LogisticRegression']['accuracy']['mean']:.4f}", f"{cc['LogisticRegression']['balanced_accuracy']['mean']:.4f}", f"{cc['LogisticRegression']['macro_f1']['mean']:.4f}±.089", "0.951 / 0.953", "0.66"],
            ["ExtraTrees (n=120)", f"{cc['ExtraTrees']['accuracy']['mean']:.4f}", f"{cc['ExtraTrees']['balanced_accuracy']['mean']:.4f}", f"{cc['ExtraTrees']['macro_f1']['mean']:.4f}±.033", "0.952 / 0.949", "11.63"],
            ["RandomForest (n=120)", f"{cc['RandomForest']['accuracy']['mean']:.4f}", f"{cc['RandomForest']['balanced_accuracy']['mean']:.4f}", f"{cc['RandomForest']['macro_f1']['mean']:.4f}±.044", "0.952 / 0.950", "11.56"],
            ["HistGB (max_iter=150)", f"{cc['HistGradientBoosting']['accuracy']['mean']:.4f}", f"{cc['HistGradientBoosting']['balanced_accuracy']['mean']:.4f}", f"{cc['HistGradientBoosting']['macro_f1']['mean']:.4f}±.040", "0.956 / 0.953", "25.59"],
        ],
        [1.02 * inch, 0.40 * inch, 0.44 * inch, 0.60 * inch, 0.59 * inch, 0.46 * inch],
        bold_rows=(5,),
    ))

    ab = exp2["feature_ablation"]
    cal = exp2["calibration"]
    sp_deg = exp2["sparse_missingness_degradation"]
    svp = exp2["sensor_vs_physical"]
    story.append(ieee_table(
        "TABLE IX. 5-Step Causal Feature Ablation, OOF Calibration, Sparsity & Sensor Limits",
        ["Stage / Evaluation", "Feats", "Macro-F1 / F1", "ROC / PR", "Brier / ECE"],
        [
            ["1. Raw Telemetry Only", "19", f"{ab['step1_raw']['macro_f1']['mean']:.4f}±.110", f"{ab['step1_raw']['roc_auc']['mean']:.3f}/{ab['step1_raw']['pr_auc']['mean']:.3f}", f"{ab['step1_raw']['brier']:.3f} / {ab['step1_raw']['ece']:.3f}"],
            ["2. + Causal Rolling", "35", f"{ab['step2_rolling']['macro_f1']['mean']:.4f}±.053", f"{ab['step2_rolling']['roc_auc']['mean']:.3f}/{ab['step2_rolling']['pr_auc']['mean']:.3f}", f"{ab['step2_rolling']['brier']:.3f} / {ab['step2_rolling']['ece']:.3f}"],
            ["3. + Algebraic MVEM", "41", f"{ab['step3_algebraic_res']['macro_f1']['mean']:.4f}±.022", f"{ab['step3_algebraic_res']['roc_auc']['mean']:.3f}/{ab['step3_algebraic_res']['pr_auc']['mean']:.3f}", f"{ab['step3_algebraic_res']['brier']:.3f} / {ab['step3_algebraic_res']['ece']:.3f}"],
            ["4. + 3-Node EKF Innov.", "50", f"{ab['step4_ekf_innov']['macro_f1']['mean']:.4f}±.049", f"{ab['step4_ekf_innov']['roc_auc']['mean']:.3f}/{ab['step4_ekf_innov']['pr_auc']['mean']:.3f}", f"{ab['step4_ekf_innov']['brier']:.3f} / {ab['step4_ekf_innov']['ece']:.3f}"],
            ["5. + Multi-Cyl Spreads", "58", f"{ab['step5_cyl_disp']['macro_f1']['mean']:.4f}±.040", f"{ab['step5_cyl_disp']['roc_auc']['mean']:.3f}/{ab['step5_cyl_disp']['pr_auc']['mean']:.3f}", f"{ab['step5_cyl_disp']['brier']:.3f} / {ab['step5_cyl_disp']['ece']:.3f}"],
            ["6. + OOF Isotonic Calib.", "58", "---", "0.956 / 0.953", f"{cal['hgb_isotonic_oof']['brier_score']:.3f} / {cal['hgb_isotonic_oof']['expected_calibration_error']:.3f}"],
            ["Sparse (Zero Impute)", "15 NaN", f"{sp_deg['naive_zero_imputation']['macro_f1']:.4f}", f"{sp_deg['naive_zero_imputation']['roc_auc']:.4f} / ---", "---"],
            ["Sparse (Native NaN HGB)", "15 NaN", f"{sp_deg['hgb_native_nan_routing']['macro_f1']:.4f}", f"{sp_deg['hgb_native_nan_routing']['roc_auc']:.4f} / ---", "---"],
            ["Sparse (Aug. Mask HGB)", "15 NaN", f"{sp_deg['missingness_augmented_hgb']['macro_f1']:.4f}", f"{sp_deg['missingness_augmented_hgb']['roc_auc']:.4f} / ---", "---"],
            ["Sens/Phys (GroupKFold)", "58", f"{svp['group_kfold']['physics_consistency']['f1']:.4f} vs {svp['group_kfold']['raw_sensors']['f1']:.3f}", f"{svp['group_kfold']['physics_consistency']['roc_auc']:.4f} vs {svp['group_kfold']['raw_sensors']['roc_auc']:.3f}", "---"],
            ["0-Shot Unseen Channel", "17–58", "0.079–0.423", "0.291–0.456 AUC", "(Negative Limit)"],
        ],
        [1.04 * inch, 0.42 * inch, 0.70 * inch, 0.72 * inch, 0.63 * inch],
        bold_rows=(4, 5, 8),
    ))
    story.append(fig_block("fig5_ablation_calibration", "Fig. 5. (A) Cumulative 5-step AE330 ablation showing fold variance collapse and Macro-F1 gains. (B) Out-of-fold reliability diagram showing Isotonic ECE drop from 0.1138 to 0.0281.", 2.58))

    pcf = cc["HistGradientBoosting"]["per_class_oof_f1"]
    ng = exp3["ngafid_real_fleet"]
    bm = ng["statistical_biomarkers"]
    story.append(ieee_table(
        "TABLE X. AE330 Per-Class OOF F1 & FAA/UND NGAFID Biomarker Statistics",
        ["AE330 Class (HistGB)", "OOF F1", "NGAFID Metric (600 Flt)", "Med (Flt/Nom) / p"],
        [
            ["CYL3_MISFIRE", f"{pcf['CYLINDER_3_MISFIRE']:.4f}", "CHT_max (°C)", f"{bm['cht_max']['faulted_median']:.1f}/{bm['cht_max']['nominal_median']:.1f} (p=.088)"],
            ["INJ3_COKING", f"{pcf['INJECTOR_3_COKING']:.4f}", "CHT_spread_p90 (°C)", f"{bm['cht_spread_p90']['faulted_median']:.1f}/{bm['cht_spread_p90']['nominal_median']:.1f} (p=.173)"],
            ["RAD_FOULING", f"{pcf['RADIATOR_FOULING']:.4f}", "dT_CHT_amb_p90 (°C)", f"{bm['dT_cht_amb_p90']['faulted_median']:.1f}/{bm['dT_cht_amb_p90']['nominal_median']:.1f} (p=.568)"],
            ["NOMINAL", f"{pcf['NOMINAL']:.4f}", "OilP_min (bar)", f"{bm['oilp_min']['faulted_median']:.2f}/{bm['oilp_min']['nominal_median']:.2f} (p=.912)"],
            ["COOLANT_LEAK", f"{pcf['COOLANT_LEAK']:.4f}", "EGT_spread_p90 (°C)", f"{bm['egt_spread_p90']['faulted_median']:.1f}/{bm['egt_spread_p90']['nominal_median']:.1f} (p=.990)"],
            ["OIL_PRESS_LOSS", f"{pcf['OIL_PRESSURE_LOSS']:.4f}", "Static POH Redline", f"ROC {ng['static_poh_redline']['roc_auc']:.4f} / PR {ng['static_poh_redline']['pr_auc']:.4f}"],
            ["SENSOR_FAULT", f"{pcf['SENSOR_FAULT']:.4f}", "Maint. Types (n=300)", "Baffle Plug 226; Gasket 56"],
            ["INTAKE_RESTR", f"{pcf['INTAKE_RESTRICTION']:.4f}", "Work-Order Offset", "Pre [-5..0d] / Post >=2d"],
        ],
        [1.04 * inch, 0.42 * inch, 0.96 * inch, 1.09 * inch],
        bold_rows=(0, 1),
    ))

    story.append(Paragraph(
        "Tables VIII–X and Fig. 5 establish three complementary experimental properties. First, every engineered layer adds verifiable predictive structure: temporal rolling features halve CV variance (0.1095 to 0.0530), algebraic residuals improve fault-boundary separation (0.7279 F1), 3-node EKF innovations cut Brier error (0.1663 to 0.1482), and cylinder-dispersion features raise HistGradientBoosting to 0.7918 Macro-F1. Second, raw HistGradientBoosting probabilities fail formal calibration (ECE = 0.1138); out-of-fold isotonic calibration lowers ECE to 0.0281 and Brier score to 0.0928. Third, while physical consistency improves shared-channel sensor-vs-physical isolation from 0.6646 to 0.8178 ROC-AUC, zero-shot holdout across completely unseen channels collapses to 0.2905–0.4555 AUC—proving supervised discriminators learn channel-specific fingerprints and require dedicated analytical parity rules when new transducers fail.",
        s_body,
    ))

    story.append(Paragraph("C. Real FAA/UND NGAFID Fleet, LiU-ICE Hardware Transfer, and Evidential Fusion (Exp 3)", s_sub))
    story.append(Paragraph(
        "External verification begins by harmonizing heterogeneous field telemetry under strict physical unit conversions summarized in Table XI (notably keeping NGAFID outside air temperature in native Celsius while transforming Fahrenheit probe channels, psi pressures, and gph fuel rates to SI), before executing independent real-fleet and dynamometer benchmarks (Table XII, Figs. 6–7).",
        s_body,
    ))
    story.append(ieee_table(
        "TABLE XI. Verified Telemetry SI Unit Conversion & Source Normalization Audit",
        ["Channel Group", "Raw Source Format", "Verified SPECTAR SI Normalization"],
        [
            ["Cyl. Temps (CHT, EGT, OilT)", "Fahrenheit (°F)", "T_C = (T_F - 32) × 5/9 (°C)"],
            ["Outside Air Temp (OAT)", "Already Celsius (°C)", "Direct pass-through (-30.2 to +33.8 °C)"],
            ["Oil Pressure (E1 OilP)", "Pounds/sq. in. (psi)", "p_bar = p_psi × 0.0689476 (bar)"],
            ["Fuel Flow (E1 FFlow)", "Gallons/hour (gph)", "V_dot_Lph = V_dot_gph × 3.78541 (L/h)"],
            ["Airspeed / Altitude", "Knots / Feet MSL", "× 0.514444 (m/s); × 0.3048 (m, NaN-safe)"],
            ["LiU-ICE Hardware Bus", "SI (Pa, K, kg/s, rad/s)", "N_RPM = omega · 60/(2pi) (~877 idle)"],
        ],
        [1.06 * inch, 0.94 * inch, 1.51 * inch],
        bold_rows=(1,),
    ))
    story.append(ieee_table(
        "TABLE XII. Real-World External Validation: NGAFID (600 Flights), LiU-ICE & Domain Isolation",
        ["Dataset & Experimental Task", "Baseline AUC", "SPECTAR Phys. AUC", "PR-AUC / Operational Note"],
        [
            ["NGAFID POH Redline vs. LogReg", "0.5412 / 0.7131", "0.7378 ± 0.032", "PR 0.7252 / F1 0.669"],
            ["NGAFID RandomForest", "0.6753 ± 0.026", "0.7012 ± 0.034", "PR 0.6880 / Iso ECE 0.028"],
            ["NGAFID HistGB (Isotonic)", "0.6719 ± 0.036", "0.6868 ± 0.034", "ECE: 0.098 -> 0.039"],
            ["LiU-ICE 4mm Leak (0-Shot)", "0.2868 (Raw IsoF)", "0.7807 (SD-MAF)", "PR 0.7044 (VE: 0.678)"],
            ["LiU-ICE 6mm Leak (0-Shot)", "0.2391 (Raw IsoF)", "0.8608 (SD-MAF)", "PR 0.8444 (VE: 0.811)"],
            ["LiU-ICE ±5–15% Gain Faults", "0.2788 (B-Acc)", "0.2898 (B-Acc)", "4-Class Pointwise Limit"],
            ["Anomaly Testbed Isolation", "0.5821 (214 NaN)", "0.7294 (79 Valid)", "PR 0.7460"],
            ["C-MAPSS FD001 (100 Jets)", "---", "13.09 MAE / 18.17 RMSE", "Quarantined Offline Only"],
        ],
        [1.04 * inch, 0.72 * inch, 0.86 * inch, 0.89 * inch],
        bold_rows=(0, 3, 4, 6),
    ))
    liu = exp3["liuice_real_hardware_transfer"]
    iso_a = exp3["domain_and_cmapss"]["anomaly_domain_isolation"]
    cm = exp3["domain_and_cmapss"]["quarantined_cmapss_fd001"]
    story.append(fig_block("fig6_real_datasets", "Fig. 6. (A) Real FAA/UND NGAFID maintenance fault detection across 600 flights: physics-conditioned features beat POH redlines and raw models. (B) Real LiU-ICE zero-shot intake air-leak detection and anomaly domain-firewall gain.", 2.58))

    story.append(Paragraph(
        f"Across 600 real FAA/UND NGAFID piston flights (Table XII and Fig. 6A), static aircraft POH redlines obtain only {ng['static_poh_redline']['roc_auc']:.4f} ROC-AUC because baffle plug degradation (226 flights) and intake gasket leaks (56 flights) appear within sub-redline thermal asymmetry. Adding out-of-fold conditional thermal expectations and cylinder dispersion improves all classifiers: LogisticRegression advances from {ng['raw_telemetry_models']['LogisticRegression']['roc_auc']['mean']:.4f} (raw) to {ng['physics_conditioned_models']['LogisticRegression']['roc_auc']['mean']:.4f} ± {ng['physics_conditioned_models']['LogisticRegression']['roc_auc']['std']:.4f} ROC-AUC (PR-AUC {ng['physics_conditioned_models']['LogisticRegression']['pr_auc']['mean']:.4f}, F1 {ng['physics_conditioned_models']['LogisticRegression']['f1']['mean']:.4f}, Brier {ng['physics_conditioned_models']['LogisticRegression']['raw_brier']:.4f}), RandomForest rises from {ng['raw_telemetry_models']['RandomForest']['roc_auc']['mean']:.4f} to {ng['physics_conditioned_models']['RandomForest']['roc_auc']['mean']:.4f}, and HistGradientBoosting gains +0.015 AUC while out-of-fold isotonic calibration lowers ECE from {ng['physics_conditioned_models']['HistGradientBoosting']['raw_ece']:.4f} to {ng['physics_conditioned_models']['HistGradientBoosting']['iso_ece']:.4f}.",
        s_body,
    ))
    story.append(Paragraph(
        f"On 20 Hz LiU-ICE engine dynamometer hardware (Fig. 6B), transferring from urban FTP-75 cycles to boosted highway WLTP trajectories causes raw IsolationForest to fail on unseen physical air leaks ({liu['unseen_physical_intake_leak_zeroshot']['wltp_f_iml_4mm.csv']['raw_isoforest_roc_auc']:.4f} at 4 mm and {liu['unseen_physical_intake_leak_zeroshot']['wltp_f_iml_6mm.csv']['raw_isoforest_roc_auc']:.4f} at 6 mm). Because speed-density mass continuity remains invariant across boost regimes, residual (4) achieves {liu['unseen_physical_intake_leak_zeroshot']['wltp_f_iml_4mm.csv']['speed_density_maf_residual_roc_auc']:.4f} ROC-AUC ({liu['unseen_physical_intake_leak_zeroshot']['wltp_f_iml_4mm.csv']['speed_density_maf_residual_pr_auc']:.4f} PR-AUC) on 4 mm leaks and {liu['unseen_physical_intake_leak_zeroshot']['wltp_f_iml_6mm.csv']['speed_density_maf_residual_roc_auc']:.4f} ROC-AUC ({liu['unseen_physical_intake_leak_zeroshot']['wltp_f_iml_6mm.csv']['speed_density_maf_residual_pr_auc']:.4f} PR-AUC) on 6 mm leaks without any leak training data. Pointwise 4-class ±5–15% gain classification remains bounded near {liu['cross_cycle_sensor_isolation_ftp_to_wltp']['With_MVEM_SpeedDensity_Physics']['HistGradientBoosting']['balanced_acc']:.4f} balanced accuracy, highlighting the need for sequential filter-based residuals [8]. Domain isolation fixes recover anomaly ROC-AUC from {iso_a['pooled_zero_imputed_auc']:.4f} to {iso_a['isolated_domain_roc_auc']:.4f} (PR-AUC {iso_a['isolated_domain_pr_auc']:.4f}), while quarantined offline NASA C-MAPSS FD001 logs {cm['mae_cycles']} cycles MAE / {cm['rmse_cycles']} RMSE across 100 turbofans. Finally, Fig. 7B illustrates Dempster–Shafer conflict attenuation (K=0.6973) suppressing conflicting fault posteriors from 0.9893 to 0.1560.",
        s_body,
    ))
    story.append(fig_block("fig7_energy_and_fusion", "Fig. 7. (A) First-Law conservation breakdown across Takeoff, Climb, and Cruise ODE states. (B) Multi-source Dempster–Shafer, Bayes, and Consensus fusion under unanimous, conflicting, and sparse-missing scenarios.", 2.56))

    story.append(Paragraph("D. Cross-Cycle Diagnostic Limits and Physical Failure Diagnosis", s_sub))
    story.append(Paragraph(
        "Error breakdown across AE330 simulation and physical testbeds identifies three distinct failure boundaries governing operational triage:",
        s_body,
    ))
    for diag_pt in [
        "• <i>Discrete Asymmetry vs. Uniform Air Restriction:</i> Local combustion defects (CYLINDER_3_MISFIRE at 0.9984 F1 and INJECTOR_3_COKING at 0.9768 F1) generate sharp inter-cylinder temperature spreads isolated immediately. Uniform INTAKE_RESTRICTION (0.3966 F1) depresses boost and airflow simultaneously, resembling normal partial-load transitions prior to choke onset.",
        "• <i>Unseen Transducer Holdout Failure:</i> Discriminators trained strictly on egt_3_c and oil_pressure_bar faults fail zero-shot transfer onto unseen cht_2_c and manifold_pressure_bar sensors (0.4555 raw, 0.3607 full, 0.2905 physical consistency ROC-AUC), proving supervised trees memorize per-channel signatures rather than universal plausibility laws.",
        "• <i>Orifice Leak vs. Minor Gain Regimes on LiU-ICE:</i> Speed-density mass residuals transfer robustly across urban FTP-75 to highway WLTP cycles for physical manifold leaks (0.7807 and 0.8608 ROC-AUC), whereas pointwise ±5–15% gain shifts overlap dynamic transient dispersion (0.2898 cross-cycle balanced accuracy) unless tracked by dynamic filters [8].",
    ]:
        story.append(Paragraph(diag_pt, s_bul))

    story.append(Paragraph("E. Causal Feature Hierarchy and Classifier Hyperparameters", s_sub))
    story.append(Paragraph(
        "Reproducibility across the 58-feature Exp 2 diagnostic pipeline rests on five strictly causal tiers computed backward within each flight trajectory:",
        s_body,
    ))
    for feat_pt in [
        "1) <i>Raw Telemetry (19 channels):</i> Engine RPM, throttle, ambient pressure/temperature, IAS, boost MAP, coolant, oil temperature/pressure, fuel flow, four CHT and EGT probes, and vibration.",
        "2) <i>Causal Rolling Windows (+16 -> 35):</i> 10 s backward mean (rmean10), standard deviation (rstd10), 5 s slope (slope5), and 1 s jitter (diff1_abs) over coolant, oil temperature, oil pressure, and MAP.",
        "3) <i>Algebraic MVEM Residuals (+6 -> 41):</i> Instantaneous deviations (alg_res_*) across CHT, coolant, oil temperature, EGT, oil pressure, and MAP.",
        "4) <i>Closed-Loop EKF Innovations (+9 -> 50):</i> Normalized 3-node thermal innovations, maximum thermal z-score, hydraulic oil z-score, plus 10 s mean and 5 s slopes on coolant and CHT innovations.",
        "5) <i>Multi-Cylinder Dispersion (+8 -> 58):</i> Inter-cylinder CHT/EGT spreads, median deviations, and rolling summaries.",
    ]:
        story.append(Paragraph(feat_pt, s_bul))
    story.append(Paragraph(
        "All supervised baselines use fixed random seed 42: HistGradientBoosting (max_iter=150, max_depth=8, learning_rate=0.08), RandomForest and ExtraTrees (120 trees), DecisionTree (max_depth=10), LogisticRegression (C=1.0, standardized), and MLP ((64, 32) hidden units, early stopping), with median imputation on sparse baselines.",
        s_body,
    ))

    # VIII. LIMITATIONS & VERIFICATION
    story.append(Paragraph("VIII. ENGINEERING VERIFICATION AND CERTIFICATION LIMITATIONS", s_sec))
    story.append(Paragraph(
        "Systematic verification separates deterministic software correctness from open hardware certification requirements.",
        s_body,
    ))
    story.append(Paragraph("A. Repository Verification and Reproducibility Suite", s_sub))
    story.append(Paragraph(
        "Automated execution on Darwin arm64 (Python 3.14.7) against the unmodified SPECTAR codebase passes 272 unit, schema, physics integration, FastAPI REST, SQLite WAL, WebSocket replay, and 'Friday' voice-safety tests in 3.45 s (with 4 non-blocking deprecation and convergence warnings). All experimental pipelines (Exp 1 in 22.34 s, Exp 2 in 170.63 s, and Exp 3 in 32.39 s) isolate newly generated artifacts under research_paper/ with deterministic random seeds and JSON provenance records.",
        s_body,
    ))
    story.append(Paragraph("B. Certification Boundaries and Open Research Gaps", s_sub))
    story.append(Paragraph(
        "Five transparent engineering boundaries separate current software maturity from certified flight deployment:",
        s_body,
    ))
    for lim in [
        "1) <i>Live Wiring Gap:</i> Online WebSocket streams still execute legacy algebraic ExpectedBehaviourModel with single-tick counter resets until the validated 3-node Thermal EKF, calibrated HistGradientBoosting model, asymmetric persistence hysteresis, and DecisionFusionEngine are promoted into FlightStreamOrchestrator.",
        "2) <i>Simulated AE330 Telemetry:</i> No measured physical Austro AE330 flight telemetry logs are available on disk; dynamic fault benchmarks rely on forward ODE integration with ±6% structural-conductance plant mismatch supported by external NGAFID and LiU-ICE hardware verification.",
        "3) <i>Thermostat Compensation Masking:</i> Automatic radiator thermostat modulation holds coolant excursions within ±3–5 °C during moderate fouling prior to thermal saturation, motivating joint parameter-estimating UKFs [24].",
        "4) <i>Unseen Transducer Transfer Bound:</i> Pointwise ML disambiguation collapses when presented with sensor failure on previously unseen channels unless governed by explicit per-channel parity equations.",
        "5) <i>Certification Scope:</i> Voice confirmation guards serve strictly as operator human-factors safety interlocks rather than DO-178C/DO-330 airworthiness assurance.",
    ]:
        story.append(Paragraph(lim, s_bul))

    # IX. CONCLUSION
    story.append(_FlushFloats())
    story.append(Paragraph("IX. CONCLUSION", s_sec))
    story.append(Paragraph(
        "This study investigated, audited, and mathematically extended SPECTAR across three execution domains. Enforcing tri-state provenance isolation eliminates missingness-mask leakage and restores isolated anomaly detection (0.5821 to 0.7294 ROC-AUC). Formulating an availability-gated 3-node closed-loop Thermal EKF with Huber innovation damping executes in 99.10 µs/step, eliminates dynamic climb/descent false alarms (0.00% vs. 79.96%–100.0% algebraic surrogates), and attains 0.9350 all-fault ROC-AUC (0.8791 without MAP/coolant probes) while detecting coolant loss 25.8 s ahead of certified limits. Enforcing zero ground-truth leakage and causal group splits lifts multi-fault diagnosis to 0.7918 macro-F1, lowers calibration ECE by 75.3% (0.1138 to 0.0281), demonstrates conflict rejection at K=0.6973, and transfers cleanly onto 600 real FAA/UND NGAFID flights (0.7378 vs. 0.5412 POH) and real LiU-ICE zero-shot intake leaks (0.7807–0.8608 AUC).",
        s_body,
    ))

    # REFERENCES (allows final floats to sit cleanly at [t] atop final page while References fill bottom space!)
    story.append(Paragraph("REFERENCES", s_sec))
    refs = [
        "[1] European Union Aviation Safety Agency (EASA), Type-Certificate Data Sheet No. E.200 for Austro Engine GmbH E4 Series Aircraft Engines (E4, E4P / AE330), Issue 12, Jun. 30, 2020.",
        "[2] J. B. Heywood, <i>Internal Combustion Engine Fundamentals</i>, 2nd ed. New York, NY, USA: McGraw-Hill Education, 2018.",
        "[3] L. Eriksson and L. Nielsen, <i>Modeling and Control of Engines and Drivelines</i>. Chichester, U.K.: John Wiley & Sons, 2014.",
        "[4] B. W. Millington and E. R. Hartles, \"Frictional losses in diesel engines,\" <i>SAE Technical Paper Series</i>, no. 680590, Sep. 1968, doi: 10.4271/680590.",
        "[5] H. Yang and T. Desell, \"A large-scale annotated multivariate time series aviation maintenance dataset from the National General Aviation Flight Information Database (NGAFID),\" Zenodo, Jun. 2022, doi: 10.5281/zenodo.6624956.",
        "[6] H. Yang, A. LaBella, and T. Desell, \"Predictive maintenance for general aviation using convolutional transformers,\" in <i>Proc. AAAI Conf. Artif. Intell. (AAAI-22)</i>, 2022.",
        "[7] A. Keipour, M. Mousaei, and S. Scherer, \"ALFA: A dataset for UAV fault and anomaly detection,\" <i>Int. J. Robot. Res.</i>, vol. 40, no. 2–3, pp. 515–520, 2021, doi: 10.1177/0278364920966642.",
        "[8] D. Jung, E. Frisk, and M. Krysander, \"The LiU-ICE benchmark—An industrial fault diagnosis case study,\" arXiv:2408.13269, 2024.",
        "[9] M. Vergara et al., \"EngineFaultDB: A novel dataset for automotive engine fault classification and baseline results,\" <i>IEEE Access</i>, vol. 11, pp. 126155–126171, Nov. 2023, doi: 10.1109/ACCESS.2023.3331316.",
        "[10] A. BahooToroody et al., \"Marine engine fault dataset: Open-access data under controlled reference and fault scenario conditions,\" arXiv:2607.19444, 2026.",
        "[11] M. N. Riaz et al., \"Vibration dataset of main journal bearings in internal combustion engines under diverse climatic and varying operating conditions,\" <i>Data in Brief</i>, vol. 58, p. 111214, 2025, doi: 10.1016/j.dib.2024.111214.",
        "[12] P. Shen, F. Bi, X. Bi, and Y. Lu, \"Measuring domain shift in vibration signals to improve cross-domain diagnosis of piston aero engine faults,\" <i>Processes</i>, vol. 12, no. 9, p. 1902, Sep. 2024, doi: 10.3390/pr12091902.",
        "[13] P. Shen et al., \"A generative transfer learning method for extreme class imbalance problem and applied to piston aero-engine fault cross-domain diagnosis,\" <i>IEEE Trans. Reliab.</i>, 2024, doi: 10.1109/TR.2024.3403660.",
        "[14] A. Saxena, K. Goebel, D. Simon, and N. Eklund, \"Damage propagation modeling for aircraft engine run-to-failure simulation,\" in <i>Proc. Int. Conf. Prognostics and Health Management (PHM)</i>, Oct. 2008, doi: 10.1109/PHM.2008.4711414.",
        "[15] J. Hang et al., \"Design and simulation of large flowrate fuel metering valve of aero engine based on AMESim,\" in <i>Proc. 15th IEEE Conf. Ind. Electron. Appl. (ICIEA)</i>, 2020, pp. 1932–1937.",
        "[16] Y. Zhou et al., \"Mathematical modeling on PM pressure in factory testing for the main fuel pump regulator of an aero-engine,\" in <i>2025 Global Reliab. PHM Conf. (PHM-Xi'an)</i>, 2025, doi: 10.1109/PHM-XIAN66756.2025.11427662.",
        "[17] A. P. Dempster, \"Upper and lower probabilities induced by a multivalued mapping,\" <i>Ann. Math. Stat.</i>, vol. 38, no. 2, pp. 325–339, 1967.",
        "[18] G. Shafer, <i>A Mathematical Theory of Evidence</i>. Princeton, NJ, USA: Princeton Univ. Press, 1976.",
        "[19] R. R. Yager, \"On the Dempster–Shafer framework and new combination rules,\" <i>Inf. Sci.</i>, vol. 41, no. 2, pp. 93–137, 1987, doi: 10.1016/0020-0255(87)90007-7.",
        "[20] C. K. Murphy, \"Combining belief functions when evidence conflicts,\" <i>Decis. Support Syst.</i>, vol. 29, no. 1, pp. 1–9, 2000, doi: 10.1016/S0167-9236(99)00084-6.",
        "[21] F. T. Liu, K. M. Ting, and Z.-H. Zhou, \"Isolation Forest,\" in <i>Proc. 8th IEEE Int. Conf. Data Mining (ICDM)</i>, 2008, pp. 413–422, doi: 10.1109/ICDM.2008.17.",
        "[22] C. Guo, G. Pleiss, Y. Sun, and K. Q. Weinberger, \"On calibration of modern neural networks,\" in <i>Proc. 34th Int. Conf. Mach. Learn. (ICML)</i>, 2017, pp. 1321–1330.",
        "[23] A. Niculescu-Mizil and R. Caruana, \"Predicting good probabilities with supervised learning,\" in <i>Proc. 22nd Int. Conf. Mach. Learn. (ICML)</i>, 2005, pp. 625–632.",
        "[24] RQ-4 Dragonfly Contributors, <i>RQ-4 Dragonfly: AE330 Compression-Ignition Engine Unscented Kalman Filter Health Monitor (DroneCAN v0 / Rust)</i>, Open-source Apache-2.0 Reference Repository, 2025.",
    ]
    for ri, r in enumerate(refs):
        story.append(Paragraph(r, s_bib))

    doc.build(story)
    shutil.copy2(OUT_PDF, OUT_PDF_ALIAS)
    print(f"Built full dense IEEE PDF: {OUT_PDF} and {OUT_PDF_ALIAS}")


if __name__ == "__main__":
    build_paper()
