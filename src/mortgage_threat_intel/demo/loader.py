"""Load aggregate-only project artifacts into a sanitized demo bundle."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import yaml

from mortgage_threat_intel.config import (
    load_base_config,
    load_fairness_config,
    load_privacy_config,
)


def default_repo_root() -> Path:
    """Resolve repository root from package location."""
    return Path(__file__).resolve().parents[3]


def _sanitize_value(obj: Any, repo_root: Path) -> Any:
    """Strip local user-specific absolute paths defensively."""
    if isinstance(obj, dict):
        return {k: _sanitize_value(v, repo_root) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_value(v, repo_root) for v in obj]
    if isinstance(obj, str):
        s = obj
        for prefix in (str(repo_root.resolve()) + "/", str(repo_root) + "/"):
            if s.startswith(prefix):
                s = s[len(prefix) :]
        norm = s.replace("\\", "/")
        if "/data/raw/" in norm:
            s = "data/raw/" + norm.split("/data/raw/")[-1]
        elif "/Users/" in norm or ":\\Users\\" in s:
            # Never leak host home directories into exported HTML.
            s = Path(norm).name
        return s
    return obj


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else None


def _read_yaml(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data if isinstance(data, dict) else None


def _read_evidence_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return [dict(row) for row in csv.DictReader(f)]


def _build_traceability(handoff: dict[str, dict[str, Any] | None]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    mapping = [
        ("Data profile (2023–2025)", "data_profile.json", handoff.get("data_profile")),
        ("Utility baselines (LR + HGB)", "baseline_latest_metrics.json", handoff.get("baseline")),
        ("Privacy / DP-SGD + MIA", "privacy_latest_privacy.json", handoff.get("privacy")),
        ("Fairness audit + mitigations", "fairness_latest.json", handoff.get("fairness")),
        ("TreeSHAP explainability", "xai_latest.json", handoff.get("xai")),
        ("Missingness + 2025 temporal", "robustness_latest.json", handoff.get("robustness")),
    ]
    for label, filename, payload in mapping:
        if not payload:
            rows.append(
                {
                    "artifact": label,
                    "path": f"reports/handoff/{filename}",
                    "present": False,
                }
            )
            continue
        manifest = payload.get("manifest") or {}
        rows.append(
            {
                "artifact": label,
                "path": f"reports/handoff/{filename}",
                "present": True,
                "run_id": manifest.get("run_id", "n/a (profile)"),
                "timestamp_utc": manifest.get("timestamp_utc", "n/a"),
                "synthetic": manifest.get("synthetic", False),
                "used_2025": manifest.get(
                    "used_2025", manifest.get("used_2025_as_nonmember", False)
                ),
                "aggregate_only": bool(payload.get("aggregate_only", True)),
                "row_level_outputs": bool(payload.get("row_level_outputs", False)),
            }
        )
    return rows


def load_demo_bundle(repo_root: Path | None = None) -> dict[str, Any]:
    """Assemble all aggregate reports, threat registers, and configs for the demo.

    Never reads raw HMDA loan rows, row-level predictions, or model checkpoints.
    """
    root = (repo_root or default_repo_root()).resolve()
    handoff_dir = root / "reports" / "handoff"
    configs_dir = root / "configs"

    base_cfg = load_base_config(configs_dir / "base.yaml")
    privacy_cfg = load_privacy_config(configs_dir / "privacy.yaml")
    fairness_cfg = load_fairness_config(configs_dir / "fairness.yaml")

    handoff = {
        "data_profile": _read_json(handoff_dir / "data_profile.json"),
        "baseline": _read_json(handoff_dir / "baseline_latest_metrics.json"),
        "privacy": _read_json(handoff_dir / "privacy_latest_privacy.json"),
        "fairness": _read_json(handoff_dir / "fairness_latest.json"),
        "xai": _read_json(handoff_dir / "xai_latest.json"),
        "robustness": _read_json(handoff_dir / "robustness_latest.json"),
    }

    threat_initial = _read_yaml(root / "reports" / "threat_register.yaml") or {}
    threat_residual = _read_yaml(root / "reports" / "threat_register_residual.yaml") or {}
    changelog = _read_json(root / "reports" / "residual_risk_changelog.json") or {}
    evidence = _read_evidence_csv(root / "reports" / "evidence_inventory.csv")
    download_manifest = _read_json(root / "data" / "download_manifest.json") or {}
    freeze_present = (root / "docs" / "decisions" / "T-01-2025-protocol-freeze.md").is_file()

    # Trim synthetic local illustration to top 16 non-zero contributions for crisp waterfall.
    xai = handoff.get("xai")
    if isinstance(xai, dict):
        res = xai.get("results") or {}
        synth = res.get("synthetic_local_illustration")
        if isinstance(synth, dict) and isinstance(synth.get("contributions"), list):
            top_c = [c for c in synth["contributions"] if abs(float(c.get("shap", 0.0))) > 1e-4][
                :14
            ]
            synth["top_contributions"] = top_c

    bundle: dict[str, Any] = {
        "aggregate_only": True,
        "row_level_outputs": False,
        "proxy_boundary": (
            "Offline public-HMDA research proxy predicting reported historical "
            "application outcomes (action_taken 1|2 vs 3). Fannie Mae Desktop "
            "Underwriter (DU) is public deployment context only — never accessed, "
            "reproduced, or evaluated. Not creditworthiness, not legal compliance, "
            "not person-level privacy."
        ),
        "protocol_freeze_present": freeze_present,
        "configs": {
            "base": base_cfg.model_dump(mode="json"),
            "privacy": privacy_cfg.model_dump(mode="json"),
            "fairness": fairness_cfg.model_dump(mode="json"),
        },
        "download_manifest": {
            "official_portal": download_manifest.get("official_portal", ""),
            "years": [
                {
                    "year": y.get("year"),
                    "filename": y.get("filename"),
                    "freeze_date": y.get("freeze_date"),
                    "bytes": y.get("bytes"),
                    "sha256": y.get("sha256"),
                    "n_columns": (y.get("header_check") or {}).get("n_columns"),
                    "outcomes_sealed_at_intake": bool(y.get("outcomes_sealed", False)),
                }
                for y in (download_manifest.get("years") or [])
            ],
        },
        "handoff": handoff,
        "threat_initial": threat_initial,
        "threat_residual": threat_residual,
        "residual_changelog": changelog,
        "evidence_inventory": evidence,
        "traceability": _build_traceability(handoff),
    }

    return _sanitize_value(bundle, root)
