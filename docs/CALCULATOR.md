# Bills calculator

`src/carbonx/api/static/calculator.html` is one HTML file. A visitor types, pastes or loads monthly electricity bills and gets:

1. emissions per month and per financial year, each with the CEA factor, version and workbook cell used; optional **Scope 1 fuels**
   (tonnes x net calorific value x BEE Annexure IV factor x oxidation factor, the ledger's own formula; the calorific value is never assumed);
2. the change between two years split exactly into **your own use** and **the grid factor**:
   `E_c f_c - E_b f_b = (E_c - E_b) f_b + E_c (f_c - f_b)`;
3. how far the figure moves if CEA restated a year, and for FY2025-26 the three readings of BEE's "latest" factor;
4. a downloadable calculation sheet (JSON) holding the rows, the factor rows, the results and its own SHA-256.

Bills never leave the browser: there is no server call. Files chosen for fingerprinting are hashed locally.

## Re-checking a sheet

    python -m carbonx.compliance.bills_calc sheet.json

It recomputes every figure from the sheet's own rows and factor rows (exact fractions) and checks the SHA-256.

## What it is not

Scope 2 (purchased electricity) and, if entered, Scope 1 fuels; no Scope 3. One national series, `grid.weighted_avg_incl_re_captive.incl_imports`, FY2016-17 to
FY2025-26. It takes the user's figures as entered and cannot tell whether they are true. Decision support, not
verification or assurance. PDF bills are not read in the page; extraction stays in the ledger (and is weak on scans).

## Files

- `frontend/calculator.template.html` and `scripts/build_calculator.py` (`--check` in CI) build the page with the factor table embedded.
- `src/carbonx/compliance/bills_calc.py` is the reference arithmetic. It is outside the engine-version files, so old reports are unaffected.
- `tests/test_calculator.py` also checks that the fuel formula equals the ledger's typed program (`engine.calculate.emissions`) exactly.
- `tests/test_calculator.py` checks the identity, day conservation, tamper detection and that the page's JavaScript gives the same
  emissions, split and sheet hash as the Python.

Added at one member's request; not yet signed by the team (see `SCOPE_PROPOSAL.md`).


## Added 2026-12-11: market-based figure, yearly CSV, save in browser

- **Market-based electricity.** Per financial year you may enter the kWh covered by renewable certificates or a renewable
  supply contract. Market-based tCO2 = (kWh - covered) / 1000 x the CEA grid factor, shown beside the location-based figure, labelled indicative in the page.
  No residual-mix factor is used because none is in our data. Whether a certificate or contract may be claimed is for the
  plant and its verifier. Rooftop solar used directly is already missing from the bill and must not be entered here.
  The sheet carries `covered_kwh` and `market_tco2`; `bills_calc.verify` recomputes them and refuses covered kWh above the
  year's electricity. Tests build sheets in the browser code and re-check them in Python, including forged market figures.
- **Yearly table as CSV**, and **Save / Restore** in the browser's own storage (nothing leaves the machine).
- The page is served at `/calculator` and linked in the site's navigation.
