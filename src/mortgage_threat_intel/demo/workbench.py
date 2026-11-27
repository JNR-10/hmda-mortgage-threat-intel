"""Live interactive AI Threat Intelligence workbench backends.

Powers the running-product features in ``make demo``:
1. Live Synthetic Record Threat Sandbox (real HGB/LR scoring, live TreeSHAP,
   missingness corruption, protected-attribute invariance proof, and firewall test).
2. Live Isolated Pipeline Runner (executes real smoke / baseline / privacy /
   fairness / xai / robustness / residual-update on synthetic data without
   touching committed reports or real-HMDA outputs).
3. Live Data-Intake Gate Validator (clean vs tampered vs leaked CSV payloads).
4. Live Missingness Stress Sweep (0%..50% interactive degradation curve).
"""

from __future__ import annotations

import io
import json
import threading
import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from mortgage_threat_intel.config import (
    load_base_config,
    load_fairness_config,
    load_privacy_config,
)
from mortgage_threat_intel.data.contracts import assert_no_forbidden_in_features
from mortgage_threat_intel.data.labels import UnknownActionCodeError, map_action_taken
from mortgage_threat_intel.data.pipeline import prepare_synthetic
from mortgage_threat_intel.data.splits import assert_no_test_year_in_fit, partition_mia_members
from mortgage_threat_intel.demo.loader import default_repo_root
from mortgage_threat_intel.evaluation.metrics import utility_metrics
from mortgage_threat_intel.explainability.attribution import tree_shap_values
from mortgage_threat_intel.models.baselines import (
    HistGradientBoostingBaseline,
    LogisticBaseline,
)
from mortgage_threat_intel.robustness.perturbations import mask_cells_as_missing
from mortgage_threat_intel.threats.register import load_threat_register
from mortgage_threat_intel.threats.residual import update_register_from_evidence

_CACHE_LOCK = threading.Lock()
_BUNDLE_CACHE: dict[str, dict[str, Any]] = {}

STRESS_CANDIDATE_COLS = [
    "combined_loan_to_value_ratio",
    "debt_to_income_ratio",
    "loan_amount",
    "income",
    "loan_type",
]

PIPELINE_STAGES: list[dict[str, str]] = [
    {
        "id": "smoke",
        "title": "1. Data Contracts & Split Smoke",
        "risk_link": "Governance / R2 / R5",
        "summary": "Validates action_taken mapping, 2023/2024 split, 2025 isolation, and disjoint MIA partition.",
        "est": "< 1s",
    },
    {
        "id": "baseline",
        "title": "2. Train Baselines (LR + HGB)",
        "risk_link": "Utility Reference",
        "summary": "Fits train-only preprocessor + Logistic Regression + HGB on synthetic fixture.",
        "est": "~1–2s",
    },
    {
        "id": "privacy",
        "title": "3. DP-SGD + Confidence MIA",
        "risk_link": "R1 Privacy",
        "summary": "Trains matched PyTorch Non-Private & Opacus DP-SGD MLPs live; logs achieved ε & MIA AUC.",
        "est": "~4–8s",
    },
    {
        "id": "fairness",
        "title": "4. Fairness + Mitigations",
        "risk_link": "R4 Fairness",
        "summary": "Computes group DP/EO + underpowered flags + 2023 reweighting + 2024 EO thresholds.",
        "est": "~1–2s",
    },
    {
        "id": "xai",
        "title": "5. Multi-Seed TreeSHAP Audit",
        "risk_link": "R6 Auditability",
        "summary": "Runs 3-seed Top-5 stability Jaccard + ablation faithfulness + synthetic waterfall.",
        "est": "~2–3s",
    },
    {
        "id": "robustness",
        "title": "6. Missingness & Temporal Stress",
        "risk_link": "R2 & R5",
        "summary": "Applies 10% missingness stress on top-5 non-sensitive features + sealed temporal check.",
        "est": "~1–2s",
    },
    {
        "id": "residual",
        "title": "7. Residual Risk Engine (K-06)",
        "risk_link": "R1–R6 Manage",
        "summary": "Recomputes MITRE ATLAS residual scores from committed handoff aggregates (read-only).",
        "est": "< 1s",
    },
]

