# Co-Presenter Script & Live Demo Choreography (15–20 Minutes)

**Course:** CMPE 253 — AI Threat Intelligence (Track B)  
**Presenters:** Jainil Rana (`J-01–J-07`) & Krati Jain (`K-01–K-06`), Joint Gates (`T-00–T-02`)  
**Target Duration:** **17–18 minutes** presentation + live product demo (leaves **2–3 minutes** buffer inside a 20-minute slot, plus Q&A)  
**Speaking Split:** Jainil ~9 min · Krati ~9 min  
**Golden Rule:** **Whoever is NOT speaking drives the laptop.** The speaker keeps eye contact with the professor and class while the driver clicks tabs, toggles filters, and runs live attacks right on cue.

---

## Pre-Flight Setup Checklist (5 Minutes Before Presenting)

1. **Start the live local server:**
   ```bash
   make demo
   ```
   Confirm `http://127.0.0.1:8765/` opens cleanly with **Local server active** in the top-right notice strip.
2. **Pre-open the offline backup in a second browser tab:**
   ```bash
   open outputs/demo/threat_intel_demo.html
   ```
   *(Never mention it unless needed — if anything hiccups, the driver silently switches tabs.)*
3. **Browser display settings:**
   - Set zoom to **110%** so charts and tables are crisp from the back row.
   - Start on **Threat Walkthrough → `1. Overview & Data`**.
   - Keep **Speaker notes** (`N`) **OFF** on the projected screen (use this script on a phone/tablet or second screen instead).
4. **Warm up the Sandbox model (optional, saves ~1s on stage):**
   - Before class starts, click **Live Workbench → Synthetic Audit Sandbox → `Low-risk`** once so `latest_audit_bundle.joblib` is cached in memory, then return to **Threat Walkthrough → `1. Overview & Data`**.

---

## Master Schedule & Speaker/Driver Map

| Time | Length | Segment | Speaker | Demo Driver | Screen (Mode → Tab) | Main Threat Objective |
|---|---|---|---|---|---|---|
| 0:00–1:30 | 1.5m | **1. Opening, Proxy Boundary & RMF** | **Jainil** | Krati | Walkthrough → `1. Overview & Data` | Govern: DU context vs HMDA proxy; non-claims |
| 1:30–3:30 | 2.0m | **2. Data Contract, Firewall & Baselines** | **Jainil** | Krati | Walkthrough → `1. Overview & Data` | Data integrity, anti-leakage, preselected HGB |
| 3:30–5:30 | 2.0m | **3. Threat Model & ATLAS Register** | **Krati** | Jainil | Walkthrough → `2. Threat Model` | Map: 6 risks, ATLAS vs reliability, 17 evidence items |
| 5:30–7:45 | 2.25m | **4. Privacy Threat: DP-SGD & MIA (`R1`)** | **Jainil** | Krati | Walkthrough → `3. Privacy (R1)` | Measure/Protect: Achieved `ε`, matched MLP, disjoint MIA |
| 7:45–9:45 | 2.0m | **5. Fairness Audit & Mitigations (`R4`)** | **Krati** | Jainil | Walkthrough → `4. Fairness (R4)` | Measure/Manage: Underpowered flags, reweight vs EO |
| 9:45–11:30 | 1.75m | **6. TreeSHAP, Stress & 2025 Holdout (`R2, R5, R6`)** | **Krati** | Jainil | Walkthrough → `5. XAI & Robustness` | XAI stability/faithfulness + 10% stress vs 2025 drift |
| 11:30–13:00 | 1.5m | **7. Residual Risk & Live Code Guards (`K-06`)** | **Jainil** | Krati | Walkthrough → `6. Residual Risk & Guards` | Manage: Residual deltas, `R3 UNTESTED`, 6 live guards |
| 13:00–15:30 | 2.5m | **8. Live Product Demo A: Sandbox & DP-SGD Pipeline** | **Jainil** | Krati | Live Workbench → `Sandbox` & `Pipeline Runner` | Real HGB + live TreeSHAP + live firewall + live DP-SGD |
| 15:30–17:30 | 2.0m | **9. Live Product Demo B: Intake Gate, Stress & Close** | **Krati** | Jainil | Live Workbench → `Intake Gate & Stress Lab` | Live fail-closed CSV defense + live stress curve + takeaways |

---

## Detailed Step-by-Step Choreography

---

