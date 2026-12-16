# Real institutional electricity bill collection

Collected on 15 December 2026 for CarbonX's local extraction evaluation.

**71 distinct bill documents from five institutions; 64 AI-visually-checked
consumption labels and seven unlabelled bills. No synthetic bills or utility
specimens are included. Independent human review remains pending.**

| Supplier | Actual bills | Labelled | Label meaning |
|---|---:|---:|---|
| PSPCL | 22 | 22 | Metered kWh, including two zero-reading cases |
| KSEB | 14 | 14 | Gross imported kWh, before solar banking/export adjustments |
| DHBVN | 9 | 9 | Gross imported kWh, not kVAh or net billed units |
| WBSEDCL | 8 | 7 | Metered consumption; one spot bill too unclear to label |
| CESC | 6 | 0 | Real bills; consumption labels too unclear to transcribe confidently |
| CleanMax | 12 | 12 | Solar electricity supplied; not grid electricity |
| **Total** | **71** | **64** | |

These are actual bills reproduced in documents published by the institutions
themselves, rather than anonymously uploaded customer documents. Publication on
an institutional website establishes provenance, not an open redistribution
licence or independent authentication by the utility.

## Where the data is

- `manifest.csv`: source URL, original PDF SHA-256, one-based PDF page, supplier,
  label, label meaning, review status, text checksum and local file paths.
- `exclusions.json`: duplicate pages, receipts, equipment invoices, illegible
  bill collages, and summary-only documents excluded from the count.
- [Local review index](../bills/public_real_20261215/REVIEW.html): expand a bill
  to inspect its image, label, source and preliminary redacted text.
- `data/bills/public_real_20261215/records/`: 71 text files and JSON sidecars.
- `data/bills/public_real_20261215/`: original source PDFs, rendered bill pages,
  OCR output, collection scripts and detailed local diagnostic results.

Originals and extracted text remain **git-ignored** under `data/bills/`, as
required by the project's existing handling convention. Only the manifest,
exclusion register, this documentation and evaluation script are tracked.
Do not move raw documents into the public repository or submission attachments
without reviewing identifiers and establishing appropriate reuse permission.
Automated redaction is preliminary, not a guarantee of anonymisation.

## Sources

- [Bejoy Narayan Mahavidyalaya: electricity consumption bills](https://www.bnmv.ac.in/images/uploads/Electricity%20consumption%20bills2.pdf)
  — eight bill pages; two payment receipts excluded.
- [Amity University: energy evidence](https://www.amity.edu/gurugram/pdf/miscellaneous/2023/7.1.2-facilities-for-alternate-sources-of-energy-and-energy-conservation.pdf)
  — nine grid bills and twelve solar-supply invoices. Duplicate solar and grid
  pages and five equipment-purchase invoices excluded.
- [The Cochin College: green audit](https://iqac.thecochincollege.edu.in/wp-content/uploads/2024/09/Green-Audit-Report-compressed_signed.pdf)
  — fourteen KSEB bills. Solar-bank statements and continuation pages are not
  counted as extra bills.
- [Government College Tanda Urmar: energy audit](https://gctanda.ac.in/downloads/NAAC/ssr/7.Institutional-Values-and-Best-Practices/7.1-Institutional-Values-and-Social-Responsibilities/7.1.3.-Quality-audits-on-environment-and-energy-regularly-undertaken-by-the-Institution/REPORT-OF-ENERGY-AUDIT-gksm.pdf?v=638443263834789926)
  — twenty-two bill front pages. Pages 38 and 40 cover the same reading period
  with different issued figures: retained as separate documents, explicitly
  linked as a revision group, not counted as independent consumption periods.
- [Maulana Azad College: institutional evidence](https://maulanaazadcollegekolkata.ac.in/pdf/AQAR/2022-23/6/6.4.3%20Institutional%20strategies%20for%20mobilization%20of%20fund.pdf)
  — six CESC bills, currently unlabelled.

## Label and evaluation boundaries

Labels were read from rendered consumption fields, with meter arithmetic
cross-checks where applicable. They were not produced by the extraction model.
`human_reviewed` and `consent` remain false: the AI did not impersonate a human
reviewer or invent owner consent. Public-source provenance is recorded separately.

The extraction input is the **bill's first-page text**, using native PDF text
where available and OCR otherwise, followed by preliminary redaction. Original
multi-page documents remain available through the source PDF. Never count a
bill's monthly history rows or continuation pages as additional invoices.

Run the existing model against this collection without training on it:

```powershell
.venv/Scripts/python.exe scripts/eval_public_real_bills.py
```

This writes `data/bills/public_real_20261215/evaluation.json`. It is a **local
diagnostic on provisional labels**, not a publication-ready accuracy estimate.
The model uses the existing synthetic training layouts only. No model code was
changed or tuned against these bills.

Before publishing evaluation numbers, a team member must check labels and
redactions against the originals, resolve reuse permissions, and document the
evaluation split. These bills are clustered by institution, customer and layout;
71 documents do not mean 71 independent layouts. Keep zero-kWh cases, solar
supply and grid imports separately visible in results. Do not apply a CEA grid
factor to the solar-supply invoices or automatically import any of this data
into the live emissions ledger.