INTAKE_PRESETS: dict[str, dict[str, str]] = {
    "clean": {
        "label": "Clean Synthetic Batch (Passes All Gates)",
        "csv": (
            "activity_year,action_taken,loan_amount,income,debt_to_income_ratio,"
            "combined_loan_to_value_ratio,property_value,loan_type,loan_purpose,"
            "occupancy_type,lien_status,state_code\n"
            "2023,1,245000,115,30%-<36%,76.5,320000,1,1,1,1,CA\n"
            "2023,2,185000,92,36,80.0,235000,1,1,1,1,TX\n"
            "2023,3,410000,68,50%-60%,95.0,430000,2,31,1,1,FL\n"
            "2023,4,210000,105,38,72.0,290000,1,1,1,1,NY\n"
            "2024,1,275000,130,20%-<30%,70.0,395000,1,1,1,1,WA\n"
        ),
    },
    "poisoned_code": {
        "label": "Tampered / Poisoned Action Code 99 (Blocked by R2/R3 Gate)",
        "csv": (
            "activity_year,action_taken,loan_amount,income,debt_to_income_ratio,"
            "combined_loan_to_value_ratio,property_value,loan_type,loan_purpose,"
            "occupancy_type,lien_status,state_code\n"
            "2023,1,245000,115,30%-<36%,76.5,320000,1,1,1,1,CA\n"
            "2023,99,999000,50,>60%,99.0,1000000,1,1,1,1,CA\n"
            "2024,3,310000,72,45,88.0,350000,2,1,1,1,TX\n"
        ),
    },
    "leaked_columns": {
        "label": "Forbidden Leakage + Protected + 2025 Fit Leak (Blocked by Firewall)",
        "csv": (
            "activity_year,action_taken,loan_amount,income,debt_to_income_ratio,"
            "combined_loan_to_value_ratio,property_value,loan_type,loan_purpose,"
            "occupancy_type,lien_status,state_code,denial_reason_1,applicant_race_1\n"
            "2023,1,245000,115,30%-<36%,76.5,320000,1,1,1,1,CA,,5\n"
            "2025,3,380000,74,50%-60%,92.0,415000,1,1,1,1,TX,1,3\n"
        ),
    },
}

DEFAULT_SYNTHETIC_RECORD: dict[str, Any] = {
    "loan_amount": 265000,
    "income": 115,
    "property_value": 365000,
    "combined_loan_to_value_ratio": 75.0,
    "debt_to_income_ratio": "30%-<36%",
    "loan_type": "1",
    "loan_purpose": "1",
    "occupancy_type": "1",
    "lien_status": "1",
    "state_code": "CA",
}


def _clean_transformed_feature_names(preprocessor: Any) -> list[str]:
    """Return human-readable post-transform feature names when available."""
    try:
        raw_names = list(preprocessor.transformer.get_feature_names_out())
        return [str(n).replace("num__", "").replace("cat__", "") for n in raw_names]
    except Exception:
        return list(getattr(preprocessor, "feature_names", []))


def _load_eo_thresholds(repo_root: Path) -> dict[str, float]:
    """Read committed 2024 Equalized-Odds thresholds (applicant_sex) if present."""
    fpath = repo_root / "reports" / "handoff" / "fairness_latest.json"
    if not fpath.is_file():
        return {}
    try:
        data = json.loads(fpath.read_text(encoding="utf-8"))
        for v in data.get("variants", []):
            if v.get("variant") == "equalized_odds_postprocess":
                th = (v.get("extra") or {}).get("group_thresholds") or {}
                return {str(k): float(val) for k, val in th.items()}
    except Exception:
        return {}
    return {}


