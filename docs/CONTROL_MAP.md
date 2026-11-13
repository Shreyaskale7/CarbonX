# Controls map: what an assurer looks for, and what CarbonX gives

This maps the controls that carbon-accounting practitioner sources name (calculation logs, version control of
factors, documented assumptions, who entered a figure, a trail from a figure back to its source) to where
CarbonX provides each one, and says plainly where it does not.

**Not checked:** the text of ISO 14064-3 (the verification standard) was not read for this document. Before
anyone relies on this map for an assurance engagement, compare it with the standard and with the verifier's own
checklist. CarbonX is a research prototype and decision support. It does not verify emissions, issue an
assurance opinion, or replace an accredited verifier, and it is not accredited.

| Control an assurer expects | Where CarbonX provides it | Limit |
|---|---|---|
| A calculation log: inputs, formula, result | `calculations.json` in the evidence pack: one card per figure with the typed program, the pinned inputs and the exact result, plus a check that it equals the printed figure | Covers the engine's calculations, not a plant's own spreadsheets |
| Version control of emission factors | Factors are superseded, never overwritten; each calculation pins the factor row; `docs/RESTATEMENTS.md` lists every revision of CEA's grid factor | Only the factors loaded into the registry |
| A documented, repeatable choice of factor version | Four named policies; the report records which was used; re-running `AS OF` the same time gives identical bytes | Which policy BEE intends is unresolved (`docs/RQ3_FINDINGS.md`) |
| Documented assumptions and boundary | `boundary_tags.json`: each activity tagged inside or outside the gate, with a written basis; targets marked `assumed` vs `notified` | A tag is the user's judgement; CarbonX does not decide the boundary |
| Who entered or changed a figure, and when | Database triggers write an audit event for every change, with actor and reason; the log is hash-chained | Tamper-evident, not tamper-proof; the actor is as good as the login in front of it |
| A trail from a figure to its source document | Each document's SHA-256 is recorded at upload and appears on the figure's card | A hash proves a file is unchanged, not that the file is true; CSV imports attach no document |
| Evidence that the report was not changed afterwards | `report.sha256`, `MANIFEST.json`, and `verify_pack.py` (standard library only; `--recompute` rebuilds the forms) | Detects change; says nothing about whether the original was right |
| Uncertainty stated honestly | Factor ranges only from published IPCC ranges; otherwise a point estimate, said so | Extraction uncertainty is not calibrated yet (see paper limitations) |
| Locked reporting periods | **Not built.** Needs team and guide sign-off (`docs/SCOPE_PROPOSAL.md`) | |
| Approval workflow, roles, sign-off | **Not built, and out of scope** | |
