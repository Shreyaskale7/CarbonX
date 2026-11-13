# The paper, explained: what is in it, how it was made, and why

Paper: "One Rule, Several Numbers: Version and Series Ambiguity in the Grid Emission Factor of India's
Carbon Credit Trading Scheme" (`paper/main.tex`; PDF `paper/CarbonX_paper.pdf`).

## 1. The one-sentence story

India's compliance procedure says to use "the latest average grid emission factor" from the Central
Electricity Authority (CEA). We collected every version CEA has published and showed that this rule does
**not** pick one number. The same plant, with no change in operations, can report different emission
intensity, and be owed a different number of carbon credits, depending on how "latest" is read.

## 2. The data (everything comes from two public sources)

| Source | What we took | How |
|---|---|---|
| CEA "CO2 Baseline Database for the Indian Power Sector" | All 23 published versions (v1.0, Nov 2006, to v22.0, Aug 2026): every workbook and user guide | Downloaded from cea.nic.in. The file address and a SHA-256 checksum of each file are recorded in `data/cea/manifest.json` and `versions.csv`. |
| BEE "Detailed Procedure for Compliance Mechanism under CCTS" | The rule's wording, the entitlement formula, the Forms | Read from the PDF BEE publishes (45 pages). Quotations were checked word for word. |

How the CEA workbooks became a table (`src/carbonx/ingest/cea.py`):
- One parser reads the `Results` sheet of every version (the layout changed twice, so it handles three shapes).
- CEA renamed its factors over the years, so every row label is mapped by hand to one of 11 factor series. A label
  that is not mapped **stops the run**, so nothing is silently dropped or merged.
- Each value is stored exactly as found, at full precision, with its sheet and cell (for example `Results!G36`) and CEA's own row label.
- Result: `data/cea/factors.csv` has **2,071 values** (884 all-India; the rest are regional values from early versions) for
  financial years FY2000-01 to FY2025-26 (26 years). `versions.csv` has one row per version with its stated date.
- A version's date is the date written inside its own workbook, not a publication date.

Not used anywhere in the paper: any plant data, any real bill. The paper's numbers use no plant at all.

## 3. How every number, table and figure is produced

`python scripts/paper_build.py --figures` reads only `factors.csv` and `versions.csv` and writes:
- `paper/numbers.tex`: every number in the text, as a named macro (for example `\gapReadings` = 4.87).
- `paper/tables/*.tex`: the three table bodies.
- `paper/figs/*.pdf`: the three figures (drawn with matplotlib).

`main.tex` contains **no number of its own**; `tests/test_paper.py` fails if one is typed in. `paper_build.py --check` fails if a
committed number differs from what the data give. The paper prints the SHA-256 of the two data files so a reader can confirm
they are the same ones. This is why you can say "every figure in the paper is reproducible by one command."

## 4. Section by section: what, how, why

**I. Introduction.** Why it matters: electricity emissions are multiplication (kWh times factor); proving which factor was
used is the hard part. We state the problem narrowly and do **not** claim that factor revisions matter is new: the GHG
Protocol already requires recalculation when factors are updated. Three contributions: (1) the registry, (2) how far apart the
readings of the rule are, (3) how big yearly changes are and how well the missing year can be predicted.

**II. Data and method.**
- *The registry*: Section 2 above.
- *Definitions*: a **step** is the first-published year-on-year change (what a reporter saw when a new year first appeared). A
  **revision** is how much CEA later restates a year's value. Steps that CEA itself flags as a change of method are excluded.
- *The key equation.* For a plant with fixed fuel use C, electricity use E and production P, intensity is GEI = (C + E f)/P. If s is the
  share of baseline emissions from purchased electricity, changing the factor from f_b to f_a changes intensity by exactly
  **s times (f_a / f_b - 1)**. This is algebra, not a model, and uses no plant data. It is why every percentage in the paper is
  qualified by the Scope 2 share s.
- *Predicting the missing year*: each year's first-published value is the target. Each forecast uses only values from versions published
  **before** it (no look-ahead). Models: last year's value (naive), drift, recent drift, linear trend, AR(1). Bands come from earlier
  naive errors; their coverage is measured out of sample.

**III. What the rule allows.** The BEE text leaves three things open: (a) "latest" as of when, (b) which of CEA's several averages,
(c) whether the baseline-year factor must be reused. Findings:
- Version 22 (the first that covers FY2025-26) is dated **1 August 2026** in its own workbook, after reports for that year were due.
- Reading A, "latest when reports were due": the FY2024-25 factor from v21 = **0.7097**. Reading B, "latest once FY2025-26 exists":
  **0.6751** from v22. They differ by **4.87%**.
- CEA's four all-India average series for FY2025-26 range from 0.6751 to 0.8226, a spread of **21.85%**. The procedure does not name one.
- Table I applies the equation with FY2023-24 as the baseline year (factor 0.7275): the baseline-year reading gives 0% change, the
  deadline reading -2.45% times s, the post-publication reading -7.20% times s.

