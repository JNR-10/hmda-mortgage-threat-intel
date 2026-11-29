"""Tests for the interactive AI Threat Intelligence demo and live protection probes."""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen

import pytest

from mortgage_threat_intel.demo.guards import PROBE_SPECS, run_guard_probe
from mortgage_threat_intel.demo.loader import load_demo_bundle
from mortgage_threat_intel.demo.render import export_demo_html, render_demo_html
from mortgage_threat_intel.demo.server import _make_handler, serve_demo
from mortgage_threat_intel.demo.workbench import (
    INTAKE_PRESETS,
    run_live_stress_sweep,
    run_pipeline_stage,
    score_synthetic_record,
    validate_intake_csv,
)


def test_load_demo_bundle_contains_aggregates_and_no_local_paths() -> None:
    bundle = load_demo_bundle()
    assert set(bundle["handoff"].keys()) >= {
        "data_profile",
        "baseline",
        "privacy",
        "fairness",
        "xai",
        "robustness",
    }
    assert len(bundle["threat_residual"]["risks"]) == 6
    assert len(bundle["evidence_inventory"]) >= 17
    assert len(bundle["traceability"]) >= 5

    raw = json.dumps(bundle)
    assert "/Users/" not in raw
    # No per-row explanation may reach the bundle (served by /api/bundle).
    assert bundle["handoff"]["xai"]["results"]["synthetic_local_illustration"] is None
    assert '"contributions"' not in raw


def test_render_and_export_demo_html(tmp_path: Path) -> None:
    out = export_demo_html(tmp_path / "demo.html")
    assert out.is_file()
    html = out.read_text(encoding="utf-8")

    # Proxy boundary & governance checks
    assert "OFFLINE HMDA RESEARCH PROXY" in html
    assert "Desktop Underwriter" in html
    assert "SYNTHETIC_HMDA_LIKE_RECORD" in html
    assert "/Users/" not in html

    # All 6 risks present
    for risk_id in (
        "R1_membership_inference",
        "R2_input_integrity",
        "R3_poisoning",
        "R4_unequal_error_rates",
        "R5_temporal_drift",
        "R6_explanation_quality",
    ):
        assert risk_id in html

    # Live-mode rendering also succeeds
    bundle = load_demo_bundle()
    live_html = render_demo_html(bundle, live_mode=True)
    assert '"live_mode": true' in live_html


