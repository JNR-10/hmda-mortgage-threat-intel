# Presentation & Demo Playbook — AI Threat Intelligence (HMDA Proxy)

**Course:** CMPE 253 — AI Threat Intelligence (Track B)  
**Team:** Jainil Rana & Krati Jain  
**Target length:** 8–10 minutes live + Q&A  
**Boundary:** Offline public-HMDA research proxy predicting *reported historical application outcomes*. **Not** Fannie Mae Desktop Underwriter. **Not** creditworthiness, a lending tool, legal compliance, or person-level privacy.

---

## 1. Three Ways to Run the Demo (Pick Primary + Keep Backup Open)

### Option A (Primary — Best for Live Class): Interactive Web Walkthrough + Live Threat-Protection Lab

```bash
make demo
# Opens http://127.0.0.1:8765/ (zero external dependencies; reads reports/handoff/ + threat registers)
```

- **Navigation:** Click steps `0`–`8` in the left sidebar or use `←` / `→` arrow keys.
- **Speaker Script:** Press `N` (or click **Presenter Notes**) to toggle Jainil/Krati talking points right inside the UI.
- **Live Protections (Step 8):** Click **Run All 6 Live Guards** to execute the real Python security/integrity guards on synthetic inputs in real time.

### Option B (Zero-Risk Offline Backup): Self-Contained Single-File HTML

```bash
make demo-export
open outputs/demo/threat_intel_demo.html
```

- Works with **no server, no Python running, and no internet** (zero CDNs).
- Contains every interactive chart, heatmap toggle, fairness attribute switcher, traceability table, and verified export-time snapshots of the protection guards.

### Option C (Terminal / Code-First Backup): Live CLI Guards + Synthetic End-to-End Smoke

```bash
make demo-probes    # Runs all 6 threat-protection code guards directly in terminal (<1s)
make lint && make test
make smoke          # Full synthetic data-contract + baseline + DP-SGD/MIA smoke (no HMDA needed)
```

---

## 2. Step-by-Step 9-Minute Presentation Script (Jainil & Krati)

| Time | Demo Step | Speaker | What to Show on Screen | AI Threat Protection Highlight |
|---|---|---|---|---|
| 0:00–1:00 | **Step 0 — Mission, Boundary & RMF** | Both | Top proxy-boundary bar + architecture SVG + NIST AI RMF Govern/Map/Measure/Manage band | Governance discipline: DU is deployment context only; clear non-claims prevent over-claiming |
| 1:00–2:15 | **Step 1 — Data Contract & Anti-Leakage** | Jainil | 2023/2024 23.7M+ scanned action-code chart, CLTV/DTI missingness chart, 3-column feature firewall, SHA-256 provenance table | Fail-closed unknown action codes, strict allowlist vs protected vs forbidden firewall, SHA-256 provenance |
| 2:15–3:30 | **Step 2 — Threat Model & ATLAS Register** | Krati | Click **Inherent ↔ Residual** toggle on 5×5 heatmap; click `R1` & `R3`; filter Evidence Inventory by `project_observation` / `untested` | Separating adversarial MITRE ATLAS risks (`R1`, `R3`) from socio-technical/reliability risks (`R2`, `R4`, `R5`, `R6`) |
| 3:30–4:15 | **Step 3 — Utility Baselines** | Jainil | LR (0.795 AUROC) vs preselected HGB (0.853 AUROC, 0.934 AUPRC, 0.116 Brier) | Preselection before auditing avoids cherry-picking; preprocessor fit strictly on 80k 2023 members |
| 4:15–5:30 | **Step 4 — Privacy Threat: MIA vs DP-SGD (`R1`)** | Jainil | Matched MLP utility cost (0.834 → 0.807), PRVAccountant table (`achieved ε = 3.994` vs target `4.0`, `δ = 1.25e-5`), MIA AUC chance-line gauges (~0.500) | Formal record-level DP-SGD + honest reporting of *achieved* ε + same-year disjoint MIA (never 2025) |
| 5:30–6:45 | **Step 5 — Fairness Audit & Mitigations (`R4`)** | Krati | Switch `applicant_sex` ↔ `applicant_race_1` and **Per-Group Breakdown** (`UNDERPOWERED <50` badges); compare Unmitigated → Reweight → EO Post-Process | Protected attributes never enter `X`; 2024 EO cuts Sex EO `0.440 → 0.062` (AUROC `0.853`); small groups flagged |
| 6:45–7:30 | **Step 6 — TreeSHAP Auditability (`R6`)** | Krati | 3-seed Top-5 stability (`Jaccard = 1.000`), Faithfulness ablation (`16.96×`), and badged `SYNTHETIC_HMDA_LIKE_RECORD` waterfall | Audits explanation reliability itself AND protects privacy by never showing real applicant explanations |
| 7:30–8:15 | **Step 7 — Integrity Stress & 2025 Drift (`R2` & `R5`)** | Krati | Clean 2024 vs 10% Missingness Stress (`ΔAUROC -0.032`) vs post-freeze 2025 Holdout (`ΔAUROC -0.008`, max `|SMD| 0.114`) | Distinguishes input failure from temporal drift; 2025 opened only after signed freeze doc |
| 8:15–9:00 | **Step 8 — Residual Risks & Live Protection Lab** | Both | Before/After residual chart (`R3` stays **UNTESTED**); click **Run All 6 Live Guards**; point to Traceability Ledger | Live proof that code actively enforces every threat control + honest accounting of untested poisoning |
| 9:00–10:30 | **Step 9 — ⚡ Live Product Workbench** | Both | Click **⚡ Live Product** in top bar: (1) Score a synthetic record live with TreeSHAP, toggle Missingness & Protected-Attr invariance, trigger Feature Firewall block; (2) Run real DP-SGD / pipeline stages live; (3) Validate poisoned `code=99` CSV & sweep live missingness curve | Live end-to-end running AI Threat Intelligence product — real models, real defenses, zero raw HMDA exposure |

