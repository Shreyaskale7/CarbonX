# Scope proposal after the 26 Sep 2026 council review: NOT YET AGREED

`CLAUDE.md` says: *adding anything to the BUILD list requires whole-team
written agreement*. Removing things is just as much a scope decision. This
file proposes changes. **Nothing here takes effect until every member signs
below and the faculty guides confirm that each course's rubric is still met.**
Until then, `CLAUDE.md` and `docs/BUILD_PLAN.md` remain the scope.

Source: the LLM council verdict, `docs/council/council-report-20260926-2120.html`.

## Proposed cuts

| # | Component (CLAUDE.md BUILD list) | Proposal | Reason |
|---|---|---|---|
| 9 | Risk-weighted audit sampling (learning to rank) | **Cut** | Labels come from injected faults, which is circular (the build plan already admits this). All 5 advisors cut it. |
| 8 | Correlated uncertainty propagation | **Shrink** to IPCC fuel-factor ranges only | CEA publishes no uncertainty for grid factors, so the flagship grid example has no data. Invariant 6 forbids inventing it. |
| 11 | Verifier's workbench (Next.js) | **Shrink** to the existing FastAPI + static page | 4 of 5 advisors: the static page already walks the full provenance chain. As of 2026-10-05 it is a seven-page static site on the same API (no Node, no build step), with reports with verify, a review queue for extractions and an exception log. |
| — | arXiv preprint | **Cut**; keep the Zenodo DOI | Zenodo is the deliverable; arXiv adds effort, not evidence. |

## Proposed addition (needs the same sign-off as the cuts)

| Component | Proposal | Reason |
|---|---|---|
| Audit sampling by size (component 9, new method) | **Keep the component, change the method.** Built 2026-10-13: `src/carbonx/sampling/pps.py`, `docs/SAMPLING.md`, migration 0012. | Monetary-unit sampling needs no labels, so the circularity that got the learned ranker cut does not arise. It is a statistics and database component, not an AI/ML one, so it does not count towards the AI/ML rubric. |
| Meters, as the measuring half of a monitoring plan | **Add.** Built 2026-10-13: `src/carbonx/engine/meters.py`, migration 0013. | Gives activity data an uncertainty with a documented basis: the figure on a meter's calibration certificate, accepted only with the stored certificate. **This widens invariant 6 in `CLAUDE.md`** from two sources to three, so it needs explicit agreement, not just a signature on the list. |
| Anchors for the audit chain | **Add.** Built 2026-10-13: `src/carbonx/evidence/anchor.py`. | Narrows the stated limit of invariant 3 (a database owner can rewrite history). No new claim: tamper-evidence, not prevention. |
| Grid-factor nowcast and revision analysis (AI/ML) | **Add, in place of component 9.** Built 2026-10-12 at a team member's request: `src/carbonx/forecast/nowcast.py`, `docs/NOWCAST.md`, `docs/NOWCAST_RESULTS.md`. | It uses real data already in the registry, has a leakage-safe rolling backtest, and measures the cost of the "latest at the deadline" reading in RQ3. Result: last year's value misses by 1.99% on average over 20 years and no simple model beats it. Unlike learning-to-rank, its labels are not manufactured. |
| Compliance worksheets from BEE's forms | **Add.** Built 2026-11-10 at a team member's request, **without the written agreement `CLAUDE.md` requires**: `src/carbonx/compliance/` (entitlement under BEE's formula, a cited and versioned intensity target and baseline, gate-to-gate boundary tags, a Form I draft, a Form A draft), migrations 0015 to 0017, `docs/FORM_A_MAPPING.md`. | It turns a stored report into the figures BEE's Form I and Form A ask for, with every input cited and read AS OF the report's time. It reads reports and does not change the report engine, so stored reports still regenerate byte-identically. **Limits:** no target or baseline values are loaded (the notification has not been read); process-related emissions are not recorded; no certificate count is given; nothing is signed, and Form B is the verifier's alone. It is decision support, not a filing tool. |

If the team or the guides reject this, the code stays out of the report; nothing else depends on it.

## Proposed to keep, reshaped

| # | Component | Proposal |
|---|---|---|
| 7 | Document extraction (AI/ML) | **Pipeline built 2026-10-04 on synthetic bills** (`docs/EXTRACTION.md`): rule baseline, candidate-scoring model, leave-one-layout-out calibration, frozen-model test. Test result: 33.3% on unseen layouts (baseline 0%); confidence ranks well but is not calibrated. Real bills are still needed. *2026-12-11: v2 adds unit-aware candidates and review routing (v1 figures above; see `docs/EXTRACTION_LOLO.md`); not yet signed by the team.* **Decision point at week 4:** fewer than about 30 real bills means staying on synthetic data and saying so. |
| 10 | Credit lifecycle automaton (ToC) | **Built 2026-09-26**: 5-state DFA, inductive proofs of P1–P3, explicit-state model checker with shortest counterexamples and mutation tests (`docs/LIFECYCLE.md`). DB-level enforcement of δ added 2026-10-05 (migration 0009; tests pass on the local development Postgres, CI not yet run). Optional: TLA+. |
| 2 | Denominator (production basis) versioning | **Built 2026-09-26** (migration 0006, `engine/production.py`). GEI is computed per facility; it is withheld with a reason for multi-product plants until a conversion into an equivalent product is declared for each product (built 2026-10-13, migration 0011). This was already in scope, so no sign-off is needed. |
| 5 | Materiality engine + RQ1 curve | **Engine and sector-agnostic curve built 2026-09-26** (`materiality/assess.py`, `docs/RQ1_RESULTS.md`). Per-sector placement still needs cited Scope 2 shares *of the 2024-27 target basis* in `data/sector_scope2_shares.csv`. |

## Rejected by the council (recorded so nobody re-proposes them silently)

SEBI BRSR corpus, a CBAM extension and a policy paper. BRSR is company-level
disclosure, not plant-level gate-to-gate intensity, so it would not unblock
RQ1 or RQ3, and it is scope creep.

## Sign-off

| Member | Agree? | Date | Notes |
|---|---|---|---|
| ____ | | | |
| ____ | | | |
| ____ | | | |
| ____ | | | |
| Faculty guide(s): rubric still met for DBMS / AI/ML / ToC? | | | |

## Added later at one member's request, not yet signed by the team

Same status as the compliance module above: built without the whole-team written agreement CLAUDE.md requires.
Each is small, reads existing data, and can be removed without touching the ledger.

- Evidence pack (`src/carbonx/compliance/evidence_pack.py`): one report's files, manifest and a stdlib re-check script.
- Restatement log (`src/carbonx/ingest/restatements.py`, `docs/RESTATEMENTS.md`): every revision of CEA's grid factor.
- CSV import for monthly activity and production (`src/carbonx/ingest/activity_csv.py`).
- Controls map (`docs/CONTROL_MAP.md`). ISO 14064-3 was not read.

Proposed but NOT built, waiting for sign-off: locked periods, governance record for the factor rule, monitoring plan draft, report status with verifier notes.

## Added 2026-12-11 at one member's request, not yet signed by the team

- **Bills calculator** (`docs/CALCULATOR.md`): a browser page that turns a visitor's monthly electricity bills into emissions
  and splits a year-on-year change into the visitor's own use and the grid factor. Runs client-side, no accounts, no stored
  bills. Reuses the factor registry. Still outside the DO NOT BUILD list (no multi-tenant SaaS, no RBAC, no server storage).