@pytest.mark.parametrize("spec", PROBE_SPECS, ids=[s["id"] for s in PROBE_SPECS])
def test_all_guard_probes_execute_cleanly(
    spec: dict[str, str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    if spec["id"] == "data_integrity_check":
        monkeypatch.setenv("HMDA_DATA_DIR", str(tmp_path))
    res = run_guard_probe(spec["id"])
    assert res["probe_id"] == spec["id"]
    assert res["status"] in {"PROTECTED", "VERIFIED", "INFO"}
    assert isinstance(res["lines"], list) and len(res["lines"]) >= 2
    assert "/Users/" not in json.dumps(res)


def test_unknown_probe_raises_key_error() -> None:
    with pytest.raises(KeyError):
        run_guard_probe("nonexistent_probe")


def test_demo_server_localhost_only_and_endpoints() -> None:
    with pytest.raises(ValueError, match="localhost"):
        serve_demo(host="0.0.0.0", port=0, open_browser=False)

    repo_root = Path(__file__).resolve().parents[2]
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(repo_root))
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        with urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
            assert resp.status == 200
            body = resp.read().decode("utf-8")
            assert "AI Threat Intelligence Demo" in body

        with urlopen(f"http://127.0.0.1:{port}/api/bundle", timeout=5) as resp:
            assert resp.status == 200
            payload = json.loads(resp.read().decode("utf-8"))
            assert "handoff" in payload

        req = Request(
            f"http://127.0.0.1:{port}/api/probe/forbidden_feature_firewall",
            method="POST",
            data=b"",
        )
        with urlopen(req, timeout=5) as resp:
            assert resp.status == 200
            probe_res = json.loads(resp.read().decode("utf-8"))
            assert probe_res["status"] == "PROTECTED"

        # Live workbench HTTP endpoints
        sb_req = Request(
            f"http://127.0.0.1:{port}/api/sandbox/score",
            method="POST",
            headers={"Content-Type": "application/json"},
            data=json.dumps({"record": {"loan_amount": 250000, "income": 120}}).encode("utf-8"),
        )
        with urlopen(sb_req, timeout=15) as resp:
            assert resp.status == 200
            sb = json.loads(resp.read().decode("utf-8"))
            assert sb["blocked"] is False
            assert sb["protected_invariance"]["verified_zero_influence"] is True

        intake_req = Request(
            f"http://127.0.0.1:{port}/api/intake/validate",
            method="POST",
            headers={"Content-Type": "application/json"},
            data=json.dumps({"csv": INTAKE_PRESETS["poisoned_code"]["csv"]}).encode("utf-8"),
        )
        with urlopen(intake_req, timeout=10) as resp:
            assert resp.status == 200
            iv = json.loads(resp.read().decode("utf-8"))
            assert iv["accepted"] is False
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_workbench_sandbox_invariance_masking_and_firewall() -> None:
    clean = score_synthetic_record(
        {
            "record": {"loan_amount": 240000, "income": 140, "combined_loan_to_value_ratio": 65.0},
            "audit_sex": "1",
            "audit_race": "5.0",
        }
    )
    assert clean["blocked"] is False
    assert clean["record_label"] == "SYNTHETIC_HMDA_LIKE_RECORD"
    assert clean["protected_invariance"]["verified_zero_influence"] is True
    assert 0.0 <= clean["predictions"]["hgb_clean"] <= 1.0
    assert clean["treeshaP"]["available"] is True

    masked = score_synthetic_record(
        {
            "record": {"loan_amount": 240000, "income": 140, "combined_loan_to_value_ratio": 65.0},
            "mask_features": ["combined_loan_to_value_ratio", "debt_to_income_ratio"],
        }
    )
    assert masked["blocked"] is False
    assert masked["masked_features"] == ["combined_loan_to_value_ratio", "debt_to_income_ratio"]

    blocked = score_synthetic_record(
        {
            "record": {"loan_amount": 240000},
            "inject_forbidden": ["denial_reason_1", "action_taken"],
        }
    )
    assert blocked["blocked"] is True
    assert "denial_reason_1" in blocked["firewall_error"]


def test_workbench_intake_gate_and_stress_sweep() -> None:
    ok = validate_intake_csv(INTAKE_PRESETS["clean"]["csv"])
    assert ok["accepted"] is True

    bad_code = validate_intake_csv(INTAKE_PRESETS["poisoned_code"]["csv"])
    assert bad_code["accepted"] is False
    assert any(g["status"] == "BLOCKED" and "99" in g["detail"] for g in bad_code["gates"])

    leaked = validate_intake_csv(INTAKE_PRESETS["leaked_columns"]["csv"])
    assert leaked["accepted"] is False
    assert sum(1 for g in leaked["gates"] if g["status"] == "BLOCKED") >= 2

    sweep = run_live_stress_sweep({"rate": 0.15})
    assert sweep["selected_rate"] == 0.15
    assert any(p["is_selected"] for p in sweep["points"])


def test_workbench_pipeline_stage_smoke_and_residual() -> None:
    smoke = run_pipeline_stage("smoke")
    assert smoke["status"] == "COMPLETED"
    assert smoke["summary"]["mia_overlap"] == 0

    res = run_pipeline_stage("residual")
    assert res["status"] == "COMPLETED"
    assert res["summary"]["changelog_entries"] == 6

    with pytest.raises(KeyError):
        run_pipeline_stage("rm_rf_not_allowed")


def test_workbench_xai_stage_emits_no_row_level_explanation() -> None:
    pytest.importorskip("shap")
    xai = run_pipeline_stage("xai")
    assert xai["status"] == "COMPLETED"
    log = "\n".join(xai["lines"]) if "lines" in xai else json.dumps(xai)
    assert "No per-row explanation" in log
    assert '"contributions"' not in json.dumps(xai)