---

## 3. What Each Live Protection Guard Proves (Step 8 / `make demo-probes`)

1. **Feature & Protected-Attr Firewall (`R4` / Leakage):** Injects `denial_reason_1`, `action_taken`, `applicant_race_1`, and `applicant_sex` into model feature lists → real `assert_no_forbidden_in_features()` raises `ValueError` and blocks them.
2. **Fail-Closed Action-Code Gate (`R2` / `R3`):** Injects a malformed/tampered `action_taken = 99` row → real `map_action_taken()` raises `UnknownActionCodeError` instead of silently mislabeling it.
3. **2025 Temporal Seal Guard (`R5` / Leakage):** Attempts to pass 2025 rows into fit/validation → real `assert_no_test_year_in_fit()` blocks it, and confirms `T-01-2025-protocol-freeze.md` is required before opening 2025.
4. **Disjoint MIA & Achieved-ε Guard (`R1`):** Runs `partition_mia_members()` verifying `0` overlapping rows between members and non-members (same year 2023) and `serialize_privacy_metadata()` proving `achieved_epsilon` is never conflated with `target_epsilon`.
5. **Deterministic Residual-Risk Engine (`K-06`):** Re-runs `update_register_from_evidence()` live in memory from committed `reports/handoff/` JSONs and verifies `R3_poisoning` remains `untested`.
6. **HMDA Provenance & Integrity Check (`R3` Control):** Runs `data_check()` against local HMDA paths and reports file presence/schema readiness without exposing raw rows or personal filesystem paths.

---

## 4. Tough Professor Q&A Cheat Sheet

- **"Why didn't you test Desktop Underwriter directly?"**  
  DU is proprietary and gated; probing live lender systems violates ethics and course rules. We treat DU strictly as public deployment context and evaluate threats on a reproducible offline HMDA proxy.
- **"Your confidence-score MIA AUC is ~0.50 on the non-private MLP too — so was DP-SGD pointless?"**  
  No. Near-chance confidence MIA on a tabular dataset with 80k training rows shows that a *simple black-box confidence-threshold adversary* has low leverage here, which legitimately lowers R1 likelihood for that threat model — while DP-SGD still provides a formal worst-case **record-level** mathematical bound (`achieved ε = 3.994`, `δ = 1.25e-5`) against stronger adversaries (e.g., shadow-model or white-box attacks) at a measured `-0.027` AUROC cost.
- **"Why did R4 (Fairness) stay at residual score 16 even though EO post-processing cut Sex EO from 0.440 to 0.062?"**  
  Two reasons: (1) powered race EO remained `0.220` and 35/58 intersectional cells were underpowered (`n < 50`), and (2) EO post-processing requires group-specific thresholds on sensitive attributes at decision time, which faces strict legal/regulatory constraints (ECOA / Fair Housing Act) in real lending. So residual risk remains high in governance terms.
- **"Why is R3 (Data Poisoning) marked UNTESTED?"**  
  Because we did not execute poisoning injection experiments. Cryptographic SHA-256 manifests and fail-closed schema validation are *preventive controls*, not empirical proof of poisoning robustness — keeping R3 explicitly `untested` prevents false assurance.
- **"How do we know none of these numbers were hand-edited?"**  
  Every chart, table, and risk score in the interactive demo and `reports/final_report.md` is loaded dynamically from committed aggregate JSONs under `reports/handoff/` with recorded `run_id`s, seeds, and `row_level_outputs: false`.

---

## 5. Full Real-HMDA Reproduction Commands (Reference)

Requires Snapshot LAR under `data/raw/` (see `data/README.md`) and `docs/decisions/T-01-2025-protocol-freeze.md`:

```bash
make data-check
make hmda-closeout   # baseline -> privacy -> fairness-hmda -> xai-hmda -> robustness-hmda -> handoff-sync -> residual-update
make demo-export     # regenerates standalone offline HTML from refreshed reports/handoff/
```