### Segment 1 — Opening, Proxy Boundary & NIST AI RMF (`0:00–1:30` · 1.5 min)

- **Speaker:** Jainil  
- **Demo Driver:** Krati  
- **Screen:** `Threat Walkthrough` → `1. Overview & Data`

| Driver Action (Krati) | What to Explain & Say (Jainil) |
|---|---|
| Rest cursor briefly near the top **OFFLINE HMDA RESEARCH PROXY** notice strip, then hover over the 4 top metrics (`23.7M+`, `0.853`, `ε = 3.994`, `5 / 6`). | **Introduce the project & boundary immediately:** "Hi everyone, I'm Jainil and this is Krati. For Track B, we built an offline AI Threat Intelligence and audit pipeline for mortgage outcome modeling. Right up front, we want to be crystal clear about our **proxy boundary**: Fannie Mae Desktop Underwriter is **public deployment context only**. We never accessed, queried, or replicated Desktop Underwriter. Everything you'll see runs offline on public CFPB/FFIEC HMDA data predicting *reported historical application outcomes* — not creditworthiness, not approval advice, and not legal compliance." |
| Scroll smoothly down to the **Proxy Boundary & NIST AI RMF Alignment** table at the bottom of Tab 1. | **Frame the course objective:** "Because the core objective of CMPE 253 is AI Threat Intelligence — not just chasing high accuracy — we structured the entire repository around **NIST AI RMF**: **Govern** (strict non-claims, feature firewalls, and a signed 2025 test-protocol freeze), **Map** (a MITRE ATLAS-informed threat register), **Measure** (empirical privacy, fairness, explainability, and robustness experiments on 2023–2025 HMDA data), and **Manage** (evidence-backed residual risk updates and executable code guards). In the last five minutes, we'll switch to our **Live Workbench** and actually run the models and defenses live." |

---

### Segment 2 — Data Contract, Feature Firewall & Utility Baselines (`1:30–3:30` · 2.0 min)

- **Speaker:** Jainil  
- **Demo Driver:** Krati  
- **Screen:** `Threat Walkthrough` → `1. Overview & Data`

| Driver Action (Krati) | What to Explain & Say (Jainil) |
|---|---|
| Scroll back up to the two side-by-side sections: **Utility Baselines (2024 Validation)** and **Feature Firewall & 2023 Missingness**. | **Explain scale & label discipline:** "On the data engineering side (`J-01` to `J-04`), we ingested official 2023 and 2024 national HMDA Snapshot LAR files — **23.7 million+ rows scanned** (`11.48M` in 2023, `12.23M` in 2024). For our primary binary task, `action_taken` codes 1 and 2 map to positive, code 3 maps to negative, codes 4–8 are excluded with full counts logged, and any unknown code **fails closed** rather than silently slipping into training." |
| Point to the **Feature Firewall** table (`Allowlist 10`, `Audit-Only 4`, `Forbidden 7`). | **Highlight anti-leakage controls:** "We enforce a hard three-way column firewall in code: only **10 allowlisted features** ever enter model `X`. Four **protected attributes** (`race`, `ethnicity`, `sex`, `age`) are held strictly for Krati's fairness audits and hard-blocked from training. Seven **forbidden columns** — including post-decision `denial_reason_1..4` and lender ID `lei` — raise an immediate error if anyone tries to include them." |
| Click **`Inspect 2023 missingness rates & SHA-256 provenance`** to expand the collapsible drawer for ~15 seconds, then collapse it again. | **Elaborate on provenance & real-world missingness:** "Two details matter for threat intelligence: first, we record cryptographic **SHA-256 hashes** for every annual Snapshot LAR zip in `data/download_manifest.json` as an integrity control. Second, real HMDA data has heavy natural missingness — roughly **33% in CLTV and DTI** — which directly motivated our input-integrity stress test later. Every imputer and scaler is fit strictly on the **80,000 2023 member rows**; **20,000 disjoint 2023 rows** are held out for membership inference, **100,000 2024 rows** are used for validation, and **2025 stayed sealed** until we jointly signed our protocol freeze." |
| Hover over the **Utility Baselines** bar chart (`HGB 0.853` vs `Logistic Reg 0.795`). | **Explain preselection:** "Before running any security or fairness audit, we trained Logistic Regression as a reference (`0.795` AUROC) and **preselected `HistGradientBoostingClassifier`** as our audit model — reaching **`0.853` AUROC**, **`0.934` AUPRC**, and **`0.116` Brier score** on 100,000 real 2024 rows. Preselecting the model *before* auditing prevents cherry-picking." |
| — | **Handoff line (Jainil → Krati):** "With the data contract and audit model locked down, I'll hand it over to Krati to walk through our MITRE ATLAS threat model and how we mapped our six risks." |

