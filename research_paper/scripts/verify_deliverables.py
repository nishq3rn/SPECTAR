#!/usr/bin/env python3
"""
SPECTAR Deliverable Consistency, LaTeX Syntax, Citation & Metric Verifier.
Checks:
 1. All \\cite{} keys exist in references.bib (and flags unused bib entries).
 2. All \\ref{} / \\eqref{} match \\label{}.
 3. All \\includegraphics{} target files exist cleanly.
 4. Environment & brace balance, no unescaped Markdown (** / `), no unescaped _.
 5. Exact numerical correspondence against research_paper/results/exp*.json.
 6. Zero IEEE Xplore download watermark text present.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEX_PATH = ROOT / "research_paper" / "latex" / "main.tex"
BIB_PATH = ROOT / "research_paper" / "latex" / "references.bib"
RES_DIR = ROOT / "research_paper" / "results"


def verify_latex() -> dict:
    tex = TEX_PATH.read_text()
    bib = BIB_PATH.read_text()

    bib_keys = set(re.findall(r"@\w+\{([^,]+),", bib))
    cited = set()
    for grp in re.findall(r"\\cite\{([^}]+)\}", tex):
        for k in grp.split(","):
            cited.add(k.strip())

    labels = set(re.findall(r"\\label\{([^}]+)\}", tex))
    refs = set(re.findall(r"\\(?:eq)?ref\{([^}]+)\}", tex))
    imgs = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex)
    missing_imgs = [im for im in imgs if not (TEX_PATH.parent / im).exists()]

    bad_under = []
    in_eq = False
    for i, ln in enumerate(tex.splitlines(), 1):
        if any(tag in ln for tag in (r"\begin{align}", r"\begin{equation}", r"\[")):
            in_eq = True
        if any(tag in ln for tag in (r"\end{align}", r"\end{equation}", r"\]")):
            in_eq = False
            continue
        if in_eq or ln.strip().startswith("%"):
            continue
        clean = re.sub(r"\$[^$]+\$", "", ln)
        clean = re.sub(
            r"\\(?:cite|ref|eqref|label|includegraphics|url|bibliographystyle|bibliography)(?:\[[^\]]*\])?\{[^}]+\}",
            "",
            clean,
        )
        clean = re.sub(r"\\(?:begin|end)\{[^\}]+\}", "", clean)
        if re.search(r"(?<!\\)_", clean):
            bad_under.append((i, ln.strip()))

    envs_b = sorted(re.findall(r"\\begin\{(\w+\*?)\}", tex))
    envs_e = sorted(re.findall(r"\\end\{(\w+\*?)\}", tex))

    # Count braces excluding escaped \{ and \}
    tex_nb = tex.replace(r"\{", "").replace(r"\}", "")
    br_delta = tex_nb.count("{") - tex_nb.count("}")

    bad_ctrl = [
        (i, repr(ln))
        for i, ln in enumerate(tex.splitlines(), 1)
        if any(ord(ch) < 32 and ch not in "\t\r" for ch in ln)
    ]
    bad_pct_sec = [
        (i, ln.strip())
        for i, ln in enumerate(tex.splitlines(), 1)
        if ln.strip().startswith(r"\% ")
    ]

    return {
        "cited_count": len(cited),
        "missing_bib": sorted(cited - bib_keys),
        "unused_bib": sorted(bib_keys - cited),
        "missing_refs": sorted(refs - labels),
        "missing_imgs": missing_imgs,
        "envs_match": envs_b == envs_e,
        "braces_delta": br_delta,
        "remaining_backticks": tex.count("`"),
        "remaining_md_bold": tex.count("**"),
        "unescaped_underscores_outside_math": bad_under,
        "control_char_lines": bad_ctrl,
        "escaped_comment_headers": bad_pct_sec,
        "has_watermark": ("Authorized licensed" in tex or "Lovely Professional University. Downloaded" in tex),
    }


def verify_metrics() -> dict:
    tex = TEX_PATH.read_text()
    e1 = json.loads((RES_DIR / "exp1_observer_and_physics.json").read_text())
    e2 = json.loads((RES_DIR / "exp2_leakfree_ae330_ml.json").read_text())
    e3 = json.loads((RES_DIR / "exp3_real_ngafid_and_liuice.json").read_text())

    expected_strings = [
        str(e1["first_law_audit"]["cases"][0]["closure_error_pct"]),  # 6.8 -> 6.80%
        str(e1["first_law_audit"]["cases"][1]["closure_error_pct"]),  # 11.94
        f"{e1['observer_comparison']['FULL_AE330_SENSORS']['all_faults_roc_auc']['thermal_ekf']:.4f}",  # 0.9350
        f"{e1['observer_comparison']['SPARSE_NO_MAP_NO_COOLANT']['all_faults_roc_auc']['thermal_ekf']:.4f}",  # 0.8791
        f"{e1['timing_us']['thermal_ekf_mean_us']:.1f}",  # 99.1
        f"{e2['classifier_comparison']['HistGradientBoosting']['macro_f1']['mean']:.4f}",  # 0.7918
        f"{e2['calibration']['hgb_raw']['expected_calibration_error']:.4f}",  # 0.1138
        f"{e2['calibration']['hgb_isotonic_oof']['expected_calibration_error']:.4f}",  # 0.0281
        f"{e3['ngafid_real_fleet']['static_poh_redline']['roc_auc']:.4f}",  # 0.5412
        f"{e3['ngafid_real_fleet']['physics_conditioned_models']['LogisticRegression']['roc_auc']['mean']:.4f}",  # 0.7378
        f"{e3['liuice_real_hardware_transfer']['unseen_physical_intake_leak_zeroshot']['wltp_f_iml_4mm.csv']['speed_density_maf_residual_roc_auc']:.4f}",  # 0.7807
        f"{e3['liuice_real_hardware_transfer']['unseen_physical_intake_leak_zeroshot']['wltp_f_iml_6mm.csv']['speed_density_maf_residual_roc_auc']:.4f}",  # 0.8608
        f"{e3['domain_and_cmapss']['anomaly_domain_isolation']['isolated_domain_roc_auc']:.4f}",  # 0.7294
        str(e3["domain_and_cmapss"]["quarantined_cmapss_fd001"]["mae_cycles"]),  # 13.09
    ]
    missing = [s for s in expected_strings if s not in tex]
    return {"checked_metrics": len(expected_strings), "missing_from_tex": missing}


if __name__ == "__main__":
    print("=== LATEX SYNTAX & CITATION CHECK ===")
    print(json.dumps(verify_latex(), indent=2))
    print("\n=== METRIC PARITY CHECK ===")
    print(json.dumps(verify_metrics(), indent=2))