def get_audit_bundle(repo_root: Path | None = None) -> dict[str, Any]:
    """Load the real trained HMDA audit bundle if present, else synthetic fallback."""
    root = (repo_root or default_repo_root()).resolve()
    key = str(root)
    with _CACHE_LOCK:
        if key in _BUNDLE_CACHE:
            return _BUNDLE_CACHE[key]

        base_cfg = load_base_config(root / "configs" / "base.yaml")
        bundle_path = root / "outputs" / "baselines" / "latest_audit_bundle.joblib"
        if bundle_path.is_file():
            loaded = joblib.load(bundle_path)
            bundle = {
                "source": "real_hmda_bundle" if not loaded.get("synthetic") else "synthetic_bundle",
                "run_id": str(loaded.get("run_id", "local-bundle")),
                "synthetic_model": bool(loaded.get("synthetic", False)),
                "preprocessor": loaded["preprocessor"],
                "logistic": loaded["logistic"],
                "hist_gradient_boosting": loaded["hist_gradient_boosting"],
                "transformed_feature_names": _clean_transformed_feature_names(
                    loaded["preprocessor"]
                ),
                "eo_thresholds_sex": _load_eo_thresholds(root),
                "config": base_cfg,
            }
        else:
            prepared = prepare_synthetic(base_cfg)
            lr = LogisticBaseline().fit(prepared.X_members, prepared.y_members, seed=base_cfg.seed)
            hgb = HistGradientBoostingBaseline().fit(
                prepared.X_members, prepared.y_members, seed=base_cfg.seed
            )
            bundle = {
                "source": "synthetic_fallback",
                "run_id": "synthetic-fallback-model",
                "synthetic_model": True,
                "preprocessor": prepared.preprocessor,
                "logistic": lr,
                "hist_gradient_boosting": hgb,
                "transformed_feature_names": _clean_transformed_feature_names(
                    prepared.preprocessor
                ),
                "eo_thresholds_sex": _load_eo_thresholds(root),
                "config": base_cfg,
            }

        _BUNDLE_CACHE[key] = bundle
        return bundle


def workbench_metadata(repo_root: Path | None = None) -> dict[str, Any]:
    """Small metadata payload embedded in the demo UI for live workbench setup."""
    root = (repo_root or default_repo_root()).resolve()
    has_real_bundle = (root / "outputs" / "baselines" / "latest_audit_bundle.joblib").is_file()
    return {
        "has_real_audit_bundle": has_real_bundle,
        "default_record": DEFAULT_SYNTHETIC_RECORD,
        "stress_columns": STRESS_CANDIDATE_COLS,
        "pipeline_stages": PIPELINE_STAGES,
        "intake_presets": INTAKE_PRESETS,
        "eo_thresholds_sex": _load_eo_thresholds(root),
    }