---

### Segment 3 — Threat Model & MITRE ATLAS Register (`3:30–5:30` · 2.0 min)

- **Speaker:** Krati  
- **Demo Driver:** Jainil  
- **Screen:** `Threat Walkthrough` → `2. Threat Model`

| Driver Action (Jainil) | What to Explain & Say (Krati) |
|---|---|
| Click tab **`2. Threat Model`**. Toggle the segmented button to **`Inherent`** first. | **Introduce the 6 frozen hypotheses (`K-01`):** "Thanks, Jainil. Before measuring anything, we formalized six risks in `reports/threat_register.yaml` scored on a 5×5 Likelihood × Impact matrix. Here is our **inherent** risk posture before empirical testing: `R1` Membership Inference, `R2` Input Integrity / Missingness, `R3` Training Data Poisoning, `R4` Unequal Error Rates, `R5` Temporal Drift, and `R6` Explanation Quality." |
| Point to the **Category** column (`ATLAS / Adversarial` vs `Reliability / Socio-Tech`), then click row **`R1`** and then row **`R3`** so the detail callout updates below the matrix. | **Spotlight AI Threat Intelligence rigor:** "One deliberate choice we made for this course is **intellectual honesty in threat attribution**. Only **two** risks — `R1` Membership Inference and `R3` Data Poisoning — are mapped to adversarial **MITRE ATLAS** techniques. We explicitly kept `R2`, `R4`, `R5`, and `R6` labeled as **reliability or socio-technical risks** rather than pretending natural market drift or missing fields are automatically an adversary." |
| Toggle the matrix switch from **`Inherent`** → **`Residual (K-06)`** so the class sees chips move downward on the heatmap. | **Preview the Measure → Manage loop:** "When we toggle to **Residual**, you can see how empirical evidence shifted scores downward where controls worked (`R1`, `R2`, `R5`, `R6`), kept `R4` high where disparities persisted, and kept **`R3` explicitly marked `untested`**." |
| Expand **`Evidence Inventory (17 claims, observations & hypotheses)`**, click **`project_observation`**, then click **`untested`** (shows `E17`), then collapse it. | **Explain evidence separation:** "We also maintained a 17-item Evidence Inventory separating public context claims (`E01–E05`), measured project observations tied to exact `run_id`s (`E06–E10`), hypotheses (`E11–E16`), and untested scope (`E17` poisoning). That way no claim ever gets overstated." |
| — | **Handoff line (Krati → Jainil):** "Let's dive into our first adversarial risk — `R1` Membership Inference and our DP-SGD defense — which Jainil implemented." |

---

### Segment 4 — Privacy Threat: DP-SGD vs. Membership Inference (`5:30–7:45` · 2.25 min)

- **Speaker:** Jainil  
- **Demo Driver:** Krati  
- **Screen:** `Threat Walkthrough` → `3. Privacy (R1)`

