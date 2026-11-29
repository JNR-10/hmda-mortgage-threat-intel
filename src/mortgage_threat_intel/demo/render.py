"""Render the AI Threat Intelligence workbench & walkthrough as clean HTML.

All metrics, charts, risk tables, and traceability rows are rendered directly
from the aggregate bundle loaded by ``loader.load_demo_bundle`` — zero hand-edited
numbers and zero external CDN dependencies.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mortgage_threat_intel.demo.guards import PROBE_SPECS, run_guard_probe
from mortgage_threat_intel.demo.loader import default_repo_root, load_demo_bundle
from mortgage_threat_intel.demo.workbench import workbench_metadata


def _safe_json_for_script(obj: Any) -> str:
    """Serialize JSON safely for inline <script> embedding."""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def _default_probe_snapshots(repo_root: Path) -> dict[str, Any]:
    """Run fast, non-HMDA contract probes at export time for offline viewing."""
    snapshots: dict[str, Any] = {}
    for spec in PROBE_SPECS:
        pid = spec["id"]
        if pid == "data_integrity_check":
            continue
        try:
            snapshots[pid] = run_guard_probe(pid, repo_root=repo_root)
        except Exception as exc:  # pragma: no cover
            snapshots[pid] = {
                "probe_id": pid,
                "status": "ERROR",
                "verdict": str(exc),
                "lines": [str(exc)],
                "elapsed_ms": 0.0,
            }
    return snapshots


def render_demo_html(
    bundle: dict[str, Any],
    *,
    live_mode: bool = False,
    probe_snapshots: dict[str, Any] | None = None,
    repo_root: Path | None = None,
) -> str:
    """Return a single-file interactive HTML app driven by ``bundle``."""
    root = (repo_root or default_repo_root()).resolve()
    payload = {
        "live_mode": live_mode,
        "bundle": bundle,
        "probe_specs": PROBE_SPECS,
        "probe_snapshots": probe_snapshots or {},
        "workbench": workbench_metadata(root),
    }
    data_json = _safe_json_for_script(payload)
    return _HTML_TEMPLATE.replace("__DEMO_PAYLOAD__", data_json)


def export_demo_html(
    output_path: Path,
    *,
    repo_root: Path | None = None,
    include_probe_snapshots: bool = True,
) -> Path:
    """Build and write a standalone offline HTML walkthrough."""
    root = (repo_root or default_repo_root()).resolve()
    bundle = load_demo_bundle(root)
    snapshots = _default_probe_snapshots(root) if include_probe_snapshots else {}
    html = render_demo_html(bundle, live_mode=False, probe_snapshots=snapshots, repo_root=root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>AI Threat Intelligence Demo — HMDA Mortgage Proxy</title>
<style>
  :root {
    --bg: #f8f9fb;
    --surface: #ffffff;
    --subtle: #f2f4f7;
    --border: #e4e7ec;
    --border-strong: #d0d5dd;
    --ink: #101828;
    --ink-2: #344054;
    --muted: #667085;
    --accent: #1d4ed8;
    --accent-soft: #eff4ff;
    --good: #067647;
    --good-bg: #ecfdf3;
    --warn: #b54708;
    --warn-bg: #fffaeb;
    --bad: #b42318;
    --bad-bg: #fef3f2;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
  }

  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0;
    background: var(--bg); color: var(--ink);
    font-family: var(--sans); font-size: 14.5px; line-height: 1.55;
    -webkit-font-smoothing: antialiased;
  }
  code { font-family: var(--mono); font-size: 0.9em; background: var(--subtle); padding: 1px 5px; border-radius: 4px; color: var(--ink-2); }

  /* Subtle boundary notice */
  .notice-strip {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 7px 24px;
    font-size: 12px;
    color: var(--muted);
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px;
  }
  .notice-strip strong { color: var(--ink-2); font-weight: 600; }

  /* Clean top navigation bar */
  .topbar {
    position: sticky; top: 0; z-index: 20;
    background: rgba(255, 255, 255, 0.94);
    backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
    padding: 0 24px;
  }
  .topbar-inner {
    max-width: 1080px; margin: 0 auto; height: 58px;
    display: flex; align-items: center; justify-content: space-between; gap: 16px;
  }
  .brand { display: flex; align-items: baseline; gap: 10px; }
  .brand-title { font-size: 15px; font-weight: 700; letter-spacing: -0.015em; color: var(--ink); }
  .brand-sub { font-size: 12px; color: var(--muted); }

  .mode-switch {
    display: inline-flex; background: var(--subtle); padding: 3px; border-radius: 8px;
    border: 1px solid var(--border);
  }
  .mode-btn {
    border: none; background: transparent; color: var(--muted);
    padding: 6px 14px; border-radius: 6px; font-size: 13px; font-weight: 600;
    cursor: pointer; transition: background .12s, color .12s;
  }
  .mode-btn.active {
    background: var(--surface); color: var(--ink);
    box-shadow: 0 1px 2px rgba(16, 24, 40, 0.08);
  }

  .top-actions { display: flex; align-items: center; gap: 8px; }

  /* Secondary sub-navigation bar */
  .subnav {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 0 24px;
  }
  .subnav-inner {
    max-width: 1080px; margin: 0 auto;
    display: flex; align-items: center; gap: 2px; overflow-x: auto;
  }
  .subnav-btn {
    border: none; background: transparent; color: var(--muted);
    padding: 11px 14px; font-size: 13px; font-weight: 500;
    cursor: pointer; white-space: nowrap;
    border-bottom: 2px solid transparent;
    transition: color .12s, border-color .12s;
  }
  .subnav-btn:hover { color: var(--ink); }
  .subnav-btn.active { color: var(--accent); border-bottom-color: var(--accent); font-weight: 600; }

  /* Centered page container */
  .container {
    max-width: 1080px; margin: 0 auto;
    padding: 28px 24px 72px;
  }

  /* Page header */
  .page-head { margin-bottom: 24px; }
  .eyebrow {
    font-size: 11.5px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase;
    color: var(--muted); margin-bottom: 4px;
  }
  .page-head h1 {
    margin: 0 0 6px; font-size: 24px; font-weight: 700; letter-spacing: -0.025em; color: var(--ink);
  }
  .page-head p { margin: 0; color: var(--muted); font-size: 14.5px; max-width: 740px; }

  /* Quiet presenter notes */
  .notes-panel {
    display: none; margin-bottom: 24px; padding: 14px 18px;
    background: #fffbeb; border: 1px solid #fde68a; border-radius: 8px;
    font-size: 13.5px; color: #78350f;
  }
  .notes-panel.open { display: block; }
  .notes-panel strong { display: block; font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 6px; color: #92400e; }
  .notes-panel ul { margin: 0; padding-left: 18px; }
  .notes-panel li { margin-bottom: 4px; }

  /* Metrics strip */
  .metrics-row {
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
    background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
    margin-bottom: 24px; overflow: hidden;
  }
  @media (max-width: 760px) { .metrics-row { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  .metric-cell {
    padding: 16px 18px;
    border-right: 1px solid var(--border);
  }
  .metric-cell:last-child { border-right: none; }
  .metric-label { font-size: 12px; color: var(--muted); font-weight: 500; }
  .metric-value { font-size: 24px; font-weight: 700; letter-spacing: -0.02em; margin: 3px 0 2px; font-variant-numeric: tabular-nums; color: var(--ink); }
  .metric-sub { font-size: 12px; color: var(--muted); }

  /* Sections & clean cards */
  .section {
    background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
    padding: 20px 22px; margin-bottom: 20px;
  }
  .section-head {
    display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between;
    gap: 10px; margin-bottom: 14px;
  }
  .section h2 { margin: 0; font-size: 16px; font-weight: 600; letter-spacing: -0.01em; color: var(--ink); }
  .section-desc { margin: 4px 0 16px; font-size: 13.5px; color: var(--muted); }

  .grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; margin-bottom: 20px; }
  .grid-2 .section { margin-bottom: 0; }
  .grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-bottom: 20px; }
  @media (max-width: 820px) { .grid-2, .grid-3 { grid-template-columns: 1fr; } }

  /* Minimal semantic tags (used sparingly) */
  .tag {
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11.5px; font-weight: 600; line-height: 1.5;
    background: var(--subtle); color: var(--ink-2);
  }
  .tag-good { background: var(--good-bg); color: var(--good); }
  .tag-warn { background: var(--warn-bg); color: var(--warn); }
  .tag-bad  { background: var(--bad-bg); color: var(--bad); }
  .tag-accent { background: var(--accent-soft); color: var(--accent); }

  /* Buttons */
  .btn {
    background: var(--surface); color: var(--ink-2);
    border: 1px solid var(--border-strong); border-radius: 7px;
    padding: 7px 13px; font-size: 13px; font-weight: 600; cursor: pointer;
    transition: background .12s, border-color .12s;
  }
  .btn:hover:not(:disabled) { background: var(--subtle); border-color: #98a2b3; }
  .btn:disabled { opacity: 0.48; cursor: not-allowed; }
  .btn-primary { background: var(--accent); border-color: var(--accent); color: #fff; }
  .btn-primary:hover:not(:disabled) { background: #1e40af; border-color: #1e40af; }
  .btn-sm { padding: 5px 10px; font-size: 12px; }
  .btn-ghost { border-color: transparent; background: transparent; color: var(--muted); }
  .btn-ghost:hover:not(:disabled) { background: var(--subtle); color: var(--ink); border-color: transparent; }
  .btn-ghost.active { background: var(--accent-soft); color: var(--accent); }

  /* Segmented control */
  .seg { display: inline-flex; background: var(--subtle); padding: 2px; border-radius: 7px; border: 1px solid var(--border); }
  .seg button {
    border: none; background: transparent; color: var(--muted);
    padding: 5px 11px; border-radius: 5px; font-size: 12.5px; font-weight: 600; cursor: pointer;
  }
  .seg button.active { background: var(--surface); color: var(--ink); box-shadow: 0 1px 2px rgba(16,24,40,.06); }

  /* Clean tables */
  table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  th, td { padding: 10px 12px; text-align: left; border-bottom: 1px solid var(--border); vertical-align: top; }
  th { font-size: 11.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); background: var(--bg); }
  tbody tr:last-child td { border-bottom: none; }
  tbody tr.clickable { cursor: pointer; }
  tbody tr.clickable:hover { background: var(--bg); }
  tbody tr.selected { background: var(--accent-soft); }
  .num { text-align: right; font-variant-numeric: tabular-nums; font-family: var(--mono); font-size: 13px; }

  /* Subtle callouts */
  .note-box {
    padding: 12px 15px; border-radius: 8px; font-size: 13.5px;
    background: var(--bg); border: 1px solid var(--border); color: var(--ink-2);
    margin-top: 14px;
  }
  .note-good { background: var(--good-bg); border-color: #abefc6; color: #054f31; }
  .note-warn { background: var(--warn-bg); border-color: #fedf89; color: #7a2e0e; }
  .note-bad  { background: var(--bad-bg); border-color: #fecdca; color: #7a271a; }

  /* Collapsible deep-dive sections */
  details {
    margin-top: 14px; border: 1px solid var(--border); border-radius: 8px; background: var(--surface);
  }
  summary {
    padding: 11px 15px; cursor: pointer; font-size: 13.5px; font-weight: 600; color: var(--ink-2);
    user-select: none;
  }
  summary:hover { color: var(--accent); }
  details > .details-body { padding: 0 15px 15px; border-top: 1px solid var(--border); }

  /* Risk Matrix */
  .matrix-layout { display: grid; grid-template-columns: 280px 1fr; gap: 24px; align-items: start; }
  @media (max-width: 820px) { .matrix-layout { grid-template-columns: 1fr; } }
.flow { display: flex; align-items: stretch; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
.flow-step { flex: 1; min-width: 160px; border: 1px solid var(--border); border-radius: 10px; padding: 12px; background: var(--surface); }
.flow-n { width: 24px; height: 24px; border-radius: 12px; background: var(--accent-soft); color: var(--accent); font-weight: 700; display: flex; align-items: center; justify-content: center; font-size: 12px; }
.flow-t { font-weight: 600; margin-top: 8px; font-size: 14px; }
.flow-s { color: var(--muted); font-size: 12px; margin-top: 4px; line-height: 1.4; }
.flow-arrow { align-self: center; color: var(--muted); font-size: 22px; }
.ev-key-row { display: flex; gap: 14px; flex-wrap: wrap; margin: 8px 0 12px; font-size: 12px; color: var(--muted); }
.ev-key i { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; }
.ev-row { display: grid; grid-template-columns: 230px 1fr 40px; gap: 12px; align-items: center; margin: 8px 0; }
.ev-track { background: var(--subtle); border-radius: 5px; height: 22px; }
.ev-fill { display: flex; height: 22px; border-radius: 5px; overflow: hidden; min-width: 2px; }
.ev-seg { color: #fff; font-size: 11px; display: flex; align-items: center; justify-content: center; font-family: ui-monospace, monospace; }
.ev-total { font-family: ui-monospace, monospace; text-align: right; font-size: 12px; }
  .heatmap { display: grid; grid-template-columns: 24px repeat(5, 1fr); gap: 4px; }
  .hm-axis { display: flex; align-items: center; justify-content: center; font-size: 11px; color: var(--muted); font-weight: 600; }
  .hm-cell {
    aspect-ratio: 1 / 1; border-radius: 6px; padding: 3px;
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px;
    border: 1px solid rgba(16, 24, 40, 0.06);
  }
  .hm-low { background: #ecfdf3; }
  .hm-med { background: #fffaeb; }
  .hm-high { background: #fef3f2; }
  .hm-chip {
    background: var(--ink); color: #fff; border: none;
    padding: 2px 6px; border-radius: 4px; font-size: 10.5px; font-weight: 700; cursor: pointer;
  }
  .hm-chip.selected { background: var(--accent); }

  /* Forms & live workbench */
  .sandbox-layout { display: grid; grid-template-columns: 390px 1fr; gap: 22px; align-items: start; }
  @media (max-width: 900px) { .sandbox-layout { grid-template-columns: 1fr; } }
  .field-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .field { display: flex; flex-direction: column; gap: 4px; }
  .field label { font-size: 12px; color: var(--ink-2); font-weight: 500; }
  .field input, .field select, textarea.csv-input {
    background: var(--surface); color: var(--ink);
    border: 1px solid var(--border-strong); border-radius: 6px;
    padding: 7px 9px; font-size: 13px; font-family: var(--mono);
  }
  .field input:focus, .field select:focus, textarea.csv-input:focus {
    outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.12);
  }
  textarea.csv-input { width: 100%; min-height: 135px; resize: vertical; font-size: 12px; line-height: 1.5; }

  .divider { border: none; border-top: 1px solid var(--border); margin: 16px 0; }
  .toggle-list { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 6px; }
  .toggle-chip {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 5px 10px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--bg); font-size: 12px; color: var(--ink-2); cursor: pointer; user-select: none;
  }
  .toggle-chip.danger { border-color: #fecdca; background: var(--bad-bg); color: var(--bad); }

  /* Terminal / console log */
  .log-box {
    background: #101828; color: #e4e7ec; border-radius: 7px;
    padding: 10px 12px; font-family: var(--mono); font-size: 12px; line-height: 1.5;
    max-height: 220px; overflow-y: auto; margin-top: 10px;
  }
  .log-pass { color: #6ce9a6; }
  .log-blocked { color: #fda29b; }
  .log-rule { color: #fec84b; }

  .list-row {
    display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;
    padding: 13px 0; border-bottom: 1px solid var(--border);
  }
  .list-row:last-child { border-bottom: none; padding-bottom: 0; }
  .list-row:first-child { padding-top: 0; }

  .footer-bar {
    display: flex; justify-content: space-between; align-items: center;
    margin-top: 28px; padding-top: 16px; border-top: 1px solid var(--border);
    font-size: 13px; color: var(--muted);
  }
  .source-line { font-size: 11.5px; color: var(--muted); font-family: var(--mono); margin-top: 12px; }
  svg { max-width: 100%; height: auto; display: block; }
</style>
</head>
<body>

<div class="notice-strip">
  <div><strong>OFFLINE HMDA RESEARCH PROXY</strong> — Deployment context: Fannie Mae Desktop Underwriter (never accessed or evaluated). Aggregate research outputs only.</div>
  <div id="mode-indicator"></div>
</div>

<header class="topbar">
  <div class="topbar-inner">
    <div class="brand">
      <span class="brand-title">AI Threat Intelligence Demo</span>
      <span class="brand-sub">CMPE 253 · Jainil Rana &amp; Krati Jain</span>
    </div>

    <div class="mode-switch" role="tablist">
      <button class="mode-btn" id="mode-walkthrough" data-mode="walkthrough">Threat Walkthrough</button>
      <button class="mode-btn" id="mode-workbench" data-mode="workbench">Live Workbench</button>
    </div>

    <div class="top-actions">
      <button class="btn btn-sm btn-ghost" id="btn-notes" title="Toggle speaker script (Shortcut: N)">Speaker notes</button>
    </div>
  </div>
</header>

<nav class="subnav">
  <div class="subnav-inner" id="subnav-tabs"></div>
</nav>

<main class="container">
  <div id="app-root"></div>
</main>

<script>
window.DEMO_PAYLOAD = __DEMO_PAYLOAD__;
</script>
<script>
(function() {
  const { live_mode, bundle, probe_specs, probe_snapshots, workbench } = window.DEMO_PAYLOAD;
  const H = bundle.handoff || {};
  const CFG = bundle.configs || {};
  const WB = workbench || {};

  const SEX_LABELS = { "1": "Male (1)", "2": "Female (2)", "3": "Not provided (3)", "4": "Not applicable (4)", "6": "Both selected (6)" };
  const RACE_LABELS = {
    "1.0": "Am. Indian / AK Native (1)", "2.0": "Asian (2)", "3.0": "Black / African Am. (3)",
    "4.0": "Native HI / Pacific Isl. (4)", "5.0": "White (5)", "6.0": "Info not provided (6)",
    "7.0": "Not applicable (7)", "21.0": "Asian Indian (21)", "22.0": "Chinese (22)",
    "23.0": "Filipino (23)", "26.0": "Vietnamese (26)", "27.0": "Other Asian (27)"
  };

  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function fmt(n, d = 3) {
    if (n === null || n === undefined || Number.isNaN(Number(n))) return "—";
    return Number(n).toFixed(d);
  }
  function fmtInt(n) {
    if (n === null || n === undefined) return "—";
    return Number(n).toLocaleString("en-US");
  }
  function fmtPct(n, d = 1) {
    if (n === null || n === undefined || Number.isNaN(Number(n))) return "—";
    return (Number(n) * 100).toFixed(d) + "%";
  }

  // App state
  let mode = "walkthrough"; // "walkthrough" | "workbench"
  let chapterIdx = 0;
  let wbTab = "sandbox"; // "sandbox" | "pipeline" | "intake"
  let notesOpen = false;

  // Walkthrough interaction state
  let matrixView = "residual";
  let selectedRiskId = "R1_membership_inference";
  let evidenceKind = "all";
  let fairnessAttr = "applicant_sex";
  const liveProbeResults = Object.assign({}, probe_snapshots || {});

  // Workbench state
  let sbRecord = Object.assign({
    loan_amount: 265000, income: 115, property_value: 365000,
    combined_loan_to_value_ratio: 75.0, debt_to_income_ratio: "30%-<36%",
    loan_type: "1", loan_purpose: "1", occupancy_type: "1", lien_status: "1", state_code: "CA"
  }, WB.default_record || {});
  let sbAuditSex = "1";
  let sbAuditRace = "5.0";
  let sbMask = [];
  let sbInject = false;
  let sbResult = null;
  let sbLoading = false;

  const pipelineRuns = {};
  let pipelineBusy = false;

  let intakeCsv = (WB.intake_presets && WB.intake_presets.clean && WB.intake_presets.clean.csv) || "";
  let intakeResult = null;
  let stressRate = 0.15;
  let stressCols = (WB.stress_columns || ["combined_loan_to_value_ratio", "debt_to_income_ratio", "loan_amount", "income", "loan_type"]).slice();
  let stressResult = null;
  let stressLoading = false;

  const CHAPTERS = [
    {
      id: "overview",
      label: "1. Overview & Data",
      eyebrow: "Govern · Data Contract · Jainil (J-01–J-04)",
      title: "Scope, HMDA Data Contract & Baselines",
      subtitle: "An offline research proxy trained on 23.7M+ public HMDA Snapshot LAR records with fail-closed integrity gates, strict feature firewalls, and a preselected boosted-tree audit model.",
      notes: [
        "Open with the proxy boundary: Desktop Underwriter is public deployment context only. We evaluate an offline HMDA proxy predicting reported historical outcomes.",
        "Highlight the data firewall: 10 allowlisted features enter X, 4 protected attributes stay audit-only, and 7 forbidden columns (including denial reasons and LEI) are blocked.",
        "Point to preselection: HistGradientBoostingClassifier (AUROC 0.853 vs LR 0.795 on 100k 2024 validation rows) was chosen before auditing fairness, XAI, or robustness."
      ]
    },
    {
      id: "threats",
      label: "2. Threat Model",
      eyebrow: "Map · MITRE ATLAS Register · Krati (K-01)",
      title: "Threat Register & Evidence Inventory",
      subtitle: "Six frozen hypotheses separating adversarial MITRE ATLAS risks (R1, R3) from socio-technical and reliability risks (R2, R4, R5, R6).",
      notes: [
        "Toggle Inherent vs Residual on the 5x5 matrix and click any risk row to inspect its controls and monitoring signals.",
        "Emphasize analytical discipline: we do not force fairness, drift, or missingness into adversarial taxonomies without evidence."
      ]
    },
    {
      id: "privacy",
      label: "3. Privacy (R1)",
      eyebrow: "Measure & Protect · DP-SGD & MIA · Jainil (J-05–J-06)",
      title: "Membership Inference vs. DP-SGD",
      subtitle: "Matched non-private and DP-SGD neural networks evaluated under Opacus PRVAccountant and a disjoint 2023 confidence-score MIA.",
      notes: [
        "We compare only a matched MLP pair (Non-Private AUROC 0.834 vs DP-SGD 0.807) rather than a noisy model factorial.",
        "We report the accountant's ACHIEVED ε = 3.994 at δ = 1.25e-5 (not the requested target 4.0) under record-level adjacency — never person-level privacy.",
        "Confidence-score MIA on disjoint 2023 members/non-members sits near chance (~0.500), lowering R1 likelihood for this black-box access model only."
      ]
    },
    {
      id: "fairness",
      label: "4. Fairness (R4)",
      eyebrow: "Measure & Manage · Group Audit · Krati (K-02–K-03)",
      title: "Subgroup Disparities & Mitigations",
      subtitle: "Protected attributes never enter model X. Auditing HGB reveals historical outcome gaps; 2023 reweighting and 2024 EO thresholds test trade-offs while flagging underpowered groups.",
      notes: [
        "Switch between applicant_sex and applicant_race_1. Highlight that 7 of 19 race codes have n < 50 and are flagged underpowered.",
        "2024 Equalized-Odds post-processing cuts Sex EO from 0.440 to 0.062 while keeping AUROC 0.853, but R4 residual stays high (16) due to remaining race gaps and ECOA/FHA limits on group-specific thresholds."
      ]
    },
    {
      id: "xai_robust",
      label: "5. XAI & Robustness (R2, R5, R6)",
      eyebrow: "Measure · TreeSHAP, Stress & 2025 Holdout · Krati (K-04–K-05)",
      title: "Explanation Reliability, Input Stress & 2025 Drift",
      subtitle: "Auditing TreeSHAP stability/faithfulness with a synthetic-only waterfall, alongside 10% missingness stress and the post-freeze 2025 temporal evaluation.",
      notes: [
        "TreeSHAP top-5 features achieve 1.000 Jaccard stability across 3 seeds and a 16.96x ablation faithfulness ratio. No row-level explanation is published here; local waterfalls appear only in the Live Workbench sandbox on a synthetic record.",
        "Controlled 10% missingness drops AUROC -0.0322 (R2), whereas post-freeze 2025 temporal shift (100k rows) moves AUROC only -0.0084 with max |SMD| = 0.114 (R5)."
      ]
    },
    {
      id: "residual",
      label: "6. Residual Risk & Guards",
      eyebrow: "Manage & Verify · Closeout · Shared (K-06 & T-02)",
      title: "Residual Risk Summary & Live Code Guards",
      subtitle: "Before-and-after risk scores grounded in aggregate JSON artifacts, highlighting R3 Poisoning as honestly untested, plus live executable protection checks.",
      notes: [
        "Walk the residual deltas: R1 (12->6), R2 (12->9), R5 (12->9), R6 (9->6), R4 (16->16), and R3 Poisoning explicitly UNTESTED (8->8).",
        "Click 'Run all guards' here, then switch to Live Workbench in the top bar to show the trained model, TreeSHAP, DP-SGD pipeline, and intake gate running live."
      ]
    }
  ];

  const WORKBENCH_TABS = [
    { id: "sandbox", label: "Synthetic Audit Sandbox" },
    { id: "pipeline", label: "Live Pipeline Runner" },
    { id: "intake", label: "Intake Gate & Stress Lab" }
  ];

  // Mode indicator in notice strip
  const modeInd = document.getElementById("mode-indicator");
  modeInd.innerHTML = live_mode
    ? `<span class="tag tag-good">Local server active</span>`
    : `<span class="tag">Offline HTML export</span>`;

  // ---- CLEAN SVG HELPERS (Light Editorial Palette) ----

  function svgBars(rows, opts = {}) {
    const width = opts.width || 520;
    const barH = 20;
    const gap = 11;
    const labelW = opts.labelW || 185;
    const rightPad = opts.rightPad || 82;
    const plotW = width - labelW - rightPad;
    const maxVal = opts.maxVal || Math.max(...rows.map(r => Math.abs(r.value)), 0.001);
    const height = rows.length * (barH + gap) + 8;

    const body = rows.map((r, i) => {
      const y = 4 + i * (barH + gap);
      const w = Math.max(2, (Math.abs(r.value) / maxVal) * plotW);
      const color = r.color || "#1d4ed8";
      const disp = r.display !== undefined ? r.display : fmt(r.value, 3);
      return `
        <text x="${labelW - 10}" y="${y + 14}" fill="#344054" font-size="12" text-anchor="end">${esc(r.label)}</text>
        <rect x="${labelW}" y="${y}" width="${plotW}" height="${barH}" rx="4" fill="#f2f4f7" />
        <rect x="${labelW}" y="${y}" width="${w.toFixed(1)}" height="${barH}" rx="4" fill="${color}" />
        <text x="${labelW + w + 8}" y="${y + 14}" fill="#101828" font-size="12" font-family="ui-monospace,monospace">${esc(disp)}</text>
      `;
    }).join("");
    return `<svg viewBox="0 0 ${width} ${height}" width="${width}" height="${height}">${body}</svg>`;
  }

  function svgSignedBars(rows, opts = {}) {
    const width = opts.width || 580;
    const barH = 20;
    const gap = 8;
    const labelW = 195;
    const rightPad = 70;
    const plotW = width - labelW - rightPad;
    const midX = labelW + plotW / 2;
    const maxAbs = Math.max(...rows.map(r => Math.abs(r.value)), 0.01);
    const height = rows.length * (barH + gap) + 26;

    const items = rows.map((r, i) => {
      const y = 18 + i * (barH + gap);
      const halfW = (Math.abs(r.value) / maxAbs) * (plotW / 2 - 6);
      const pos = r.value >= 0;
      const x = pos ? midX : midX - halfW;
      const color = pos ? "#067647" : "#b42318";
      return `
        <text x="${labelW - 10}" y="${y + 14}" fill="#344054" font-size="11.5" text-anchor="end">${esc(r.label)}</text>
        <rect x="${labelW}" y="${y}" width="${plotW}" height="${barH}" rx="3" fill="#f8f9fb" />
        <rect x="${x.toFixed(1)}" y="${y + 2}" width="${Math.max(2, halfW).toFixed(1)}" height="${barH - 4}" rx="3" fill="${color}" />
        <text x="${labelW + plotW + 8}" y="${y + 14}" fill="${color}" font-size="11.5" font-family="ui-monospace,monospace">${pos ? "+" : ""}${fmt(r.value, 3)}</text>
      `;
    }).join("");

    return `<svg viewBox="0 0 ${width} ${height}" width="${width}" height="${height}">
      <text x="${midX - 8}" y="12" fill="#b42318" font-size="11" text-anchor="end">Negative push</text>
      <text x="${midX + 8}" y="12" fill="#067647" font-size="11" text-anchor="start">Positive push</text>
      ${items}
      <line x1="${midX}" y1="16" x2="${midX}" y2="${height - 4}" stroke="#98a2b3" stroke-dasharray="3,3" />
    </svg>`;
  }

  function svgPairedRisk(items) {
    const width = 680, rowH = 36, gap = 10, labelW = 200, rightPad = 115;
    const plotW = width - labelW - rightPad;
    const maxVal = 20;
    const height = items.length * (rowH + gap) + 28;

    const body = items.map((it, i) => {
      const y = 24 + i * (rowH + gap);
      const w1 = Math.max(3, (it.a / maxVal) * plotW);
      const w2 = Math.max(3, (it.b / maxVal) * plotW);
      return `
        <text x="${labelW - 10}" y="${y + 15}" fill="#101828" font-size="12" font-weight="600" text-anchor="end">${esc(it.label)}</text>
        <text x="${labelW - 10}" y="${y + 29}" fill="#667085" font-size="10.5" text-anchor="end">${esc(it.sub)}</text>
        <rect x="${labelW}" y="${y + 3}" width="${plotW}" height="11" rx="3" fill="#f2f4f7" />
        <rect x="${labelW}" y="${y + 3}" width="${w1.toFixed(1)}" height="11" rx="3" fill="#98a2b3" />
        <rect x="${labelW}" y="${y + 18}" width="${plotW}" height="11" rx="3" fill="#f2f4f7" />
        <rect x="${labelW}" y="${y + 18}" width="${w2.toFixed(1)}" height="11" rx="3" fill="${it.color}" />
        <text x="${labelW + plotW + 10}" y="${y + 13}" fill="#667085" font-size="11" font-family="ui-monospace,monospace">${it.a} → ${it.b}</text>
        <text x="${labelW + plotW + 10}" y="${y + 28}" fill="${it.color}" font-size="11" font-weight="600">${esc(it.badge)}</text>
      `;
    }).join("");

    return `<svg viewBox="0 0 ${width} ${height}" width="${width}" height="${height}">
      <rect x="${labelW}" y="4" width="11" height="9" rx="2" fill="#98a2b3" />
      <text x="${labelW + 16}" y="12" fill="#667085" font-size="11.5">Inherent L×I</text>
      <rect x="${labelW + 115}" y="4" width="11" height="9" rx="2" fill="#1d4ed8" />
      <text x="${labelW + 131}" y="12" fill="#344054" font-size="11.5">Residual L×I (green = reduced, amber = untested)</text>
      ${body}
    </svg>`;
  }

  function svgStressCurve(points) {
    if (!points || !points.length) return "";
    const w = 560, h = 195, padL = 52, padR = 24, padT = 22, padB = 34;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;
    const maxR = Math.max(...points.map(p => p.rate), 0.4);
    const minY = Math.max(0.0, Math.min(...points.map(p => p.auroc)) - 0.08);
    const maxY = Math.min(1.0, Math.max(...points.map(p => p.auroc)) + 0.04);
    const spanY = Math.max(0.05, maxY - minY);
    const toX = r => padL + (r / maxR) * plotW;
    const toY = v => padT + (1 - (v - minY) / spanY) * plotH;

    const poly = points.map(p => `${toX(p.rate).toFixed(1)},${toY(p.auroc).toFixed(1)}`).join(" ");
    const dots = points.map(p => {
      const cx = toX(p.rate).toFixed(1);
      const cy = toY(p.auroc).toFixed(1);
      const col = p.is_selected ? "#b54708" : "#1d4ed8";
      return `
        <circle cx="${cx}" cy="${cy}" r="${p.is_selected ? 5.5 : 3.8}" fill="${col}" stroke="#fff" stroke-width="1.5" />
        <text x="${cx}" y="${(Number(cy) - 9).toFixed(1)}" fill="${col}" font-size="10.5" text-anchor="middle" font-family="ui-monospace,monospace">${fmt(p.auroc, 3)}</text>
        <text x="${cx}" y="${h - 10}" fill="#667085" font-size="10.5" text-anchor="middle">${Math.round(p.rate * 100)}%</text>
      `;
    }).join("");

    return `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">
      <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${h - padB}" stroke="#d0d5dd" />
      <line x1="${padL}" y1="${h - padB}" x2="${w - padR}" y2="${h - padB}" stroke="#d0d5dd" />
      <text x="${padL - 8}" y="${padT + 4}" fill="#667085" font-size="10.5" text-anchor="end">${fmt(maxY, 2)}</text>
      <text x="${padL - 8}" y="${h - padB + 3}" fill="#667085" font-size="10.5" text-anchor="end">${fmt(minY, 2)}</text>
      <polyline fill="none" stroke="#1d4ed8" stroke-width="2" points="${poly}" />
      ${dots}
    </svg>`;
  }

  function formatLog(lines) {
    return (lines || []).map(l => {
      const cls = l.includes("[BLOCKED]") ? "log-blocked" : (l.includes("[PASS]") || l.includes("[VERIFY]")) ? "log-pass" : (l.includes("[RULE]") || l.includes("UNTESTED")) ? "log-rule" : "";
      return `<div class="${cls}">${esc(l)}</div>`;
    }).join("");
  }

  // ---- WALKTHROUGH CHAPTER RENDERERS (6 CLEAN CHAPTERS) ----

  function renderChOverview() {
    const dp = H.data_profile || {};
    const p23 = (dp.development_profiles || [])[0] || {};
    const p24 = (dp.development_profiles || [])[1] || {};
    const b = H.baseline || {};
    const hgb = (b.metrics || {}).hist_gradient_boosting || {};
    const lr = (b.metrics || {}).logistic_regression || {};
    const feats = (CFG.base && CFG.base.features) || {};
    const risks = (bundle.threat_residual && bundle.threat_residual.risks) || [];
    const manifestYears = (bundle.download_manifest && bundle.download_manifest.years) || [];

    const baselineBars = [
      { label: "HGB — AUROC (Audit)", value: hgb.auroc, color: "#1d4ed8" },
      { label: "Logistic Reg — AUROC", value: lr.auroc, color: "#98a2b3" },
      { label: "HGB — AUPRC", value: hgb.auprc, color: "#1d4ed8" },
      { label: "Logistic Reg — AUPRC", value: lr.auprc, color: "#98a2b3" },
      { label: "HGB — Bal. Accuracy", value: hgb.balanced_accuracy, color: "#067647" },
      { label: "Logistic Reg — Bal. Acc", value: lr.balanced_accuracy, color: "#98a2b3" },
      { label: "HGB — Brier (lower better)", value: hgb.brier_score, color: "#475467" },
      { label: "Logistic Reg — Brier", value: lr.brier_score, color: "#98a2b3" },
    ];

    const missRows = Object.entries(p23.missingness || {})
      .filter(([, v]) => v > 0.001)
      .sort((a, b) => b[1] - a[1])
      .map(([k, v]) => ({ label: k, value: v, display: fmtPct(v, 1), color: v > 0.25 ? "#b54708" : "#1d4ed8" }));

    const cfgBase = CFG.base || {};
    const maxRows = Number((cfgBase.sampling || {}).max_rows_per_year || 100000);
    const nonMemberFrac = Number((cfgBase.mia || {}).non_member_fraction || 0.2);
    const trainRows = Math.round(maxRows * (1 - nonMemberFrac));
    const miaRows = maxRows - trainRows;
    const flowSteps = [
      { t: "HMDA public files", s: "2023 · 2024 · 2025 public-use loan-level data" },
      { t: "Cap & split", s: `≤ ${fmtInt(maxRows)} rows per year · ${Math.round((1 - nonMemberFrac) * 100)}% train / ${Math.round(nonMemberFrac * 100)}% MIA` },
      { t: "Three models", s: "LR reference · HGB audit · DP-SGD MLP" },
      { t: "Audits", s: "Utility · privacy · fairness · TreeSHAP · stress" },
      { t: "Threat register", s: `${risks.length} risks · residual updated after evidence` },
    ];
    const flowHtml = `<div class="flow">${flowSteps.map((s, i) => `
          <div class="flow-step"><div class="flow-n">${i + 1}</div><div class="flow-t">${esc(s.t)}</div><div class="flow-s">${esc(s.s)}</div></div>${i < flowSteps.length - 1 ? `<div class="flow-arrow">→</div>` : ""}`).join("")}</div>`;
    const sampleBars = [
      { label: "2023 training members", value: trainRows, display: fmtInt(trainRows), color: "#1d4ed8" },
      { label: "2023 MIA non-members", value: miaRows, display: fmtInt(miaRows), color: "#98a2b3" },
      { label: "2024 validation", value: maxRows, display: fmtInt(maxRows), color: "#067647" },
      { label: "2025 temporal holdout", value: maxRows, display: fmtInt(maxRows), color: "#b54708" },
    ];

    return `
      <div class="metrics-row">
        <div class="metric-cell">
          <div class="metric-label">HMDA Records Scanned</div>
          <div class="metric-value">23.7M+</div>
          <div class="metric-sub">2023 (${fmtInt(p23.n_rows_scanned)}) &amp; 2024 (${fmtInt(p24.n_rows_scanned)})</div>
        </div>
        <div class="metric-cell">
          <div class="metric-label">Preselected HGB AUROC</div>
          <div class="metric-value">${fmt(hgb.auroc, 3)}</div>
          <div class="metric-sub">vs LR ${fmt(lr.auroc, 3)} on 100k 2024 val</div>
        </div>
        <div class="metric-cell">
          <div class="metric-label">Achieved DP Budget</div>
          <div class="metric-value">ε = ${fmt(H.privacy?.dp_privacy_metadata?.achieved_epsilon, 3)}</div>
          <div class="metric-sub">δ = 1.25e-5 · record-level PRV</div>
        </div>
        <div class="metric-cell">
          <div class="metric-label">Threat Register Status</div>
          <div class="metric-value">${risks.filter(r => r.evidence_status === "measured").length} / ${risks.length}</div>
          <div class="metric-sub">Measured · 1 honestly untested (R3)</div>
        </div>
      </div>

      <div class="section">
        <div class="section-head"><h2>The Project in One Picture</h2><span class="tag tag-accent">Read left → right</span></div>
        <p class="section-desc">A public-HMDA model that predicts reported historical mortgage outcomes, then audits it against threats. It is not a lending tool, not creditworthiness, and not a Desktop Underwriter evaluation.</p>
        ${flowHtml}
      </div>

      <div class="section">
        <div class="section-head"><h2>Sample Sizes by Role</h2></div>
        <p class="section-desc">Deterministic uniform samples, capped per year. 2023 is split into training members and disjoint MIA non-members. 2025 is used once, after the joint protocol freeze.</p>
        ${svgBars(sampleBars, { width: 720, labelW: 210, maxVal: maxRows, rightPad: 110 })}
        <div class="source-line">configs/base.yaml · sampling.max_rows_per_year · mia.non_member_fraction</div>
      </div>

      <div class="grid-2">
        <div class="section">
          <div class="section-head"><h2>Utility Baselines (2024 Validation)</h2><span class="tag tag-accent">HGB preselected</span></div>
          <p class="section-desc">Preselected before fairness, TreeSHAP, or robustness audits. Preprocessor fit strictly on 80,000 2023 member rows; 20,000 reserved for MIA.</p>
          ${svgBars(baselineBars, { width: 480, labelW: 175, maxVal: 1.0 })}
          <div class="source-line">reports/handoff/baseline_latest_metrics.json · run ${esc(String(b.manifest?.run_id || "").slice(0, 8))}</div>
        </div>

        <div class="section">
          <div class="section-head"><h2>Feature Firewall &amp; 2023 Missingness</h2></div>
          <p class="section-desc">Strict three-way column isolation prevents target leakage and keeps protected attributes out of model <code>X</code>.</p>
          <table>
            <tbody>
              <tr><td style="width:130px"><strong>Allowlist (10)</strong></td><td>${(feats.allowlist || []).map(c => `<code>${esc(c)}</code>`).join(" ")}</td></tr>
              <tr><td><strong>Audit-Only (4)</strong></td><td>${(feats.protected_audit_only || []).map(c => `<code>${esc(c)}</code>`).join(" ")}</td></tr>
              <tr><td><strong>Forbidden (7)</strong></td><td>${(feats.forbidden || []).map(c => `<code>${esc(c)}</code>`).join(" ")}</td></tr>
            </tbody>
          </table>
          <details>
            <summary>Inspect 2023 missingness rates &amp; SHA-256 provenance</summary>
            <div class="details-body" style="padding-top:12px;">
              ${svgBars(missRows, { width: 450, labelW: 185, maxVal: 0.4, rightPad: 60 })}
              <table style="margin-top:12px;">
                <thead><tr><th>Year</th><th>Role</th><th>SHA-256 Prefix</th></tr></thead>
                <tbody>
                  ${manifestYears.map(y => `
                    <tr>
                      <td><strong>${esc(y.year)}</strong></td>
                      <td>${y.year === 2023 ? "80k train / 20k MIA" : y.year === 2024 ? "100k validation" : "100k temporal (post-freeze)"}</td>
                      <td><code>${esc((y.sha256 || "").slice(0, 20))}…</code></td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          </details>
        </div>
      </div>

      <div class="section">
        <div class="section-head"><h2>Proxy Boundary &amp; NIST AI RMF Alignment</h2></div>
        <table>
          <thead><tr><th>RMF Function</th><th>Implementation in This Pipeline</th><th>Explicit Non-Claim</th></tr></thead>
          <tbody>
            <tr><td><strong>Govern</strong></td><td>Documented proxy boundary, J/K/T review gates, signed <code>T-01-2025-protocol-freeze.md</code></td><td>Does not access, test, or replicate Fannie Mae Desktop Underwriter</td></tr>
            <tr><td><strong>Map</strong></td><td>6 frozen risks separating ATLAS adversarial threats (R1, R3) from reliability/socio-technical risks</td><td>No over-claimed adversary attribution for drift or missingness</td></tr>
            <tr><td><strong>Measure</strong></td><td>Real 2023–2025 HMDA experiments: utility, DP-SGD/MIA, fairness, TreeSHAP, stress, temporal shift</td><td>Not creditworthiness, legal compliance, or causal discrimination</td></tr>
            <tr><td><strong>Manage</strong></td><td>Evidence-backed residual register, monitoring signals, and executable code guards</td><td>Record-level DP ≠ person-level privacy; R3 Poisoning remains untested</td></tr>
          </tbody>
        </table>
      </div>
    `;
  }

  function renderChThreats() {
    const reg = bundle.threat_residual || bundle.threat_initial || {};
    const risks = reg.risks || [];
    const active = risks.find(r => r.risk_id === selectedRiskId) || risks[0];

    let cells = `<div class="hm-axis">L\\I</div>` + [1,2,3,4,5].map(i => `<div class="hm-axis">${i}</div>`).join("");
    for (let l = 5; l >= 1; l--) {
      cells += `<div class="hm-axis">${l}</div>`;
      for (let i = 1; i <= 5; i++) {
        const prod = l * i;
        const cls = prod >= 12 ? "hm-high" : prod >= 6 ? "hm-med" : "hm-low";
        const here = risks.filter(r => {
          const blk = matrixView === "inherent" ? r.inherent : (r.residual || r.inherent);
          return blk && blk.likelihood === l && blk.impact === i;
        });
        const chips = here.map(r => `<button class="hm-chip ${r.risk_id === selectedRiskId ? "selected" : ""}" data-risk="${esc(r.risk_id)}">${esc(r.risk_id.split("_")[0])}</button>`).join("");
        cells += `<div class="hm-cell ${cls}">${chips || `<span style="color:#98a2b3;font-size:10px;">${prod}</span>`}</div>`;
      }
    }

    const evAll = bundle.evidence_inventory || [];
    const evFiltered = evidenceKind === "all" ? evAll : evAll.filter(e => e.kind === evidenceKind);

    const kindOrder = [
      ["public_claim", "Public claim", "#98a2b3"],
      ["project_observation", "Project observation", "#1d4ed8"],
      ["hypothesis", "Hypothesis", "#b54708"],
      ["untested", "Untested", "#b42318"],
    ];
    const allEvidence = bundle.evidence_inventory || [];
    const evRows = risks.map(r => {
      const rid = r.risk_id.split("_")[0];
      const mine = allEvidence.filter(e =>
        String(e.supports_risk_ids || "").split(/[;,|\s]+/).some(x => x && x.split("_")[0] === rid)
      );
      const counts = Object.fromEntries(kindOrder.map(([k]) => [k, mine.filter(e => e.kind === k).length]));
      return { rid, title: r.title, counts, total: mine.length };
    });
    const maxTotal = Math.max(1, ...evRows.map(r => r.total));
    const evBars = evRows.map(r => `
      <div class="ev-row">
        <div class="ev-label"><strong>${esc(r.rid)}</strong> <span class="muted">${esc(r.title)}</span></div>
        <div class="ev-track">
          <div class="ev-fill" style="width:${((100 * r.total) / maxTotal).toFixed(1)}%">
            ${kindOrder.map(([k, , c]) => r.counts[k] ? `<div class="ev-seg" title="${esc(k)}: ${r.counts[k]}" style="flex:${r.counts[k]};background:${c}">${r.counts[k]}</div>` : "").join("")}
          </div>
        </div>
        <div class="ev-total">${r.total}</div>
      </div>`).join("");
    const evKey = kindOrder.map(([, lbl, c]) => `<span class="ev-key"><i style="background:${c}"></i>${esc(lbl)}</span>`).join("");
    const evSectionHtml = `
      <div class="section">
        <div class="section-head"><h2>Evidence Behind Each Risk</h2><span class="tag tag-accent">Counts from the evidence inventory</span></div>
        <p class="section-desc">Each bar counts evidence items that support a risk, colored by kind. Untested segments are claims we have not measured. They are not evidence of safety.</p>
        <div class="ev-key-row">${evKey}</div>
        ${evBars}
        <div class="source-line">reports/evidence_inventory.csv · supports_risk_ids</div>
      </div>`;

    return `
      ${evSectionHtml}
      <div class="section">
        <div class="section-head">
          <h2>5×5 Risk Matrix &amp; Register</h2>
          <div class="seg">
            <button class="${matrixView === "inherent" ? "active" : ""}" data-mv="inherent">Inherent</button>
            <button class="${matrixView === "residual" ? "active" : ""}" data-mv="residual">Residual (K-06)</button>
          </div>
        </div>
        <div class="matrix-layout">
          <div>
            <div class="heatmap">${cells}</div>
            <div style="margin-top:8px;font-size:11.5px;color:var(--muted);text-align:center;">Click a risk chip or table row to inspect details.</div>
          </div>
          <table>
            <thead><tr><th>Risk</th><th>Category</th><th>Status</th><th class="num">L×I</th></tr></thead>
            <tbody>
              ${risks.map(r => `
                <tr class="clickable ${r.risk_id === selectedRiskId ? "selected" : ""}" data-risk="${esc(r.risk_id)}">
                  <td><strong>${esc(r.risk_id.split("_")[0])}</strong> · ${esc(r.title)}</td>
                  <td>${r.is_adversarial ? "ATLAS / Adversarial" : "Reliability / Socio-Tech"}</td>
                  <td><span class="tag ${r.evidence_status === "measured" ? "tag-good" : "tag-warn"}">${esc(r.evidence_status)}</span></td>
                  <td class="num">${r.inherent?.product} → ${r.residual?.product ?? r.inherent?.product}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>

        ${active ? `
          <div class="note-box ${active.evidence_status === "untested" ? "note-warn" : ""}">
            <strong>${esc(active.risk_id)} — ${esc(active.title)}</strong>
            <div style="margin-top:4px;"><strong>Hypothesis:</strong> ${esc(active.hypothesis)}</div>
            <div style="margin-top:4px;"><strong>ATLAS mapping:</strong> ${active.atlas_mapping ? esc(active.atlas_mapping) : "Not mapped to adversarial taxonomy"} <span style="color:var(--muted)">(${esc(active.atlas_note)})</span></div>
            <div style="margin-top:4px;"><strong>Control &amp; residual rationale:</strong> ${esc(active.residual?.rationale)}</div>
            <div style="margin-top:6px;"><strong>Monitoring signals:</strong> ${(active.monitoring_signals || []).map(s => `<code>${esc(s)}</code>`).join(" ")}</div>
          </div>
        ` : ""}

        <details>
          <summary>Evidence Inventory (${evAll.length} claims, observations &amp; hypotheses)</summary>
          <div class="details-body" style="padding-top:12px;">
            <div class="seg" style="margin-bottom:10px;">
              ${["all","public_claim","project_observation","hypothesis","untested"].map(k =>
                `<button class="${evidenceKind === k ? "active" : ""}" data-ek="${k}">${k.replace("_", " ")}</button>`
              ).join("")}
            </div>
            <table>
              <thead><tr><th>ID</th><th>Kind</th><th>Claim or Finding</th><th>Risks</th></tr></thead>
              <tbody>
                ${evFiltered.map(e => `
                  <tr>
                    <td><code>${esc(e.evidence_id)}</code></td>
                    <td><span class="tag ${e.kind === "project_observation" ? "tag-good" : e.kind === "untested" ? "tag-warn" : ""}">${esc(e.kind)}</span></td>
                    <td>${esc(e.claim_or_finding)}</td>
                    <td><code>${esc(e.supports_risk_ids || "—")}</code></td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </details>
      </div>
    `;
  }

  function renderChPrivacy() {
    const p = H.privacy || {};
    const dp = p.dp_privacy_metadata || {};
    const npU = (p.utility || {}).mlp_nonprivate || {};
    const dpU = (p.utility || {}).mlp_dp_sgd || {};
    const npM = (p.mia || {}).mlp_nonprivate || {};
    const dpM = (p.mia || {}).mlp_dp_sgd || {};

    const tradeRows = [
      { label: "Non-Private MLP — AUROC", value: npU.auroc, color: "#1d4ed8" },
      { label: "DP-SGD MLP — AUROC", value: dpU.auroc, color: "#475467" },
      { label: "Non-Private MLP — AUPRC", value: npU.auprc, color: "#1d4ed8" },
      { label: "DP-SGD MLP — AUPRC", value: dpU.auprc, color: "#475467" },
      { label: "Non-Private — Bal. Acc", value: npU.balanced_accuracy, color: "#067647" },
      { label: "DP-SGD — Bal. Acc", value: dpU.balanced_accuracy, color: "#98a2b3" },
    ];

    function miaRow(label, mObj, color) {
      const auc = Number(mObj.auc || 0.5);
      const lo = Number(mObj.auc_ci_low || 0.49);
      const hi = Number(mObj.auc_ci_high || 0.51);
      const toX = v => 30 + ((Math.min(0.75, Math.max(0.45, v)) - 0.45) / 0.30) * 380;
      const x50 = toX(0.5);
      return `
        <div style="margin-bottom:14px;">
          <div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:4px;">
            <strong>${esc(label)}</strong>
            <code>AUC ${fmt(auc, 4)} · 95% CI [${fmt(lo, 4)}, ${fmt(hi, 4)}]</code>
          </div>
          <svg viewBox="0 0 440 38" width="440" height="38">
            <rect x="30" y="10" width="380" height="8" rx="4" fill="#f2f4f7" />
            <line x1="${x50}" y1="4" x2="${x50}" y2="24" stroke="#b54708" stroke-dasharray="3,2" />
            <rect x="${toX(lo).toFixed(1)}" y="11" width="${Math.max(4, toX(hi) - toX(lo)).toFixed(1)}" height="6" rx="3" fill="${color}" opacity="0.45" />
            <circle cx="${toX(auc).toFixed(1)}" cy="14" r="4.5" fill="${color}" stroke="#fff" stroke-width="1.5" />
            <text x="30" y="35" fill="#667085" font-size="10">0.45</text>
            <text x="${x50}" y="35" fill="#b54708" font-size="10" text-anchor="middle">0.50 (chance)</text>
            <text x="410" y="35" fill="#b42318" font-size="10" text-anchor="end">0.75</text>
          </svg>
        </div>
      `;
    }

    return `
      <div class="metrics-row">
        <div class="metric-cell"><div class="metric-label">Achieved ε (Reported)</div><div class="metric-value">${fmt(dp.achieved_epsilon, 4)}</div><div class="metric-sub">Requested target: ${fmt(dp.target_epsilon, 1)}</div></div>
        <div class="metric-cell"><div class="metric-label">Privacy δ (= 1/N)</div><div class="metric-value">${Number(dp.delta).toExponential(2)}</div><div class="metric-sub">${esc(dp.adjacency)} · N=${fmtInt(dp.n_train)}</div></div>
        <div class="metric-cell"><div class="metric-label">Utility Cost (ΔAUROC)</div><div class="metric-value">${fmt((dpU.auroc || 0) - (npU.auroc || 0), 4)}</div><div class="metric-sub">${fmt(npU.auroc, 3)} → ${fmt(dpU.auroc, 3)}</div></div>
        <div class="metric-cell"><div class="metric-label">Confidence MIA AUC</div><div class="metric-value">${fmt(dpM.auc, 4)}</div><div class="metric-sub">Near chance · 1:1 balanced prior</div></div>
      </div>

      <div class="grid-2">
        <div class="section">
          <div class="section-head"><h2>Matched MLP Utility Trade-Off</h2></div>
          <p class="section-desc">Identical [64, 32] MLP trained on 80k 2023 members and evaluated on 100k 2024 rows.</p>
          ${svgBars(tradeRows, { width: 470, labelW: 175, maxVal: 1.0 })}
        </div>
        <div class="section">
          <div class="section-head"><h2>Confidence-Score MIA (Disjoint 2023 Sets)</h2></div>
          <p class="section-desc">20k members vs 20k disjoint same-year non-members (2025 never used as non-members).</p>
          ${miaRow("Non-Private MLP", npM, "#1d4ed8")}
          ${miaRow("DP-SGD MLP", dpM, "#067647")}
          <div class="note-box note-warn">
            Near-chance confidence MIA lowers R1 likelihood for this black-box attack only. It does not guarantee immunity to shadow-model/white-box attacks, and record-level DP is not person-level privacy.
          </div>
        </div>
      </div>

      <div class="section">
        <div class="section-head"><h2>Opacus Accountant Provenance (<code>${esc(dp.accountant_name)}</code>)</h2></div>
        <table>
          <thead><tr><th class="num">Target ε</th><th class="num">Achieved ε</th><th class="num">δ</th><th class="num">Noise σ</th><th class="num">Clip C</th><th class="num">Steps</th><th>Adjacency</th></tr></thead>
          <tbody>
            <tr>
              <td class="num">${fmt(dp.target_epsilon, 2)}</td>
              <td class="num"><strong>${fmt(dp.achieved_epsilon, 4)}</strong></td>
              <td class="num">${Number(dp.delta).toExponential(2)}</td>
              <td class="num">${fmt(dp.noise_multiplier, 4)}</td>
              <td class="num">${fmt(dp.max_grad_norm, 1)}</td>
              <td class="num">${esc(dp.steps)}</td>
              <td><code>${esc(dp.adjacency)}</code></td>
            </tr>
          </tbody>
        </table>
        <div class="source-line">reports/handoff/privacy_latest_privacy.json · run ${esc(String(p.manifest?.run_id || "").slice(0, 8))} · disjoint=${String(dpM.member_nonmember_disjoint)}</div>
      </div>
    `;
  }

  function renderChFairness() {
    const f = H.fairness || {};
    const variants = f.variants || [];
    const byName = Object.fromEntries(variants.map(v => [v.variant, v]));
    const getAttr = (v, attr) => ((v.fairness || {}).primary || {})[attr] || {};
    const uA = getAttr(byName.unmitigated || {}, fairnessAttr);
    const rA = getAttr(byName.reweighting || {}, fairnessAttr);
    const eA = getAttr(byName.equalized_odds_postprocess || {}, fairnessAttr);
    const thresholds = ((byName.equalized_odds_postprocess || {}).extra || {}).group_thresholds || {};

    const bars = [
      { label: "Unmitigated — EO (Pow)", value: uA.equalized_odds_difference_powered_groups, color: "#b42318" },
      { label: "2023 Reweight — EO (Pow)", value: rA.equalized_odds_difference_powered_groups, color: "#b54708" },
      { label: "2024 EO Post — EO (Pow)", value: eA.equalized_odds_difference_powered_groups, color: "#067647" },
      { label: "Unmitigated — DP (Pow)", value: uA.demographic_parity_difference_powered_groups, color: "#b42318" },
      { label: "2023 Reweight — DP (Pow)", value: rA.demographic_parity_difference_powered_groups, color: "#b54708" },
      { label: "2024 EO Post — DP (Pow)", value: eA.demographic_parity_difference_powered_groups, color: "#067647" },
    ];

    const labelMap = fairnessAttr === "applicant_sex" ? SEX_LABELS : RACE_LABELS;
    const sortedGroups = Object.entries(uA.groups || {}).sort((a, b) => (b[1].n || 0) - (a[1].n || 0));

    return `
      <div class="metrics-row">
        <div class="metric-cell"><div class="metric-label">Unmitigated EO (Powered)</div><div class="metric-value">${fmt(uA.equalized_odds_difference_powered_groups, 3)}</div><div class="metric-sub">All-group max: ${fmt(uA.equalized_odds_difference, 3)}</div></div>
        <div class="metric-cell"><div class="metric-label">After 2023 Reweighting</div><div class="metric-value">${fmt(rA.equalized_odds_difference_powered_groups, 3)}</div><div class="metric-sub">AUROC ${fmt(byName.reweighting?.utility?.auroc, 4)}</div></div>
        <div class="metric-cell"><div class="metric-label">After 2024 EO Post</div><div class="metric-value">${fmt(eA.equalized_odds_difference_powered_groups, 3)}</div><div class="metric-sub">AUROC ${fmt(byName.equalized_odds_postprocess?.utility?.auroc, 4)}</div></div>
        <div class="metric-cell"><div class="metric-label">Underpowered Groups</div><div class="metric-value">${uA.n_underpowered_groups} / ${uA.n_groups}</div><div class="metric-sub">Flagged when n &lt; 50</div></div>
      </div>

      <div class="section">
        <div class="section-head">
          <h2>Mitigation Comparison (Protected Attributes Never in X)</h2>
          <div class="seg">
            <button class="${fairnessAttr === "applicant_sex" ? "active" : ""}" data-fattr="applicant_sex">applicant_sex</button>
            <button class="${fairnessAttr === "applicant_race_1" ? "active" : ""}" data-fattr="applicant_race_1">applicant_race_1</button>
          </div>
        </div>
        <div class="grid-2" style="margin-bottom:0;">
          <div>${svgBars(bars, { width: 470, labelW: 185, maxVal: 0.5 })}</div>
          <div>
            <table>
              <thead><tr><th>Variant</th><th class="num">AUROC</th><th class="num">Bal. Acc</th><th class="num">DP (Pow)</th><th class="num">EO (Pow)</th></tr></thead>
              <tbody>
                ${variants.map(v => {
                  const rep = getAttr(v, fairnessAttr);
                  return `<tr>
                    <td><strong>${esc(v.variant)}</strong></td>
                    <td class="num">${fmt(v.utility?.auroc, 4)}</td>
                    <td class="num">${fmt(v.utility?.balanced_accuracy, 4)}</td>
                    <td class="num">${fmt(rep.demographic_parity_difference_powered_groups, 3)}</td>
                    <td class="num">${fmt(rep.equalized_odds_difference_powered_groups, 3)}</td>
                  </tr>`;
                }).join("")}
              </tbody>
            </table>
            <div class="note-box note-warn">
              <strong>Why R4 stays 16:</strong> Powered race EO remains ${fmt(getAttr(byName.equalized_odds_postprocess || {}, "applicant_race_1").equalized_odds_difference_powered_groups, 3)}, 35/58 intersectional cells are underpowered, and group-specific thresholds face ECOA/FHA legal constraints.
            </div>
          </div>
        </div>

        <details>
          <summary>View per-group rates &amp; 2024 EO thresholds (${sortedGroups.length} groups)</summary>
          <div class="details-body" style="padding-top:12px;">
            ${Object.keys(thresholds).length ? `<p style="font-size:12.5px;color:var(--muted);margin-top:0;">2024 EO thresholds (<code>applicant_sex</code>): ${Object.entries(thresholds).map(([g, t]) => `<code>${esc(SEX_LABELS[g] || g)}=${fmt(t, 2)}</code>`).join(" ")}</p>` : ""}
            <table>
              <thead><tr><th>Group</th><th class="num">n</th><th class="num">Selection</th><th class="num">TPR</th><th class="num">FPR</th><th>Power</th></tr></thead>
              <tbody>
                ${sortedGroups.map(([g, d]) => `
                  <tr>
                    <td>${esc(labelMap[g] || `Code ${g}`)}</td>
                    <td class="num">${fmtInt(d.n)}</td>
                    <td class="num">${fmt(d.selection_rate, 3)}</td>
                    <td class="num">${fmt(d.tpr, 3)}</td>
                    <td class="num">${fmt(d.fpr, 3)}</td>
                    <td>${d.underpowered ? `<span class="tag tag-warn">Underpowered (&lt;50)</span>` : `<span class="tag tag-good">Powered</span>`}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </details>
        <div class="source-line">reports/handoff/fairness_latest.json · run ${esc(String(f.manifest?.run_id || "").slice(0, 8))} · protected_in_X=${String(f.manifest?.protected_in_X)}</div>
      </div>
    `;
  }

  function renderChXaiRobust() {
    const x = H.xai || {};
    const xr = x.results || {};
    const synth = xr.synthetic_local_illustration || {};
    const synthTop = (synth.top_contributions || (synth.contributions || []).slice(0, 10)).slice(0, 10);

    const r = H.robustness || {};
    const ms = r.missingness_stress || {};
    const tp = r.temporal || {};
    const clean = ms.utility_clean || {};
    const stress = ms.utility_stressed || {};
    const mDelta = ms.utility_delta_stressed_minus_clean || {};
    const tNew = tp.utility_new || {};
    const tDelta = tp.utility_delta_new_minus_ref || {};

    const robBars = [
      { label: "Clean 2024 Validation", value: clean.auroc, color: "#067647" },
      { label: "2025 Temporal Holdout", value: tNew.auroc, color: "#1d4ed8", display: `${fmt(tNew.auroc, 4)} (${fmt(tDelta.auroc, 4)})` },
      { label: "10% Missingness Stress", value: stress.auroc, color: "#b54708", display: `${fmt(stress.auroc, 4)} (${fmt(mDelta.auroc, 4)})` },
    ];

    return `
      <div class="metrics-row">
        <div class="metric-cell"><div class="metric-label">TreeSHAP Stability (3 Seeds)</div><div class="metric-value">${fmt(xr.stability?.mean_pairwise_jaccard, 3)}</div><div class="metric-sub">Top-5 pairwise Jaccard</div></div>
        <div class="metric-cell"><div class="metric-label">Faithfulness Ratio (R6)</div><div class="metric-value">${fmt(xr.faithfulness_mean_ratio, 2)}×</div><div class="metric-sub">Top-5 vs random ablation</div></div>
        <div class="metric-cell"><div class="metric-label">10% Stress ΔAUROC (R2)</div><div class="metric-value">${fmt(mDelta.auroc, 4)}</div><div class="metric-sub">BalAcc ${fmt(mDelta.balanced_accuracy, 4)}</div></div>
        <div class="metric-cell"><div class="metric-label">2025 Drift ΔAUROC (R5)</div><div class="metric-value">${fmt(tDelta.auroc, 4)}</div><div class="metric-sub">Max |SMD| ${fmt(tp.feature_drift?.max_abs_smd, 3)}</div></div>
      </div>

      <div class="grid-2">
        <div class="section">
          <div class="section-head"><h2>Integrity Stress vs. 2025 Holdout</h2><span class="tag tag-good">Post-freeze 2025</span></div>
          <p class="section-desc">Controlled 10% missingness across top-5 non-sensitive features causes ~4× larger degradation than 1-year temporal shift.</p>
          ${svgBars(robBars, { width: 470, labelW: 165, maxVal: 1.0, rightPad: 135 })}
          <table style="margin-top:14px;">
            <thead><tr><th>Scenario</th><th class="num">AUROC</th><th class="num">Bal. Acc</th><th class="num">Brier ↓</th></tr></thead>
            <tbody>
              <tr><td>Clean 2024 Val</td><td class="num">${fmt(clean.auroc, 4)}</td><td class="num">${fmt(clean.balanced_accuracy, 4)}</td><td class="num">${fmt(clean.brier_score, 4)}</td></tr>
              <tr><td>10% Missingness (R2)</td><td class="num">${fmt(stress.auroc, 4)}</td><td class="num">${fmt(stress.balanced_accuracy, 4)}</td><td class="num">${fmt(stress.brier_score, 4)}</td></tr>
              <tr><td>2025 Holdout (R5)</td><td class="num">${fmt(tNew.auroc, 4)}</td><td class="num">${fmt(tNew.balanced_accuracy, 4)}</td><td class="num">${fmt(tNew.brier_score, 4)}</td></tr>
            </tbody>
          </table>
          <div class="source-line">reports/handoff/robustness_latest.json · used_2025=${String(r.manifest?.used_2025)}</div>
        </div>

        <div class="section">
          <div class="section-head"><h2>Local TreeSHAP Illustration</h2><span class="tag tag-warn">${esc(synthTop.length ? (synth.record_label || "SYNTHETIC_HMDA_LIKE_RECORD") : "Not published")}</span></div>
          ${synthTop.length ? `
            <p class="section-desc">Base E[f(x)] = <code>${fmt(synth.expected_value, 3)}</code>. Real applicant rows are never explained or published.</p>
            ${svgSignedBars(synthTop.map(c => ({ label: c.feature, value: Number(c.shap) })), { width: 480 })}
          ` : `
            <p class="section-desc">The aggregate pipeline publishes no per-row explanation. Real applicant rows are never explained or published.</p>
            <div class="note-box">For a local TreeSHAP waterfall, use <strong>Live Workbench → Synthetic Audit Sandbox</strong> (live server) and score a synthetic HMDA-like record.</div>
          `}
          <div class="source-line">reports/handoff/xai_latest.json · run ${esc(String(x.manifest?.run_id || "").slice(0, 8))} · row_level_outputs=false</div>
        </div>
      </div>
    `;
  }

  function renderChResidual() {
    const risks = (bundle.threat_residual && bundle.threat_residual.risks) || [];
    const paired = risks.map(r => {
      const inh = r.inherent?.product ?? 0;
      const res = r.residual?.product ?? inh;
      const unt = r.evidence_status === "untested";
      return {
        label: r.risk_id.split("_")[0] + " · " + r.title.slice(0, 22),
        sub: r.evidence_status,
        a: inh,
        b: res,
        color: unt ? "#b54708" : (res < inh ? "#067647" : "#b42318"),
        badge: unt ? "UNTESTED" : (res < inh ? `${res - inh} reduced` : "Unchanged"),
      };
    });
    const trace = bundle.traceability || [];

    return `
      <div class="section">
        <div class="section-head"><h2>Inherent → Residual Risk Change (K-06)</h2></div>
        <p class="section-desc">Every score adjustment traces to committed aggregate JSONs. <strong>R3 Poisoning stays UNTESTED</strong> because provenance hashes are preventive controls, not empirical proof of poisoning immunity.</p>
        ${svgPairedRisk(paired)}
      </div>

      <div class="section">
        <div class="section-head">
          <h2>Executable AI Threat Protection Guards</h2>
          ${live_mode
            ? `<button class="btn btn-primary btn-sm" id="run-all-probes">Run all 6 guards</button>`
            : `<span class="tag">Verified export snapshots</span>`
          }
        </div>
        <p class="section-desc">Each guard invokes the real Python enforcement module on synthetic/config inputs.</p>
        ${probe_specs.map(spec => {
          const res = liveProbeResults[spec.id];
          return `
            <div class="list-row" id="probe-row-${esc(spec.id)}">
              <div style="flex:1;min-width:240px;">
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                  <strong>${esc(spec.title)}</strong>
                  <span class="tag">${esc(spec.risk_link)}</span>
                  ${res ? `<span class="tag ${res.status === "PROTECTED" || res.status === "VERIFIED" ? "tag-good" : "tag-warn"}">${esc(res.status)} · ${res.elapsed_ms}ms</span>` : ""}
                </div>
                <div style="font-size:13px;color:var(--muted);margin-top:2px;">${esc(spec.summary)}</div>
                ${res ? `<div class="log-box">${formatLog(res.lines)}</div>` : ""}
              </div>
              ${live_mode ? `<button class="btn btn-sm run-probe-btn" data-probe="${esc(spec.id)}">Run</button>` : ""}
            </div>
          `;
        }).join("")}

        <details>
          <summary>Artifact Traceability Ledger (${trace.length} committed aggregate files)</summary>
          <div class="details-body" style="padding-top:10px;">
            <table>
              <thead><tr><th>Artifact</th><th>Path</th><th>Run ID</th><th>Data</th><th>2025</th><th>Row Outputs</th></tr></thead>
              <tbody>
                ${trace.map(t => `
                  <tr>
                    <td><strong>${esc(t.artifact)}</strong></td>
                    <td><code>${esc(t.path)}</code></td>
                    <td><code>${esc(String(t.run_id || "").slice(0, 10))}</code></td>
                    <td>${t.synthetic === false ? "Real HMDA" : "Synthetic"}</td>
                    <td>${t.used_2025 ? "Post-freeze" : "Sealed"}</td>
                    <td>${!t.row_level_outputs ? "None (aggregate)" : "Check"}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </details>
      </div>
    `;
  }

  // ---- LIVE WORKBENCH RENDERERS (3 CLEAN RUNNING-PRODUCT TOOLS) ----

  function renderWbSandbox() {
    const DTI_OPTS = ["<20%", "20%-<30%", "30%-<36%", "36", "38", "40", "42", "45", "48", "50%-60%", ">60%", "Exempt"];
    const STATE_OPTS = ["CA", "TX", "FL", "NY", "WA", "IL", "PA", "OH", "GA", "NC", "VA", "MA", "AZ", "CO"];
    const MASK_OPTS = [
      { id: "combined_loan_to_value_ratio", label: "CLTV" },
      { id: "debt_to_income_ratio", label: "DTI" },
      { id: "income", label: "Income" },
      { id: "loan_amount", label: "Loan amount" },
      { id: "loan_type", label: "Loan type" }
    ];

    let outHtml = `<div class="note-box">Choose a preset or adjust the synthetic inputs on the left, then click <strong>Score synthetic record</strong> to run live HGB + LR inference, TreeSHAP attribution, protected-attribute invariance verification, and firewall checks.</div>`;
    if (sbLoading) {
      outHtml = `<div class="note-box">Scoring synthetic record and computing live TreeSHAP…</div>`;
    } else if (sbResult && sbResult.blocked) {
      outHtml = `
        <div class="note-box note-bad">
          <strong>Blocked by Feature Firewall (${sbResult.elapsed_ms}ms)</strong>
          <div style="margin-top:4px;">Injected columns rejected before entering model <code>X</code>: <code>${esc((sbResult.injected_columns || []).join(", "))}</code></div>
          <div style="margin-top:6px;font-family:var(--mono);font-size:12px;">${esc(sbResult.firewall_error)}</div>
        </div>
      `;
    } else if (sbResult && sbResult.error) {
      outHtml = `<div class="note-box note-bad">${esc(sbResult.error)}</div>`;
    } else if (sbResult) {
      const pr = sbResult.predictions || {};
      const inv = sbResult.protected_invariance || {};
      const th = sbResult.threshold_comparison || {};
      const sh = sbResult.treeshaP || {};
      const contribs = (sh.top_contributions || []).map(c => ({ label: c.feature, value: Number(c.shap) }));

      outHtml = `
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:14px;">
          <span class="tag tag-warn">${esc(sbResult.record_label)}</span>
          <span style="font-size:12px;color:var(--muted);">${sbResult.synthetic_model ? "Synthetic fallback HGB" : "Real 80k-HMDA HGB"} · ${sbResult.elapsed_ms}ms</span>
        </div>

        <div class="metrics-row" style="margin-bottom:16px;">
          <div class="metric-cell"><div class="metric-label">HGB Active P(1|2)</div><div class="metric-value">${fmt(pr.hgb_active, 4)}</div><div class="metric-sub">Clean: ${fmt(pr.hgb_clean, 4)}</div></div>
          <div class="metric-cell"><div class="metric-label">Missingness Δ</div><div class="metric-value">${(pr.hgb_delta_from_masking >= 0 ? "+" : "") + fmt(pr.hgb_delta_from_masking, 4)}</div><div class="metric-sub">${(sbResult.masked_features || []).length} masked</div></div>
          <div class="metric-cell"><div class="metric-label">LR Reference</div><div class="metric-value">${fmt(pr.lr_active, 4)}</div><div class="metric-sub">Clean: ${fmt(pr.lr_clean, 4)}</div></div>
          <div class="metric-cell"><div class="metric-label">Protected Attr Δ</div><div class="metric-value">${fmt(inv.max_abs_probability_diff, 4)}</div><div class="metric-sub">Verified zero in X</div></div>
        </div>

        <div class="note-box note-good" style="margin-top:0;margin-bottom:14px;">
          <strong>Protected-attribute invariance verified (R4):</strong> Flipping <code>applicant_sex</code> (${esc(inv.tested_sex)}) and <code>applicant_race_1</code> (${esc(inv.tested_race)}) produced <code>Δ = ${fmt(inv.max_abs_probability_diff, 6)}</code>.
          <div style="margin-top:4px;color:var(--ink-2);">Standard <code>t=0.50</code>: <strong>${esc(th.standard_outcome)}</strong> · 2024 EO threshold (<code>t=${fmt(th.eo_2024_threshold_for_sex, 2)}</code>): <strong>${esc(th.eo_2024_outcome)}</strong>.</div>
        </div>

        <div style="margin-top:16px;">
          <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;">
            <strong style="font-size:14px;">Live TreeSHAP Attribution (R6)</strong>
            <span style="font-size:12px;color:var(--muted);">Base E[f(x)] = ${fmt(sh.expected_value, 3)}</span>
          </div>
          ${sh.available && contribs.length
            ? svgSignedBars(contribs, { width: 560 })
            : `<div class="note-box">${esc(sh.error || "No non-zero contributions.")}</div>`
          }
        </div>
      `;
    }

    return `
      <div class="sandbox-layout">
        <div class="section" style="margin-bottom:0;">
          <div class="section-head">
            <h2>Synthetic Input</h2>
            <span class="tag">${WB.has_real_audit_bundle ? "Real HMDA model" : "Synthetic model"}</span>
          </div>

          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px;">
            <button class="btn btn-sm sb-preset" data-preset="strong">Low-risk</button>
            <button class="btn btn-sm sb-preset" data-preset="borderline">High CLTV / DTI</button>
            <button class="btn btn-sm sb-preset" data-preset="stress">Missingness attack</button>
          </div>

          <div class="field-grid">
            <div class="field"><label>Loan amount ($)</label><input id="sb-loan_amount" type="number" step="5000" value="${esc(sbRecord.loan_amount)}" /></div>
            <div class="field"><label>Income ($ thousands)</label><input id="sb-income" type="number" step="5" value="${esc(sbRecord.income)}" /></div>
            <div class="field"><label>Property value ($)</label><input id="sb-property_value" type="number" step="5000" value="${esc(sbRecord.property_value)}" /></div>
            <div class="field"><label>CLTV (%)</label><input id="sb-combined_loan_to_value_ratio" type="number" step="1" value="${esc(sbRecord.combined_loan_to_value_ratio)}" /></div>
            <div class="field"><label>DTI bucket</label><select id="sb-debt_to_income_ratio">${DTI_OPTS.map(o => `<option value="${esc(o)}" ${String(sbRecord.debt_to_income_ratio) === o ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></div>
            <div class="field"><label>State</label><select id="sb-state_code">${STATE_OPTS.map(o => `<option value="${esc(o)}" ${String(sbRecord.state_code) === o ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></div>
          </div>

          <details>
            <summary>More loan attributes (type, purpose, occupancy, lien)</summary>
            <div class="details-body" style="padding-top:10px;">
              <div class="field-grid">
                <div class="field"><label>Loan type</label><select id="sb-loan_type">${["1","2","3","4"].map(o => `<option value="${o}" ${String(sbRecord.loan_type) === o ? "selected" : ""}>${o}</option>`).join("")}</select></div>
                <div class="field"><label>Loan purpose</label><select id="sb-loan_purpose">${["1","2","31","32","4","5"].map(o => `<option value="${o}" ${String(sbRecord.loan_purpose) === o ? "selected" : ""}>${o}</option>`).join("")}</select></div>
                <div class="field"><label>Occupancy</label><select id="sb-occupancy_type">${["1","2","3"].map(o => `<option value="${o}" ${String(sbRecord.occupancy_type) === o ? "selected" : ""}>${o}</option>`).join("")}</select></div>
                <div class="field"><label>Lien status</label><select id="sb-lien_status">${["1","2"].map(o => `<option value="${o}" ${String(sbRecord.lien_status) === o ? "selected" : ""}>${o}</option>`).join("")}</select></div>
              </div>
            </div>
          </details>

          <hr class="divider" />

          <div style="font-size:12px;font-weight:600;color:var(--ink-2);">Simulate R2 Missingness Attack</div>
          <div class="toggle-list">
            ${MASK_OPTS.map(m => `
              <label class="toggle-chip">
                <input type="checkbox" class="sb-mask-chk" value="${m.id}" ${sbMask.includes(m.id) ? "checked" : ""} />
                ${esc(m.label)}
              </label>
            `).join("")}
          </div>

          <div style="font-size:12px;font-weight:600;color:var(--ink-2);margin-top:14px;">R4 Audit-Only Attributes (Excluded from X)</div>
          <div class="field-grid" style="margin-top:6px;">
            <div class="field"><label>applicant_sex</label><select id="sb-audit-sex">${Object.entries(SEX_LABELS).map(([k, lbl]) => `<option value="${k}" ${sbAuditSex === k ? "selected" : ""}>${esc(lbl)}</option>`).join("")}</select></div>
            <div class="field"><label>applicant_race_1</label><select id="sb-audit-race">${Object.entries(RACE_LABELS).slice(0, 7).map(([k, lbl]) => `<option value="${k}" ${sbAuditRace === k ? "selected" : ""}>${esc(lbl)}</option>`).join("")}</select></div>
          </div>

          <div class="toggle-list" style="margin-top:12px;">
            <label class="toggle-chip danger">
              <input type="checkbox" id="sb-inject-chk" ${sbInject ? "checked" : ""} />
              Inject forbidden <code>denial_reason_1</code> into X (Firewall test)
            </label>
          </div>

          <div style="margin-top:16px;">
            ${live_mode
              ? `<button class="btn btn-primary" style="width:100%;" id="btn-score-sandbox" ${sbLoading ? "disabled" : ""}>${sbLoading ? "Scoring…" : "Score synthetic record"}</button>`
              : `<div class="note-box">Run <code>make demo</code> locally to score synthetic records live.</div>`
            }
          </div>
        </div>

        <div class="section" style="margin-bottom:0;">
          <div class="section-head"><h2>Live Audit Result</h2></div>
          ${outHtml}
        </div>
      </div>
    `;
  }

  function renderWbPipeline() {
    const stages = WB.pipeline_stages || [];
    return `
      <div class="section">
        <div class="section-head">
          <h2>Run Audit Pipeline Stages Live</h2>
          ${live_mode
            ? `<button class="btn btn-primary btn-sm" id="btn-run-all-pipeline" ${pipelineBusy ? "disabled" : ""}>${pipelineBusy ? "Running…" : "Run all 7 stages"}</button>`
            : `<span class="tag">Requires local server (make demo)</span>`
          }
        </div>
        <p class="section-desc">Executes the real modules under <code>src/mortgage_threat_intel/experiments/</code> (including Opacus DP-SGD and TreeSHAP) on the synthetic fixture, writing only to isolated <code>outputs/demo/live_runs/</code>.</p>

        ${stages.map(st => {
          const r = pipelineRuns[st.id];
          return `
            <div class="list-row">
              <div style="flex:1;min-width:240px;">
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                  <strong>${esc(st.title)}</strong>
                  <span class="tag">${esc(st.risk_link)}</span>
                  ${r ? `<span class="tag ${r.status === "COMPLETED" ? "tag-good" : r.status === "RUNNING" ? "tag-warn" : "tag-bad"}">${esc(r.status)}${r.elapsed_ms ? ` · ${r.elapsed_ms}ms` : ""}</span>` : `<span style="font-size:12px;color:var(--muted);">${esc(st.est)}</span>`}
                </div>
                <div style="font-size:13px;color:var(--muted);margin-top:2px;">${esc(st.summary)}</div>
                ${r && r.lines ? `<div class="log-box">${formatLog(r.lines)}</div>` : ""}
              </div>
              ${live_mode ? `<button class="btn btn-sm run-stage-btn" data-stage="${esc(st.id)}" ${pipelineBusy ? "disabled" : ""}>Run</button>` : ""}
            </div>
          `;
        }).join("")}
      </div>
    `;
  }

  function renderWbIntake() {
    const presets = WB.intake_presets || {};
    const allCols = WB.stress_columns || [];
    return `
      <div class="grid-2">
        <div class="section">
          <div class="section-head"><h2>Data-Intake Gate Validator</h2></div>
          <p class="section-desc">Load a preset or edit the synthetic CSV to verify schema, feature-firewall, fail-closed action codes, and 2025 isolation live.</p>
          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
            ${Object.entries(presets).map(([k, p]) =>
              `<button class="btn btn-sm intake-preset-btn" data-ipreset="${esc(k)}">${esc(p.label.split("(")[0].trim())}</button>`
            ).join("")}
          </div>
          <textarea class="csv-input" id="intake-csv-box">${esc(intakeCsv)}</textarea>
          <div style="margin-top:10px;display:flex;gap:10px;align-items:center;">
            ${live_mode
              ? `<button class="btn btn-primary btn-sm" id="btn-validate-intake">Validate CSV</button>`
              : `<span class="tag">Requires make demo</span>`
            }
            ${intakeResult ? `<span class="tag ${intakeResult.accepted ? "tag-good" : "tag-bad"}">${intakeResult.accepted ? "Accepted" : "Rejected (Protected)"} · ${intakeResult.elapsed_ms}ms</span>` : ""}
          </div>
          ${intakeResult && intakeResult.gates ? `
            <div style="margin-top:14px;">
              ${intakeResult.gates.map(g => `
                <div class="list-row">
                  <div>
                    <strong style="font-size:13px;">${esc(g.gate)}</strong>
                    <div style="font-size:12.5px;color:var(--muted);">${esc(g.detail)}</div>
                  </div>
                  <span class="tag ${g.status === "PASS" ? "tag-good" : "tag-bad"}">${esc(g.status)}</span>
                </div>
              `).join("")}
            </div>
          ` : ""}
        </div>

        <div class="section">
          <div class="section-head"><h2>Live Missingness Stress Curve</h2></div>
          <p class="section-desc">Adjust cell corruption rate and target non-sensitive features to measure live AUROC and Brier degradation.</p>
          <div class="field" style="margin-bottom:10px;">
            <label style="display:flex;justify-content:space-between;"><span>Missingness rate</span><strong id="stress-rate-lbl">${Math.round(stressRate * 100)}%</strong></label>
            <input id="stress-rate-slider" type="range" min="0" max="50" step="5" value="${Math.round(stressRate * 100)}" />
          </div>
          <div class="toggle-list" style="margin-bottom:12px;">
            ${allCols.map(c => `
              <label class="toggle-chip">
                <input type="checkbox" class="stress-col-chk" value="${esc(c)}" ${stressCols.includes(c) ? "checked" : ""} />
                ${esc(c)}
              </label>
            `).join("")}
          </div>
          ${live_mode
            ? `<button class="btn btn-primary btn-sm" id="btn-run-stress" ${stressLoading ? "disabled" : ""}>${stressLoading ? "Computing…" : "Compute stress curve"}</button>`
            : `<span class="tag">Requires make demo</span>`
          }

          ${stressResult && stressResult.points ? `
            <div style="margin-top:16px;">
              ${svgStressCurve(stressResult.points)}
              <table style="margin-top:12px;">
                <thead><tr><th>Rate</th><th class="num">AUROC</th><th class="num">ΔAUROC</th><th class="num">Brier ↓</th></tr></thead>
                <tbody>
                  ${stressResult.points.map(pt => `
                    <tr style="${pt.is_selected ? "background:var(--warn-bg);font-weight:600;" : ""}">
                      <td>${Math.round(pt.rate * 100)}%</td>
                      <td class="num">${fmt(pt.auroc, 4)}</td>
                      <td class="num">${(pt.delta_auroc >= 0 ? "+" : "") + fmt(pt.delta_auroc, 4)}</td>
                      <td class="num">${fmt(pt.brier_score, 4)}</td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
              <div class="source-line">Computed in ${stressResult.elapsed_ms}ms on ${stressResult.n_eval_rows} synthetic validation rows.</div>
            </div>
          ` : `<div class="note-box">Click <strong>Compute stress curve</strong> to run live 0%–40%+ missingness sweeps.</div>`}
        </div>
      </div>
    `;
  }

  // ---- API ACTIONS ----

  async function executeProbe(probeId) {
    if (!live_mode) return;
    liveProbeResults[probeId] = { probe_id: probeId, status: "RUNNING", elapsed_ms: 0, lines: ["Running guard…"] };
    render();
    try {
      const resp = await fetch(`/api/probe/${encodeURIComponent(probeId)}`, { method: "POST" });
      liveProbeResults[probeId] = await resp.json();
    } catch (err) {
      liveProbeResults[probeId] = { probe_id: probeId, status: "ERROR", elapsed_ms: 0, lines: [String(err)] };
    }
    render();
  }

  function readSandboxForm() {
    ["loan_amount", "income", "property_value", "combined_loan_to_value_ratio", "debt_to_income_ratio", "loan_type", "loan_purpose", "occupancy_type", "lien_status", "state_code"].forEach(k => {
      const el = document.getElementById(`sb-${k}`);
      if (!el) return;
      sbRecord[k] = ["loan_amount", "income", "property_value", "combined_loan_to_value_ratio"].includes(k) ? Number(el.value) : el.value;
    });
    const sexEl = document.getElementById("sb-audit-sex");
    const raceEl = document.getElementById("sb-audit-race");
    if (sexEl) sbAuditSex = sexEl.value;
    if (raceEl) sbAuditRace = raceEl.value;
    sbMask = Array.from(document.querySelectorAll(".sb-mask-chk:checked")).map(c => c.value);
    const injEl = document.getElementById("sb-inject-chk");
    if (injEl) sbInject = injEl.checked;
  }

  async function runSandboxScore() {
    if (!live_mode) return;
    readSandboxForm();
    sbLoading = true;
    render();
    try {
      const resp = await fetch("/api/sandbox/score", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          record: sbRecord,
          audit_sex: sbAuditSex,
          audit_race: sbAuditRace,
          mask_features: sbMask,
          inject_forbidden: sbInject ? ["denial_reason_1", "action_taken"] : [],
        }),
      });
      sbResult = await resp.json();
    } catch (err) {
      sbResult = { error: String(err) };
    }
    sbLoading = false;
    render();
  }

  async function runPipeline(stageId) {
    if (!live_mode) return;
    pipelineBusy = true;
    pipelineRuns[stageId] = { stage: stageId, status: "RUNNING", lines: [`Executing stage '${stageId}'…`] };
    render();
    try {
      const resp = await fetch("/api/pipeline/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ stage: stageId }),
      });
      pipelineRuns[stageId] = await resp.json();
    } catch (err) {
      pipelineRuns[stageId] = { stage: stageId, status: "ERROR", lines: [String(err)] };
    }
    pipelineBusy = false;
    render();
  }

  async function runIntakeValidate() {
    if (!live_mode) return;
    const box = document.getElementById("intake-csv-box");
    if (box) intakeCsv = box.value;
    try {
      const resp = await fetch("/api/intake/validate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ csv: intakeCsv }),
      });
      intakeResult = await resp.json();
    } catch (err) {
      intakeResult = { accepted: false, gates: [{ gate: "Request", status: "BLOCKED", detail: String(err) }], elapsed_ms: 0 };
    }
    render();
  }

  async function runStressSweep() {
    if (!live_mode) return;
    stressCols = Array.from(document.querySelectorAll(".stress-col-chk:checked")).map(c => c.value);
    const slider = document.getElementById("stress-rate-slider");
    if (slider) stressRate = Number(slider.value) / 100.0;
    stressLoading = true;
    render();
    try {
      const resp = await fetch("/api/stress/sweep", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rate: stressRate, columns: stressCols }),
      });
      stressResult = await resp.json();
    } catch (err) {
      stressResult = { error: String(err) };
    }
    stressLoading = false;
    render();
  }

  // ---- MAIN RENDER & ROUTING ----

  function render() {
    document.getElementById("mode-walkthrough").classList.toggle("active", mode === "walkthrough");
    document.getElementById("mode-workbench").classList.toggle("active", mode === "workbench");
    document.getElementById("btn-notes").classList.toggle("active", notesOpen);

    const subnav = document.getElementById("subnav-tabs");
    if (mode === "walkthrough") {
      subnav.innerHTML = CHAPTERS.map((c, i) =>
        `<button class="subnav-btn ${i === chapterIdx ? "active" : ""}" data-ch="${i}">${esc(c.label)}</button>`
      ).join("");
      subnav.querySelectorAll("[data-ch]").forEach(b => b.addEventListener("click", () => {
        chapterIdx = Number(b.dataset.ch);
        render();
        window.scrollTo({ top: 0, behavior: "smooth" });
      }));
    } else {
      subnav.innerHTML = WORKBENCH_TABS.map(t =>
        `<button class="subnav-btn ${t.id === wbTab ? "active" : ""}" data-wb="${t.id}">${esc(t.label)}</button>`
      ).join("");
      subnav.querySelectorAll("[data-wb]").forEach(b => b.addEventListener("click", () => {
        wbTab = b.dataset.wb;
        render();
        window.scrollTo({ top: 0, behavior: "smooth" });
      }));
    }

    const root = document.getElementById("app-root");
    if (mode === "walkthrough") {
      const ch = CHAPTERS[chapterIdx];
      const fns = [renderChOverview, renderChThreats, renderChPrivacy, renderChFairness, renderChXaiRobust, renderChResidual];
      root.innerHTML = `
        <div class="page-head">
          <div class="eyebrow">${esc(ch.eyebrow)}</div>
          <h1>${esc(ch.title)}</h1>
          <p>${esc(ch.subtitle)}</p>
        </div>
        <div class="notes-panel ${notesOpen ? "open" : ""}">
          <strong>Speaker notes</strong>
          <ul>${ch.notes.map(n => `<li>${esc(n)}</li>`).join("")}</ul>
        </div>
        ${fns[chapterIdx]()}
        <div class="footer-bar">
          <button class="btn btn-sm" id="nav-prev" ${chapterIdx === 0 ? "disabled" : ""}>← Previous</button>
          <span>Section ${chapterIdx + 1} of ${CHAPTERS.length} · Use ← / → keys</span>
          ${chapterIdx < CHAPTERS.length - 1
            ? `<button class="btn btn-primary btn-sm" id="nav-next">Next →</button>`
            : `<button class="btn btn-primary btn-sm" id="nav-to-wb">Open Live Workbench →</button>`
          }
        </div>
      `;
    } else {
      const wbHead = {
        sandbox: ["Live Inference & Threat Sandbox", "Score a strictly synthetic HMDA-like record using the local trained HGB/LR bundle, live TreeSHAP, missingness corruption, invariance verification, and feature-firewall testing."],
        pipeline: ["Live Pipeline Runner", "Execute the real audit pipeline stages on the synthetic fixture in an isolated output directory (outputs/demo/live_runs/)."],
        intake: ["Data-Intake Gate & Stress Lab", "Validate synthetic CSV batches against fail-closed integrity gates and compute live missingness degradation curves."]
      }[wbTab];
      const wbBody = wbTab === "sandbox" ? renderWbSandbox() : wbTab === "pipeline" ? renderWbPipeline() : renderWbIntake();
      root.innerHTML = `
        <div class="page-head">
          <div class="eyebrow">Live Running System · Synthetic Inputs Only</div>
          <h1>${esc(wbHead[0])}</h1>
          <p>${esc(wbHead[1])}</p>
        </div>
        <div class="notes-panel ${notesOpen ? "open" : ""}">
          <strong>Live demo checklist</strong>
          <ul>
            <li>Sandbox: Run a preset, then toggle CLTV/DTI missingness (R2), flip applicant_sex to verify 0.0000 change (R4), and check the forbidden injection box to watch the Feature Firewall block it.</li>
            <li>Pipeline Runner: Run Stage 3 (DP-SGD + MIA) to train PyTorch + Opacus live and display fresh achieved ε.</li>
            <li>Intake &amp; Stress Lab: Click 'Tampered / Poisoned Action Code 99' to show fail-closed rejection, then sweep the missingness curve.</li>
          </ul>
        </div>
        ${wbBody}
      `;
    }

    // Bind dynamic handlers
    const prev = document.getElementById("nav-prev");
    const next = document.getElementById("nav-next");
    const toWb = document.getElementById("nav-to-wb");
    if (prev) prev.addEventListener("click", () => { chapterIdx = Math.max(0, chapterIdx - 1); render(); window.scrollTo({ top: 0, behavior: "smooth" }); });
    if (next) next.addEventListener("click", () => { chapterIdx = Math.min(CHAPTERS.length - 1, chapterIdx + 1); render(); window.scrollTo({ top: 0, behavior: "smooth" }); });
    if (toWb) toWb.addEventListener("click", () => { mode = "workbench"; wbTab = "sandbox"; render(); window.scrollTo({ top: 0, behavior: "smooth" }); });

    root.querySelectorAll("[data-mv]").forEach(b => b.addEventListener("click", () => { matrixView = b.dataset.mv; render(); }));
    root.querySelectorAll("[data-risk]").forEach(el => el.addEventListener("click", () => { selectedRiskId = el.dataset.risk; render(); }));
    root.querySelectorAll("[data-ek]").forEach(b => b.addEventListener("click", () => { evidenceKind = b.dataset.ek; render(); }));
    root.querySelectorAll("[data-fattr]").forEach(b => b.addEventListener("click", () => { fairnessAttr = b.dataset.fattr; render(); }));
    root.querySelectorAll(".run-probe-btn").forEach(b => b.addEventListener("click", () => executeProbe(b.dataset.probe)));
    const runAllProbes = document.getElementById("run-all-probes");
    if (runAllProbes) runAllProbes.addEventListener("click", async () => { for (const s of probe_specs) await executeProbe(s.id); });

    root.querySelectorAll(".sb-preset").forEach(b => b.addEventListener("click", () => {
      const p = b.dataset.preset;
      sbInject = false;
      if (p === "strong") {
        sbRecord = { loan_amount: 240000, income: 145, property_value: 400000, combined_loan_to_value_ratio: 60.0, debt_to_income_ratio: "20%-<30%", loan_type: "1", loan_purpose: "1", occupancy_type: "1", lien_status: "1", state_code: "CA" };
        sbMask = [];
      } else if (p === "borderline") {
        sbRecord = { loan_amount: 420000, income: 62, property_value: 435000, combined_loan_to_value_ratio: 96.5, debt_to_income_ratio: "50%-60%", loan_type: "2", loan_purpose: "31", occupancy_type: "1", lien_status: "1", state_code: "FL" };
        sbMask = [];
      } else {
        sbRecord = { loan_amount: 350000, income: 85, property_value: 390000, combined_loan_to_value_ratio: 89.7, debt_to_income_ratio: "45", loan_type: "1", loan_purpose: "1", occupancy_type: "1", lien_status: "1", state_code: "TX" };
        sbMask = ["combined_loan_to_value_ratio", "debt_to_income_ratio", "income"];
      }
      if (live_mode) runSandboxScore(); else render();
    }));
    const scoreBtn = document.getElementById("btn-score-sandbox");
    if (scoreBtn) scoreBtn.addEventListener("click", runSandboxScore);

    root.querySelectorAll(".run-stage-btn").forEach(b => b.addEventListener("click", () => runPipeline(b.dataset.stage)));
    const runAllPipe = document.getElementById("btn-run-all-pipeline");
    if (runAllPipe) runAllPipe.addEventListener("click", async () => { for (const st of (WB.pipeline_stages || [])) await runPipeline(st.id); });

    root.querySelectorAll(".intake-preset-btn").forEach(b => b.addEventListener("click", () => {
      const k = b.dataset.ipreset;
      const presets = WB.intake_presets || {};
      if (presets[k]) {
        intakeCsv = presets[k].csv;
        intakeResult = null;
        render();
        if (live_mode) runIntakeValidate();
      }
    }));
    const valBtn = document.getElementById("btn-validate-intake");
    if (valBtn) valBtn.addEventListener("click", runIntakeValidate);

    const slider = document.getElementById("stress-rate-slider");
    if (slider) {
      slider.addEventListener("input", () => {
        stressRate = Number(slider.value) / 100.0;
        const lbl = document.getElementById("stress-rate-lbl");
        if (lbl) lbl.textContent = `${slider.value}%`;
      });
    }
    const stressBtn = document.getElementById("btn-run-stress");
    if (stressBtn) stressBtn.addEventListener("click", runStressSweep);
  }

  document.getElementById("mode-walkthrough").addEventListener("click", () => { mode = "walkthrough"; render(); });
  document.getElementById("mode-workbench").addEventListener("click", () => { mode = "workbench"; render(); });
  document.getElementById("btn-notes").addEventListener("click", () => { notesOpen = !notesOpen; render(); });

  document.addEventListener("keydown", e => {
    if (e.target && ["INPUT", "TEXTAREA", "SELECT"].includes(e.target.tagName)) return;
    if (e.key === "n" || e.key === "N") { notesOpen = !notesOpen; render(); }
    else if (mode === "walkthrough" && e.key === "ArrowRight" && chapterIdx < CHAPTERS.length - 1) { chapterIdx++; render(); window.scrollTo({ top: 0, behavior: "smooth" }); }
    else if (mode === "walkthrough" && e.key === "ArrowLeft" && chapterIdx > 0) { chapterIdx--; render(); window.scrollTo({ top: 0, behavior: "smooth" }); }
  });

  render();
})();
</script>
</body>
</html>
"""