**IV. Materiality.** By the equation, a factor change of d percent moves a plant's total by s times d percent. Three kinds of change:
choice of series (21.85%), reading of "latest" (4.87%), CEA restating a past year (at most 0.78%). Using 5% as the reference
level of significance: **the choice of series alone crosses 5% once the Scope 2 share exceeds 23%**; neither the reading of "latest"
nor a past-year revision ever crosses it. A new paragraph, "Effect on credits", shows that two readings differ in a plant's entitlement by
exactly E times (f' - f) tonnes, whatever its target and production, so the ambiguity reaches the number of certificates, not only the intensity.

**V. How large are yearly changes?** For the longest all-India series (weighted average including imports): 25 first-published steps;
**18 exceed 1%**, **4 exceed 3%**, median 1.25%, maximum 6.01%. Once published, a year is restated by a median of 0.07% and at most 0.96%.
So *which year's* factor is used matters more than *which version* of it. The steps are of the same size as the 1 to 3% reductions,
but they reach a plant only through s.

**VI. Predicting the missing year.** Over 20 years, using last year's value misses by **1.99%** on average (RMSE 2.41%, worst 5.70%).
None of the four alternative models has a lower mean error. A band built from earlier errors contained 10 of 12 later values at the 80%
level and 11 of 12 at 90%. For the series with renewables and captive plants, the published FY2025-26 value (0.6751) fell **outside** the
90% band (0.6874 to 0.7400). Meaning: next year's factor cannot be reliably guessed, so the rule cannot be applied "in advance" safely.

**VII. Discussion.** Four changes that would give the rule one number: name the series by its exact title; fix the vintage (for example,
the factor for the compliance year as published in the first version that covers it); require the report to state the version and series;
publish equivalence factors for multi-product plants. These are suggestions from the text alone. We also mention the prototype
(CarbonX) that keeps every version and drafts BEE's Form I and Form A, and say it is decision support, not verification.

**VIII. Limitations (what to say before the mentor asks).**
1. The BEE file has no version label, and we could not compare it with a separately notified copy.
2. Baseline year, the notified targets and the treatment of process emissions come from a published summary (ICAP), not the gazette.
3. No real or synthetic plant enters any number; no sector is placed on the curve (we have no cited sector shares).
4. We do not know what verifiers actually applied in the first cycle.
5. The forecasting results rest on about 20 values of one series.
6. Version dates are the dates inside the workbooks.
7. The data are compiled from CEA's workbooks, are not an official CEA product, and say nothing about any entity's compliance.
8. The 5% level is the one commonly applied in practice; the SBTi chapter we cite requires recalculation for significant changes without stating a figure.
9. The reporting date is not fixed by the procedure in a way we could confirm (its wording and secondary sources differ); version 22 postdates both.

**Reproducibility and Acknowledgment.** The registry is open in the repository; because CEA's copyright policy asks for prior permission,
a request has been sent and the registry will get a DOI after CEA replies. The acknowledgment also states that AI assistance was used.

## 5. The three figures

| Figure | What it shows | Data | How it is drawn |
|---|---|---|---|
| **Fig. 1** Candidate factors | The six numbers a verifier could pick for FY2025-26: the baseline-year factor (v20, 0.7275), the latest factor at the reporting date (v21, 0.7097), and the four all-India average series in v22 (0.6751, 0.6780, 0.8182, 0.8226) | One value per row from `factors.csv` | One marker per value on a factor axis (squares and triangles for single readings, dots for the four v22 series); values labelled |
| **Fig. 2** Sensitivity | How much a factor change moves a plant's total, against its Scope 2 share | Three effect sizes computed from the data: series choice 21.85%, "latest" 4.87%, revision 0.78% | Straight lines from 0 at share 0 to the effect at share 100 (they are straight because of the equation); a line at 5% marks the threshold; the crossing at 23% is where the series line meets it |
| **Fig. 3** Yearly changes | Size of each first-published year-on-year change | The 25 first-published steps of the weighted average including imports | One bar per year, absolute size; the shaded band marks 1 to 3% (the reference reductions) |

Tables: **I** (readings, from `scripts/rq3_compliance.py`), **II** (steps and revisions for the long all-India series), **III** (the forecast
models: error, years beaten, sign-test p). Forecast code is `src/carbonx/forecast/nowcast.py`.

## 6. Questions a mentor may ask, and honest answers

- *Is this new?* The finding that this specific rule admits several numbers, with the factor history behind it, is our contribution. Recalculation
  on factor change is not new (GHG Protocol requires it) and we say so.
- *Where is the plant data?* There is none in the paper, on purpose: the claim is about the rule, via the equation. Sector effects need cited Scope 2
  shares, which we do not have; we say so.
- *Are the targets (1 to 3%) real?* No. We use them only as reference sizes to show how large the factor effects are. Summaries of the notified rules
  differ, and we have not read the gazette.
- *Why 5%?* It is the level commonly applied in practice for significant change; we state that the standard we cite does not give the figure.
- *Can I reproduce it?* Yes: `python scripts/paper_build.py --check` and `pytest tests/test_paper.py`.
- *What is the weakest point?* The sources for targets and baseline are secondary, and the BEE file is unlabelled. Both are in Limitations.