| Driver Action (Krati) | What to Explain & Say (Jainil) |
|---|---|
| Click tab **`3. Privacy (R1)`**. Pause on the 4-metric strip (`Achieved ε = 3.9943`, `δ = 1.25e-5`, `ΔAUROC -0.0273`, `MIA AUC 0.5001`). | **Explain the controlled experimental design (`J-05` / `J-06`):** "For privacy, we deliberately avoided a messy model-by-control factorial. Instead, we trained one **matched MLP pair** (`[64, 32]` architecture, same 80,000 2023 training members, same 100,000 2024 validation set): one standard non-private MLP and one **Opacus DP-SGD** MLP on CPU." |
| Hover over the **Matched MLP Utility Trade-Off** chart, then scroll slightly to the **Opacus Accountant Provenance** table. | **Highlight the DP-SGD reporting rule (key course point!):** "First, the **utility cost** of formal differential privacy is real and measurable: AUROC moves from **`0.834` down to `0.807`** — about a 2.7-point drop. Second, notice the accountant provenance table: we *requested* a target `ε = 4.0`, but we never report a requested target as a guarantee. We log the `PRVAccountant`'s **achieved `ε = 3.9943`** at **`δ = 1.25e-5` (`1/N`)**, with noise multiplier `σ = 0.6021`, gradient clip `C = 1.0`, over `471` steps under **`record_level` adjacency**. And we explicitly do *not* claim person-level privacy because one person can submit multiple mortgage applications." |
| Point to the **Confidence-Score MIA** gauges (both markers sitting right on the `0.50` dashed chance line with 95% CIs). | **Explain the MIA methodology & honest caveat:** "To test empirical leakage, we ran a black-box confidence-score Membership Inference Attack using **20,000 2023 members vs. 20,000 disjoint 2023 non-members** at a balanced 1:1 prior — crucially, **never** using 2025 as non-members, which would conflate temporal drift with membership leakage. Both models land right around **0.500 AUC** (random chance: `0.4993` non-private, `0.5001` DP-SGD). What does this mean for threat intelligence? It lowers `R1` likelihood **for this black-box confidence-score attack only** — it does *not* prove immunity against stronger shadow-model or white-box adversaries, which is why DP-SGD's formal mathematical bound still matters." |
| — | **Handoff line (Jainil → Krati):** "Now that we've looked at privacy in the matched MLP pair, Krati will walk through our fairness, explainability, and robustness audits on the preselected boosted-tree model." |

---

### Segment 5 — Fairness Audit & Mitigations (`7:45–9:45` · 2.0 min)

- **Speaker:** Krati  
- **Demo Driver:** Jainil  
- **Screen:** `Threat Walkthrough` → `4. Fairness (R4)`

| Driver Action (Jainil) | What to Explain & Say (Krati) |
|---|---|
| Click tab **`4. Fairness (R4)`** (defaults to `applicant_sex`). Hover over the top metric strip (`0.440 → 0.284 → 0.062`). | **Explain unmitigated findings (`K-02`):** "Remember that protected attributes **never enter `X`** (`protected_in_X = false`). Even so, auditing our unmitigated HGB model on 100k 2024 validation rows reveals substantial outcome gaps relative to historical HMDA labels — for `applicant_sex`, Equalized Odds difference is **`0.440`** and Demographic Parity is **`0.160`**." |
| Toggle the attribute switch from **`applicant_sex`** → **`applicant_race_1`**. Point to `Underpowered Groups: 7 / 19`. | **Highlight statistical rigor (small-group protection):** "Switching to `applicant_race_1` shows why naive fairness metrics can mislead teams. Raw all-group max EO hits `1.000` only because **7 of 19 HMDA race codes have fewer than 50 validation rows** (`n < 50`). We explicitly flag underpowered slices and report **powered-group** metrics separately (`0.383` EO unmitigated, `0.210` DP), plus we found `35 of 58` intersectional cells are underpowered." |
| Expand **`View per-group rates & 2024 EO thresholds`** for ~10 seconds so the audience sees the `Underpowered (<50)` badges and exact sex thresholds (`0.40`–`0.75`), then switch back to **`applicant_sex`** and collapse the drawer. | **Compare both mitigations & governance trade-off (`K-03`):** "We tested two distinct mitigations without touching 2025: **2023 training reweighting** cuts Sex EO from `0.440` to **`0.284`** (`0.852` AUROC), and **2024 Equalized-Odds post-processing** drops Sex EO all the way to **`0.062`** and DP to **`0.051`** while preserving **`0.853` AUROC**. However, look at our warning box: we **kept `R4` residual risk at 16 (High)** because powered race EO remains `0.220` and deploying group-specific thresholds on sensitive attributes faces serious ECOA and Fair Housing Act legal constraints. Also, these gaps reflect association with historical HMDA outcomes — not causal proof of discrimination." |

---

### Segment 6 — Explainability, Input Stress & 2025 Temporal Holdout (`9:45–11:30` · 1.75 min)

- **Speaker:** Krati  
- **Demo Driver:** Jainil  
- **Screen:** `Threat Walkthrough` → `5. XAI & Robustness (R2, R5, R6)`