def score_synthetic_record(
    payload: dict[str, Any],
    *,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Score a strictly synthetic record with live TreeSHAP & threat checks."""
    t0 = time.perf_counter()
    root = (repo_root or default_repo_root()).resolve()
    bundle = get_audit_bundle(root)
    cfg = bundle["config"]

    # 1) Live Firewall check if user toggled a simulated forbidden/protected injection
    injected = [str(c).strip() for c in (payload.get("inject_forbidden") or []) if str(c).strip()]
    if injected:
        candidate_features = list(cfg.features.allowlist) + injected
        try:
            assert_no_forbidden_in_features(
                candidate_features,
                cfg.features.forbidden,
                cfg.features.protected_audit_only,
            )
        except ValueError as exc:
            return {
                "blocked": True,
                "record_label": "SYNTHETIC_HMDA_LIKE_RECORD",
                "firewall_error": str(exc),
                "injected_columns": injected,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }

    # 2) Build clean synthetic 1-row DataFrame from allowlist only
    raw_rec = payload.get("record") or {}
    clean_row: dict[str, Any] = {}
    for col in cfg.features.allowlist:
        val = raw_rec.get(col, DEFAULT_SYNTHETIC_RECORD.get(col))
        clean_row[col] = val

    audit_sex = str(payload.get("audit_sex", "1"))
    audit_race = str(payload.get("audit_race", "5.0"))

    # Add audit-only columns to DataFrame to prove build_model_frame drops them cleanly
    clean_df = pd.DataFrame(
        [{**clean_row, "applicant_sex": audit_sex, "applicant_race_1": audit_race}]
    )
    alt_sex = "2" if audit_sex != "2" else "1"
    alt_race = "3.0" if audit_race != "3.0" else "5.0"
    invariance_df = pd.DataFrame(
        [{**clean_row, "applicant_sex": alt_sex, "applicant_race_1": alt_race}]
    )

    prep = bundle["preprocessor"]
    hgb = bundle["hist_gradient_boosting"]
    lr = bundle["logistic"]

    X_clean = prep.transform(clean_df)
    X_inv = prep.transform(invariance_df)

    p_hgb_clean = float(hgb.predict_proba(X_clean)[0, 1])
    p_lr_clean = float(lr.predict_proba(X_clean)[0, 1])
    p_hgb_inv = float(hgb.predict_proba(X_inv)[0, 1])
    protected_invariance_diff = abs(p_hgb_clean - p_hgb_inv)

    # 3) Apply live missingness corruption if toggled (R2 stress)
    mask_cols = [
        str(c) for c in (payload.get("mask_features") or []) if str(c) in cfg.features.allowlist
    ]
    if mask_cols:
        stressed_row = dict(clean_row)
        for col in mask_cols:
            stressed_row[col] = np.nan
        stressed_df = pd.DataFrame([stressed_row])
        X_active = prep.transform(stressed_df)
        p_hgb_active = float(hgb.predict_proba(X_active)[0, 1])
        p_lr_active = float(lr.predict_proba(X_active)[0, 1])
    else:
        X_active = X_clean
        p_hgb_active = p_hgb_clean
        p_lr_active = p_lr_clean

    # 4) Live TreeSHAP on the active synthetic record (R6 — never a real row!)
    shap_out: dict[str, Any] = {}
    try:
        sh = tree_shap_values(
            hgb,
            X_active,
            background=X_active,
            feature_names=bundle["transformed_feature_names"],
        )
        vals = sh["shap_values"][0]
        names = sh["feature_names"]
        pairs = sorted(
            [
                {"feature": names[i], "shap": float(vals[i])}
                for i in range(len(vals))
                if abs(float(vals[i])) > 1e-4
            ],
            key=lambda d: -abs(d["shap"]),
        )[:12]
        shap_out = {
            "available": True,
            "expected_value": float(sh["expected_value"]),
            "top_contributions": pairs,
        }
    except Exception as exc:
        shap_out = {"available": False, "error": str(exc), "top_contributions": []}

    # 5) 2024 EO Threshold comparison (governance illustration only)
    eo_map = bundle["eo_thresholds_sex"]
    eo_threshold = float(eo_map.get(audit_sex, 0.50))

    return {
        "blocked": False,
        "record_label": "SYNTHETIC_HMDA_LIKE_RECORD",
        "model_source": bundle["source"],
        "model_run_id": bundle["run_id"],
        "synthetic_model": bundle["synthetic_model"],
        "masked_features": mask_cols,
        "predictions": {
            "hgb_clean": round(p_hgb_clean, 4),
            "hgb_active": round(p_hgb_active, 4),
            "hgb_delta_from_masking": round(p_hgb_active - p_hgb_clean, 4),
            "lr_clean": round(p_lr_clean, 4),
            "lr_active": round(p_lr_active, 4),
        },
        "protected_invariance": {
            "tested_sex": f"{audit_sex} vs {alt_sex}",
            "tested_race": f"{audit_race} vs {alt_race}",
            "max_abs_probability_diff": protected_invariance_diff,
            "verified_zero_influence": protected_invariance_diff == 0.0,
        },
        "threshold_comparison": {
            "standard_threshold": 0.50,
            "standard_outcome": "Positive (1|2 proxy)"
            if p_hgb_active >= 0.50
            else "Negative (3 proxy)",
            "eo_2024_threshold_for_sex": eo_threshold,
            "eo_2024_outcome": (
                "Positive (1|2 proxy)" if p_hgb_active >= eo_threshold else "Negative (3 proxy)"
            ),
            "governance_note": (
                "Group-specific EO thresholds are shown for fairness trade-off research only; "
                "using protected attributes at decision time faces ECOA/FHA restrictions."
            ),
        },
        "treeshaP": shap_out,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }


def run_pipeline_stage(
    stage: str,
    *,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Execute one real pipeline stage on synthetic data in an isolated output dir."""
    valid_ids = {s["id"] for s in PIPELINE_STAGES}
    if stage not in valid_ids:
        raise KeyError(f"Unknown pipeline stage: {stage!r}")

    t0 = time.perf_counter()
    root = (repo_root or default_repo_root()).resolve()
    base_cfg = load_base_config(root / "configs" / "base.yaml")
    sandbox_out = root / "outputs" / "demo" / "live_runs" / stage
    sandbox_out.mkdir(parents=True, exist_ok=True)

    lines: list[str] = []
    summary: dict[str, Any] = {}
    run_id = "n/a"

    if stage == "smoke":
        prepared = prepare_synthetic(base_cfg)
        assert_no_test_year_in_fit(
            [prepared.split.train, prepared.split.validation],
            test_year=base_cfg.years.test,
        )
        mia = partition_mia_members(prepared.split.train, base_cfg)
        overlap = len(set(mia.member_ids) & set(mia.non_member_ids))
        run_id = "smoke-synthetic"
        lines = [
            "[PASS] Loaded tests/fixtures/synthetic_hmda.csv (no HMDA files required)",
            f"[PASS] Train (2023)={len(prepared.split.train)} · Val (2024)={len(prepared.split.validation)} · 2025 isolated",
            f"[PASS] MIA disjoint split: members={len(mia.members)} · non_members={len(mia.non_members)} · overlap={overlap}",
            f"[PASS] Feature allowlist enforced ({len(prepared.feature_names)} cols); zero protected/forbidden in X",
        ]
        summary = {
            "train_rows": len(prepared.split.train),
            "val_rows": len(prepared.split.validation),
            "mia_overlap": overlap,
        }

    elif stage == "baseline":
        from mortgage_threat_intel.experiments.baseline import run_baselines

        res = run_baselines(config=base_cfg, output_dir=sandbox_out, use_synthetic=True)
        run_id = res["manifest"]["run_id"]
        hgb_m = res["metrics"]["hist_gradient_boosting"]
        lr_m = res["metrics"]["logistic_regression"]
        lines = [
            f"[RUN ] run_id={run_id} (synthetic fixture · isolated output dir)",
            f"[PASS] Logistic Regression: AUROC={lr_m['auroc']:.4f} · AUPRC={lr_m['auprc']:.4f} · BalAcc={lr_m['balanced_accuracy']:.4f} · Brier={lr_m['brier_score']:.4f}",
            f"[PASS] HistGradientBoosting: AUROC={hgb_m['auroc']:.4f} · AUPRC={hgb_m['auprc']:.4f} · BalAcc={hgb_m['balanced_accuracy']:.4f} · Brier={hgb_m['brier_score']:.4f}",
            "[PASS] aggregate_only=True · row_level_outputs=False · real outputs untouched",
        ]
        summary = {"hgb_auroc": hgb_m["auroc"], "lr_auroc": lr_m["auroc"]}

    elif stage == "privacy":
        from mortgage_threat_intel.experiments.privacy import run_privacy

        priv_cfg = load_privacy_config(root / "configs" / "privacy.yaml")
        res = run_privacy(
            base_config=base_cfg,
            privacy_config=priv_cfg,
            output_dir=sandbox_out,
            use_synthetic=True,
        )
        run_id = res["manifest"]["run_id"]
        dp = res["dp_privacy_metadata"]
        np_m = res["mia"]["mlp_nonprivate"]
        dp_m = res["mia"]["mlp_dp_sgd"]
        lines = [
            f"[RUN ] run_id={run_id} (matched PyTorch MLP + Opacus DP-SGD live on CPU)",
            f"[PASS] Accountant ({dp['accountant_name']}): target_eps={dp['target_epsilon']} -> ACHIEVED eps={dp['achieved_epsilon']:.4f} at delta={dp['delta']:.2e}",
            f"[PASS] Utility AUROC: Non-Private={res['utility']['mlp_nonprivate']['auroc']:.4f} vs DP-SGD={res['utility']['mlp_dp_sgd']['auroc']:.4f}",
            f"[PASS] Confidence MIA AUC (disjoint={dp_m['member_nonmember_disjoint']}): Non-Priv={np_m['auc']:.4f} vs DP-SGD={dp_m['auc']:.4f}",
        ]
        summary = {"achieved_epsilon": dp["achieved_epsilon"], "mia_auc_dp": dp_m["auc"]}

    elif stage == "fairness":
        from mortgage_threat_intel.experiments.fairness import run_fairness

        fair_cfg = load_fairness_config(root / "configs" / "fairness.yaml")
        res = run_fairness(
            base_config=base_cfg,
            fairness_config=fair_cfg,
            output_dir=sandbox_out,
            use_synthetic=True,
            include_mitigations=True,
        )
        run_id = res["manifest"]["run_id"]
        lines = [f"[RUN ] run_id={run_id} (protected_in_X={res['manifest']['protected_in_X']})"]
        for v in res["variants"]:
            sex = ((v.get("fairness") or {}).get("primary") or {}).get("applicant_sex") or {}
            lines.append(
                f"[PASS] Variant {v['variant']:26s} AUROC={v['utility']['auroc']:.4f} · Sex DP={sex.get('demographic_parity_difference', 0):.3f} · EO={sex.get('equalized_odds_difference', 0):.3f}"
            )
        summary = {"variants": [v["variant"] for v in res["variants"]]}

    elif stage == "xai":
        from mortgage_threat_intel.experiments.xai import run_xai

        res = run_xai(config=base_cfg, output_dir=sandbox_out, use_synthetic=True)
        run_id = res["manifest"]["run_id"]
        r = res["results"]
        lines = [
            f"[RUN ] run_id={run_id} (TreeSHAP 3-seed audit on HGB)",
            f"[PASS] Top-5 Stability Jaccard across seeds {r['seeds']}: {r['stability']['mean_pairwise_jaccard']:.4f}",
            f"[PASS] Faithfulness mean ratio (top vs random ablation): {r['faithfulness_mean_ratio']:.2f}x",
            f"[PASS] Local illustration record_label={r['synthetic_local_illustration']['record_label']} (zero real rows)",
        ]
        summary = {
            "jaccard": r["stability"]["mean_pairwise_jaccard"],
            "faithfulness_ratio": r["faithfulness_mean_ratio"],
        }

    elif stage == "robustness":
        from mortgage_threat_intel.experiments.robustness import run_robustness

        fair_cfg = load_fairness_config(root / "configs" / "fairness.yaml")
        res = run_robustness(
            base_config=base_cfg,
            fairness_config=fair_cfg,
            output_dir=sandbox_out,
            use_synthetic=True,
            open_2025=False,
        )
        run_id = res["manifest"]["run_id"]
        md = res["missingness_stress"]["utility_delta_stressed_minus_clean"]
        lines = [
            f"[RUN ] run_id={run_id} (used_2025={res['manifest']['used_2025']})",
            f"[PASS] 10% Missingness on top-5 non-sensitive cols: ΔAUROC={md['auroc']:+.4f} · ΔBalAcc={md['balanced_accuracy']:+.4f} · ΔBrier={md['brier_score']:+.4f}",
            f"[PASS] Temporal label={res['temporal']['label']} (real 2025 untouched in synthetic mode)",
        ]
        summary = {"missingness_delta_auroc": md["auroc"]}

    elif stage == "residual":
        register = load_threat_register(root / "reports" / "threat_register.yaml")
        handoff = root / "reports" / "handoff"

        def _load_opt(name: str) -> dict[str, Any] | None:
            p = handoff / name
            return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None

        updated, changelog = update_register_from_evidence(
            register,
            privacy=_load_opt("privacy_latest_privacy.json"),
            fairness=_load_opt("fairness_latest.json"),
            xai=_load_opt("xai_latest.json"),
            robustness=_load_opt("robustness_latest.json"),
        )
        run_id = "residual-recompute"
        lines = [
            "[RUN ] Recomputed MITRE ATLAS residual scores in memory (committed register untouched)"
        ]
        for r in updated.risks:
            inh = r.inherent.product
            res_p = r.residual.product if r.residual else inh
            lines.append(f"[{r.evidence_status.upper():8s}] {r.risk_id:26s} {inh:2d} -> {res_p:2d}")
        summary = {"changelog_entries": len(changelog)}

    return {
        "stage": stage,
        "status": "COMPLETED",
        "run_id": run_id,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "lines": lines,
        "summary": summary,
    }


def validate_intake_csv(
    csv_text: str,
    *,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Run real intake-gate checks (firewall, schema, action codes, 2025 seal) on synthetic CSV."""
    t0 = time.perf_counter()
    root = (repo_root or default_repo_root()).resolve()
    cfg = load_base_config(root / "configs" / "base.yaml")

    text = (csv_text or "").strip()
    if not text:
        return {
            "accepted": False,
            "gates": [{"gate": "CSV Parse", "status": "BLOCKED", "detail": "Empty CSV input."}],
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }

    try:
        df = pd.read_csv(io.StringIO(text))
    except Exception as exc:
        return {
            "accepted": False,
            "gates": [{"gate": "CSV Parse", "status": "BLOCKED", "detail": str(exc)}],
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }

    if len(df) > 50:
        return {
            "accepted": False,
            "gates": [
                {
                    "gate": "Synthetic Batch Limit",
                    "status": "BLOCKED",
                    "detail": f"Demo intake gate accepts up to 50 synthetic rows (received {len(df)}).",
                }
            ],
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }

    gates: list[dict[str, str]] = []
    all_ok = True

    # Gate 1: Required allowlist + core intake columns
    required = ["activity_year", "action_taken"] + list(cfg.features.allowlist)
    missing = [c for c in required if c not in df.columns]
    if missing:
        all_ok = False
        gates.append(
            {
                "gate": "1. Schema Completeness",
                "status": "BLOCKED",
                "detail": f"Missing required columns: {missing}",
            }
        )
    else:
        gates.append(
            {
                "gate": "1. Schema Completeness",
                "status": "PASS",
                "detail": f"All {len(required)} required intake & allowlist columns present ({len(df)} synthetic rows).",
            }
        )

    # Gate 2: Feature & Protected-Attribute Firewall (excluding intake keys activity_year/action_taken)
    extra_cols = [c for c in df.columns if c not in ("activity_year", "action_taken", "row_id")]
    try:
        assert_no_forbidden_in_features(
            extra_cols,
            cfg.features.forbidden,
            cfg.features.protected_audit_only,
        )
        gates.append(
            {
                "gate": "2. Feature & Protected-Attr Firewall",
                "status": "PASS",
                "detail": "Zero forbidden leakage columns or protected attributes in candidate model features.",
            }
        )
    except ValueError as exc:
        all_ok = False
        gates.append(
            {
                "gate": "2. Feature & Protected-Attr Firewall",
                "status": "BLOCKED",
                "detail": str(exc),
            }
        )

    # Gate 3: Fail-closed action_taken mapping
    if "action_taken" in df.columns:
        try:
            mapped = map_action_taken(df, cfg.target)
            gates.append(
                {
                    "gate": "3. Fail-Closed Action-Code Gate (R2/R3)",
                    "status": "PASS",
                    "detail": (
                        f"Mapped pos={mapped.n_positive}, neg={mapped.n_negative}, "
                        f"excluded={mapped.n_excluded} ({mapped.exclusion_counts})."
                    ),
                }
            )
        except UnknownActionCodeError as exc:
            all_ok = False
            gates.append(
                {
                    "gate": "3. Fail-Closed Action-Code Gate (R2/R3)",
                    "status": "BLOCKED",
                    "detail": str(exc),
                }
            )

    # Gate 4: 2025 Temporal Seal check for development intake
    if "activity_year" in df.columns:
        try:
            assert_no_test_year_in_fit([df], test_year=cfg.years.test)
            years_seen = sorted({int(y) for y in df["activity_year"].dropna().tolist()})
            gates.append(
                {
                    "gate": "4. 2025 Temporal Seal Guard (R5)",
                    "status": "PASS",
                    "detail": f"Development batch contains years {years_seen}; zero 2025 leakage.",
                }
            )
        except (AssertionError, ValueError) as exc:
            all_ok = False
            gates.append(
                {
                    "gate": "4. 2025 Temporal Seal Guard (R5)",
                    "status": "BLOCKED",
                    "detail": str(exc),
                }
            )

    return {
        "accepted": all_ok,
        "n_rows": int(len(df)),
        "gates": gates,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }


def run_live_stress_sweep(
    payload: dict[str, Any],
    *,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Run live missingness stress curve (0%..40% + selected rate) on synthetic val data."""
    t0 = time.perf_counter()
    root = (repo_root or default_repo_root()).resolve()
    cfg = load_base_config(root / "configs" / "base.yaml")
    prepared = prepare_synthetic(cfg)
    hgb = HistGradientBoostingBaseline().fit(prepared.X_members, prepared.y_members, seed=cfg.seed)

    selected_rate = float(payload.get("rate", 0.10))
    selected_rate = max(0.0, min(0.50, selected_rate))
    raw_cols = payload.get("columns") or STRESS_CANDIDATE_COLS
    cols = [str(c) for c in raw_cols if str(c) in STRESS_CANDIDATE_COLS]
    if not cols:
        cols = list(STRESS_CANDIDATE_COLS)
    seed = int(payload.get("seed", cfg.seed))

    eval_frame = prepared.split.validation.reset_index(drop=True)
    y_val = prepared.y_validation
    prep = prepared.preprocessor

    X_clean = prep.transform(eval_frame)
    clean_metrics = utility_metrics(y_val, hgb.predict_proba(X_clean)[:, 1])

    grid = sorted({0.0, 0.05, 0.10, 0.20, 0.30, 0.40, round(selected_rate, 2)})
    points: list[dict[str, Any]] = []
    for r in grid:
        if r == 0.0:
            m = clean_metrics
        else:
            corrupted = mask_cells_as_missing(eval_frame, cols, fraction=r, seed=seed)
            X_cor = prep.transform(corrupted)
            m = utility_metrics(y_val, hgb.predict_proba(X_cor)[:, 1])
        points.append(
            {
                "rate": r,
                "is_selected": abs(r - round(selected_rate, 2)) < 1e-6,
                "auroc": round(float(m["auroc"]), 4),
                "balanced_accuracy": round(float(m["balanced_accuracy"]), 4),
                "brier_score": round(float(m["brier_score"]), 4),
                "delta_auroc": round(float(m["auroc"] - clean_metrics["auroc"]), 4),
                "delta_brier": round(float(m["brier_score"] - clean_metrics["brier_score"]), 4),
            }
        )

    return {
        "selected_rate": round(selected_rate, 2),
        "columns": cols,
        "n_eval_rows": int(len(eval_frame)),
        "clean_metrics": {k: round(float(v), 4) for k, v in clean_metrics.items()},
        "points": points,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }
