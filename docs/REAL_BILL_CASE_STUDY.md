# Real bill case study: the correct energy reading matters

This is a reproducible worked example using an actual PSPCL electricity bill published
by Giani Kartar Singh Memorial Government College, Tanda Urmar, in its energy-audit report.
It is not synthetic, but the transcription has been checked by AI, not independently
signed off by a human or authenticated by PSPCL. The calculator starts it unconfirmed.

## Source and transcription

[Institution-published energy-audit report, PDF page 18](https://gctanda.ac.in/downloads/NAAC/ssr/7.Institutional-Values-and-Best-Practices/7.1-Institutional-Values-and-Social-Responsibilities/7.1.3.-Quality-audits-on-environment-and-energy-regularly-undertaken-by-the-Institution/REPORT-OF-ENERGY-AUDIT-gksm.pdf?v=638443263834789926#page=18).

The original PDF SHA-256 is
`926f2878601e0064dccc378c54f1b02b5c0c1143bf3f8a6282c86d3c61cd1e00`.
The local collection record is `tanda_p018`; originals remain under
`data/bills/public_real_20261215/`. The website links the institution's original and embeds
only the relevant transcription, not a redistributed bill image or personal identifiers.

| Field | Reading on the source bill |
|---|---:|
| Old meter-reading date | 4 October 2022 |
| New meter-reading date | 1 November 2022 |
| Stated billing period | 28 days |
| Old kWh reading | 374,760 |
| New kWh reading | 375,975 |
| Multiplier | 1 |
| **Consumed energy** | **1,215 kWh** |
| Apparent-energy reading / charge basis | 1,238 kVAh |
| Bill amount | ₹19,460 |

The meter arithmetic is `(375975 − 374760) × 1 = 1215 kWh`.
Neither the 1,238 kVAh figure nor the ₹19,460 payment belongs in the kWh field.
The date interval is `[2022-10-04, 2022-11-01)`, consistent with the stated 28 days.

## Calculation and limits

The period falls entirely in FY2022-23. With **Newest available in this registry**,
CarbonX selects CEA v22.0, `Results!X14`, factor `0.7160031593941543 tCO2/MWh`
from the committed registry:

`1215 / 1000 × 0.7160031593941543 = 0.8699438386648975 tCO2`

The exported result is approximately **0.869944 tCO2**. The screen rounds to one decimal
place (0.9 tCO2); the JSON retains nine decimal places. This is a 28-day grid-electricity
estimate, not annual college emissions. It excludes other meters, fuels, process emissions
and other scopes. It establishes no reduction or entitlement to carbon credits.

Using 1,238 as if it were kWh would inflate this estimate by about **1.89%**. The example
therefore demonstrates a concrete data-quality problem that human review can catch.
It is not a measured claim that the extraction model has improved.

## Three-minute submission demonstration

1. Open `src/carbonx/api/static/calculator.html` directly in Chrome or Edge. The calculation
   works offline; opening the institution's source link needs internet. Keep the downloaded
   original available locally for the demonstration.
2. Select **Load real bill case study**. Point out the kWh, kVAh and rupee figures, and that
   calculation/export are paused pending review.
3. Open the source link to page 18, or use the local PDF/image chooser to show the original
   beside the entry. Check the date interval, meter arithmetic, unit and import classification.
4. Only after checking, tick the confirmation box. Show 1,215 kWh, the selected factor,
   estimated emissions and **28/365 days** coverage warning.
5. Download the JSON sheet. It records the source, review status, factor, assumptions,
   coverage and hash. Run `python -m carbonx.compliance.bills_calc <sheet.json>` to independently
   recheck its arithmetic and hash. This recheck does not authenticate the bill.
6. Change the unit to **kVAh** to demonstrate that calculation pauses. Restore kWh and
   reconfirm. This makes the benefit of review visible without inventing an accuracy score.

Use the separately labelled synthetic example for a multi-year decomposition demonstration.
One real bill cannot establish a year-on-year reduction.

## Before submission

- Have a team member personally check this source page; do not describe an AI-only
  transcription as independently verified.
- Keep the generated HTML and this guide locally as the offline demonstration copy.
- Local changes do not update GitHub Pages until committed and deployed through the
  repository's Pages workflow. No deployment is implied by a local build.