| Driver Action (Jainil) | What to Explain & Say (Krati) |
|---|---|
| Click tab **`5. XAI & Robustness (R2, R5, R6)`**. Hover over the top 4 metrics (`1.000`, `16.96×`, `-0.0322`, `-0.0084`). | **Introduce XAI as a threat surface (`K-04` → `R6`):** "In Threat Intelligence, unreliable explanations can hide model flaws during audits. On our HGB audit model, we evaluated **TreeSHAP** across three seeds (`42, 43, 44`) on 1,000 validation rows. Top-5 feature stability achieved a **`1.000` mean pairwise Jaccard**, and ablating those top-5 features moved model scores **`16.96×` more** than ablating random features — strong evidence of stability and behavioral faithfulness." |
| Point to the **Local TreeSHAP Illustration** card on the right (`SYNTHETIC_HMDA_LIKE_RECORD` tag). | **Point out privacy-safe explainability:** "Notice the amber tag on the local waterfall: **`SYNTHETIC_HMDA_LIKE_RECORD`**. Per our privacy policy, we never publish a row-level explanation for a real HMDA applicant — any local illustration uses a clearly labeled synthetic profile." |
| Point to the **Integrity Stress vs. 2025 Holdout** chart & table on the left. | **Contrast `R2` Missingness vs. `R5` 2025 Drift (`K-05`):** "Finally, we separated controlled input failure from real-world temporal drift. Under **`R2`**, masking just **10% of cells** across the top 5 non-sensitive features (`CLTV`, `DTI`, `loan_amount`, `income`, `loan_type`) drops AUROC by **`-0.0322`** (`0.853 → 0.821`) and Balanced Accuracy by **`-0.0505`**. Under **`R5`**, we opened our sealed **2025 HMDA holdout** (100k rows from 9.36M eligible) *only after* signing `T-01-2025-protocol-freeze.md`. One-year market shift moved AUROC modestly by **`-0.0084`** (`0.853 → 0.845`, max `|SMD| = 0.114`) — meaning sudden input-pipeline corruption hurts reliability roughly **4× harder** than a full year of macroeconomic drift." |
| — | **Handoff line (Krati → Jainil):** "Now Jainil will show how all of these measurements update our residual threat register — and then we'll switch into the Live Workbench to show the system running in real time." |

---

### Segment 7 — Residual Risk Summary & Live Code Guards (`11:30–13:00` · 1.5 min)

- **Speaker:** Jainil  
- **Demo Driver:** Krati  
- **Screen:** `Threat Walkthrough` → `6. Residual Risk & Guards`

| Driver Action (Krati) | What to Explain & Say (Jainil) |
|---|---|
| Click tab **`6. Residual Risk & Guards`**. Pause on the **Inherent → Residual** paired bar chart, especially the amber `UNTESTED` bar for `R3`. | **Walk the Manage closeout (`K-06`):** "Here is the complete Manage view: every single score change is computed directly from saved aggregate JSONs. `R1` dropped `12 → 6`, `R2` `12 → 9`, `R5` `12 → 9`, and `R6` `9 → 6`. `R4` remains `16`. Most importantly, look at **`R3` Data Poisoning**: it stays **`8 → 8` and `UNTESTED`**. Cryptographic SHA-256 checks and fail-closed schemas are preventive controls, *not* empirical proof of poisoning immunity." |
| Click **`Run all 6 guards`** (note: the first 5 complete in `<50ms` each; guard 6 runs live SHA-256 verification on the local `.csv.gz` files so let it stream while Jainil explains). | **Explain executable protections:** "Instead of only writing policies in a PDF, we enforce these protections in code. Krati just clicked **Run all 6 guards**, which executes our real Python validators live: blocking injected `denial_reason_1` and `applicant_race_1`, rejecting tampered `action_taken = 99`, catching 2025 fit leakage, verifying `0` MIA member overlap, recomputing the residual register deterministically, and checking the SHA-256 provenance of our local HMDA files." |
| Quickly open and close **`Artifact Traceability Ledger`** to show every committed `run_id` and `None (aggregate)` under Row Outputs. | **Transition to the live running product:** "Every metric we just showed traces back to a committed aggregate JSON with `row_level_outputs = false`. Now let's switch from walkthrough mode to **Live Workbench** to show the actual product running live." |

---

### Segment 8 — Live Product Demo A: Synthetic Sandbox & Live DP-SGD Pipeline (`13:00–15:30` · 2.5 min)

- **Speaker:** Jainil  
- **Demo Driver:** Krati  
- **Screen:** `Live Workbench` → `Synthetic Audit Sandbox`, then `Live Pipeline Runner`

