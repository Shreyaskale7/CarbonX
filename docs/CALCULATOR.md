# Bills calculator

`src/carbonx/api/static/calculator.html` is one HTML file. A visitor types, pastes or loads monthly electricity bills and gets:

1. emissions per month and per financial year, each with the CEA factor, version and workbook cell used; optional **Scope 1 fuels**
   (tonnes x net calorific value x BEE Annexure IV factor x oxidation factor, the ledger's own formula; the calorific value is never assumed);
2. the change between two years split exactly into **your own use** and **the grid factor**:
   `E_c f_c - E_b f_b = (E_c - E_b) f_b + E_c (f_c - f_b)`;
3. how far the figure moves across available CEA factor versions, plus illustrative FY2025-26 factor sensitivity (not a compliance-rule determination);
4. a downloadable calculation sheet (JSON) holding the rows, the factor rows, the results and its own SHA-256.

Bills never leave the browser: there is no server call. Files chosen for fingerprinting are hashed locally.

## Re-checking a sheet

    python -m carbonx.compliance.bills_calc sheet.json

It recomputes every figure from the sheet's own rows and factor rows (exact fractions) and checks the SHA-256.

## What it is not

Scope 2 (purchased electricity) and, if entered, Scope 1 fuels; no Scope 3. One national series, `grid.weighted_avg_incl_re_captive.incl_imports`, FY2016-17 to
FY2025-26. It requires confirmation of included electricity readings but cannot tell whether they are true. Decision support, not
verification or assurance. PDFs/images can be previewed locally beside the review form; automatic extraction stays in the ledger (and is weak on scans).

## Files

- `frontend/calculator.template.html` and `scripts/build_calculator.py` (`--check` in CI) build the page with the factor table embedded.
- `src/carbonx/compliance/bills_calc.py` is the reference arithmetic. It is outside the engine-version files, so old reports are unaffected.
- `tests/test_calculator.py` also checks that the fuel formula equals the ledger's typed program (`engine.calculate.emissions`) exactly.
- `tests/test_calculator.py` checks the identity, day conservation, tamper detection and that the page's JavaScript gives the same
  emissions, split and sheet hash as the Python.

Added at one member's request; not yet signed by the team (see `SCOPE_PROPOSAL.md`).

## Submission update: bill review and coverage

- Each included electricity row needs a meter/account alias, valid dates, a kWh/MWh unit,
  gross grid-import classification and explicit confirmation. Opening a local PDF/image
  attaches its SHA-256 to that row. Editing the reading, classification, metadata or source
  resets confirmation. A source need not be attached if it was checked separately; that
  absence remains visible. The public calculator does not promise automatic PDF extraction.
- Unconfirmed or invalid included rows pause the entire calculation and exports. The
  synthetic example is explicitly labelled and preconfirmed solely for demonstration.
- Same-meter overlaps, nested overlaps and repeated bill references block calculation.
  Different meters may overlap. Use consistent aliases. Exclude a superseded invoice with
  a reason instead of summing it with its replacement. Excluded rows remain in the JSON.
- Coverage is counted by day and meter, including leap years. Missing internal days and
  incomplete years are flagged. Matching calendar months is not proof of matching daily
  coverage; partial months and changed meter populations are flagged in comparisons.
  Allocation assumes uniform daily consumption. No annual extrapolation is performed.
- `first` remains the backward-compatible stored policy identifier, now labelled
  **Earliest available in this registry**. It does not imply the first publication or
  reconstruct a filing-date view. Exact factor versions remain embedded in each sheet.
- JSON exports include review records, source fingerprints, exclusions, assumptions and
  coverage warnings. CSV exports identify synthetic/user-confirmed data and partial years.
  Saved sessions retain review metadata and fingerprints, not original file bytes; reopen
  the source to preview it again. The status stays visible when printing.

### Real bill demonstration

Use **Load real bill case study**. See [the source, arithmetic and demo steps](REAL_BILL_CASE_STUDY.md).
It loads a provisional transcription of one PSPCL college bill, initially unconfirmed.
It proves a calculation workflow, not emissions reductions, model accuracy or entitlement to credits.

### Build and regression checks

```powershell
.venv/Scripts/python.exe scripts/build_calculator.py
.venv/Scripts/python.exe scripts/build_calculator.py --check
.venv/Scripts/python.exe -m pytest tests/test_calculator.py -q
node --test tests/calculator_review.test.cjs
```

For the optional full-page DOM interaction tests (no database or browser driver):

```powershell
npm install --prefix tmp/calculator-dom --no-save --package-lock=false --ignore-scripts jsdom
$env:NODE_PATH = (Join-Path (Get-Location) 'tmp/calculator-dom/node_modules')
node --test tests/calculator_dom.test.cjs
.venv/Scripts/python.exe -m carbonx.compliance.bills_calc tmp/calculator-check/real-case-sheet.json
```

The DOM tests exercise real page handlers for confirmation, editing, imports, exclusions,
source preview, exports, invalid renewable coverage and save/restore. They do not test visual
layout or the browser's built-in PDF renderer. The pure Node regressions run through pytest
when Node is installed. The calculator itself needs no npm packages, server or database.

If this Windows machine blocks Hypothesis's native DLL, the calculator-only tests can run
without the unrelated database/Hypothesis conftest and auto-loaded plugins:

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
.venv/Scripts/python.exe -m pytest --noconftest tests/test_calculator.py -q
```

This is a calculator-only check, not a substitute for the full PostgreSQL CI suite.


## Added 2026-12-11: market-based figure, yearly CSV, save in browser

- **Market-based electricity.** Per financial year you may enter the kWh covered by renewable certificates or a renewable
  supply contract. Market-based tCO2 = (kWh - covered) / 1000 x the CEA grid factor, shown beside the location-based figure, labelled indicative in the page.
  No residual-mix factor is used because none is in our data. Whether a certificate or contract may be claimed is for the
  plant and its verifier. Rooftop solar used directly is already missing from the bill and must not be entered here.
  The sheet carries `covered_kwh` and `market_tco2`; `bills_calc.verify` recomputes them and refuses covered kWh above the
  year's electricity. Tests build sheets in the browser code and re-check them in Python, including forged market figures.
- **Yearly table as CSV**, and **Save / Restore** in the browser's own storage (nothing leaves the machine).
- The page is served at `/calculator` and linked in the site's navigation.