| Driver Action (Krati) | What to Explain & Say (Jainil) |
|---|---|
| Click **`Live Workbench`** in the top bar (opens `Synthetic Audit Sandbox`). Click preset **`Low-risk`** (auto-scores live). | **Demo 1 — Real-time inference + live TreeSHAP:** "This sandbox runs our **real 80k-HMDA-trained HGB and Logistic Regression models** on a strictly synthetic record — never a real applicant. With a low-risk synthetic profile (60% CLTV, 20–30% DTI, $145k income), HGB scores high and computes a **live TreeSHAP waterfall** right below showing which features drove that score." |
| Click preset **`Missingness attack`** (auto-scores with `CLTV`, `DTI`, and `Income` masked!). Point to the **Missingness Δ** box. | **Demo 2 — Live `R2` Missingness Attack:** "Now watch what happens when we simulate an input-integrity failure (`R2`) by masking CLTV, DTI, and Income on the exact same synthetic record: the model stays online via its train-fitted imputer, and we immediately see the exact probability shift (`Missingness Δ`) and how TreeSHAP attributions reallocate." |
| Uncheck the mask boxes, change **`applicant_sex`** to `Female (2)` and **`applicant_race_1`** to `Black / African Am. (3)`, and click **`Score synthetic record`**. Point to `Protected Attr Δ: 0.0000` and the EO threshold line. | **Demo 3 — Live `R4` Protected-Attribute Invariance Proof:** "Next, Krati flips `applicant_sex` and `applicant_race_1`. Look at the green verification box: **`Protected Attr Δ = 0.000000`** — live proof that protected attributes cannot influence model `X`. Meanwhile, the line below shows how the 2024 EO threshold behaves for research comparison." |
| Check the red box **`Inject forbidden denial_reason_1 into X (Firewall test)`** and click **`Score synthetic record`**. Pause 3 seconds on the red **Blocked by Feature Firewall** alert! | **Demo 4 — Live Feature-Firewall Defense:** "Now what if a bug or insider tries to pass post-decision `denial_reason_1` or `action_taken` into model `X`? Our real `assert_no_forbidden_in_features()` firewall immediately intercepts and blocks the request before inference ever happens." |
| Click sub-tab **`Live Pipeline Runner`**. Click **`Run`** on **`1. Data Contracts & Split Smoke`** (`<1s`), then click **`Run`** on **`3. DP-SGD + Confidence MIA`** (`~5–8s`). | **Demo 5 — Real Opacus DP-SGD training live:** "To prove the full audit engine runs end-to-end without touching our real HMDA outputs, our Pipeline Runner executes any stage in an isolated sandbox (`outputs/demo/live_runs/`). Right now, Python is training a **real PyTorch Non-Private MLP and Opacus DP-SGD MLP live on CPU**, computing the PRVAccountant's **achieved `ε`** and disjoint confidence-score MIA AUC on the fly with a fresh `run_id`." |
| — | **Handoff line (Jainil → Krati):** "While that fresh run ID and achieved epsilon are right on screen, I'll hand it to Krati for the last live workbench demo — our fail-closed data intake gate and live missingness stress lab — plus our closing takeaways." |

---

### Segment 9 — Live Product Demo B: Intake Gate, Stress Curve & Closing (`15:30–17:30` · 2.0 min)

- **Speaker:** Krati  
- **Demo Driver:** Jainil  
- **Screen:** `Live Workbench` → `Intake Gate & Stress Lab`

| Driver Action (Jainil) | What to Explain & Say (Krati) |
|---|---|
| Click sub-tab **`Intake Gate & Stress Lab`**. Click **`Clean Synthetic Batch`** (auto-validates — all 4 gates green `PASS`). | **Demo 6 — Live Intake Gate (Clean vs. Poisoned vs. Leaked):** "On the left is our live **Data-Intake Gate**. A clean synthetic CSV passes all four checks: schema completeness, zero forbidden/protected features, valid `action_taken` mapping, and zero 2025 leakage." |
| Click **`Tampered / Poisoned Action Code 99`** (auto-validates — Gate 3 turns red `BLOCKED`). | **Show fail-closed defense (`R2`/`R3`):** "When an upstream feed injects an unreviewed or tampered `action_taken = 99`, Gate 3 fails closed immediately with `UnknownActionCodeError` — preventing silent label corruption." |
| Click **`Forbidden Leakage + Protected + 2025 Fit Leak`** (auto-validates — Gates 2 and 4 both turn red `BLOCKED`). | **Show multi-layer defense (`R4`/`R5`):** "And when a batch includes `denial_reason_1`, `applicant_race_1`, and a `2025` record together, both the Feature Firewall and the 2025 Temporal Seal trigger simultaneously and reject the batch." |
| On the right (**Live Missingness Stress Curve**), drag the slider to **`25%`** (or **`30%`**) and click **`Compute stress curve`**. | **Demo 7 — Live `R2` Stress Sweep:** "On the right, an auditor can drag the missingness rate and select specific non-sensitive features to run a live degradation curve using our real `mask_cells_as_missing()` engine — showing how quickly AUROC and Brier score erode under pipeline failure so teams can set concrete missingness alert thresholds." |
| Pause cleanly on screen (no extra clicks). | **Strong 30-second closing (Krati, with Jainil nodding):** "To summarize what we built for CMPE 253: (1) a fully reproducible, CPU-runnable offline AI Threat Intelligence pipeline evaluated on **23.7M+ scanned HMDA records** and a post-freeze 2025 holdout; (2) disciplined Threat Intelligence governance — separating ATLAS adversarial risks from reliability risks, reporting **achieved `ε = 3.9943`** instead of targets, flagging underpowered fairness groups, using synthetic-only local SHAP explanations, and keeping **R3 Poisoning honestly marked untested**; and (3) executable code guards and a live audit workbench that enforce every control in practice. Thank you — we're happy to take questions!" |

---

## Q&A Ownership & Crisp 20-Second Answers

| Likely Professor Question | Lead Responder | Crisp Answer |
|---|---|---|
| **"Why didn't you test Fannie Mae Desktop Underwriter directly?"** | **Jainil** | DU is proprietary and gated; probing live lender systems violates ethics and course rules. We treat DU strictly as public deployment context and audit a reproducible offline HMDA proxy. |
| **"Your non-private MLP also got ~0.50 MIA AUC — was DP-SGD unnecessary?"** | **Jainil** | No. Near-chance confidence MIA on 80k tabular rows only shows a *simple black-box threshold adversary* has weak leverage. DP-SGD still gives a formal mathematical **record-level** guarantee (`achieved ε = 3.9943`, `δ = 1.25e-5`) against stronger shadow-model or white-box attacks at a measured `-0.027` AUROC cost. |
| **"Why is R4 (Fairness) still residual 16 if EO post-processing cut Sex EO from 0.440 to 0.062?"** | **Krati** | Powered race EO stayed `0.220`, `35/58` intersectional cells were underpowered (`n < 50`), and deploying group-specific thresholds on sensitive attributes faces ECOA / Fair Housing Act legal constraints — so residual governance risk stays high. |
| **"Why is R3 (Data Poisoning) marked UNTESTED?"** | **Krati** | We did not run poisoning injection attacks. SHA-256 manifests and fail-closed schema checks are preventive controls, not empirical proof of poisoning robustness. Keeping `R3` untested prevents false assurance. |
| **"Why didn't you test 2025 on the privacy MLP too?"** | **Jainil** | Our MIA design specifically avoids using 2025 as non-members because temporal shift would confound membership leakage. For `R5` temporal drift, our frozen protocol (`T-01-2025-protocol-freeze.md`) scoped 2025 strictly to the preselected HGB audit model. |
| **"How do you prevent row-level data leakage in Git or the demo?"** | **Both** | `data/` and `outputs/` are gitignored, every experiment asserts `row_level_outputs: false`, local user paths are stripped by our demo loader, and all 49 pytest tests run on synthetic fixtures with zero HMDA files required. |

---

## Silent Recovery Playbook (For the Driver Only)

- **If a live Workbench request stalls or errors:** Calmly switch to the pre-opened `outputs/demo/threat_intel_demo.html` tab (all 6 walkthrough tabs + verified guard snapshots work with zero server).
- **If the browser has any issue:** Open a terminal and run `make demo-probes` (prints all 6 live protection guards in terminal) or `make smoke` (runs end-to-end synthetic pipeline).
- **If you run short on time (at minute 12:00):** Skip `Live Pipeline Runner` (Stage 3 DP-SGD takes ~6s) and focus strictly on **Synthetic Audit Sandbox** (Firewall block + Invariance) and **Intake Gate** (Code 99 block) — those two alone take 2.5 minutes and hit every core AI Threat Protection objective!
