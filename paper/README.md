# The IEEE paper

`main.tex` is an IEEE conference paper (`IEEEtran`). It contains **no number of
its own**: every figure in the text is a macro from `numbers.tex`, every table body
is a file in `tables/`, every graph is a PDF in `figs/`, and all of them are
written by one script from the open registry.

    python scripts/paper_build.py --figures    # data/cea/*.csv -> numbers.tex, tables/, figs/ (figures need matplotlib)
    python scripts/paper_build.py --check      # fails if a committed file differs from what the data give
    python scripts/paper_build.py --submit-check   # lists the open [VERIFY] items; fails while any remain
    pytest tests/test_paper.py                 # all of the above, plus agreement with docs/RQ1-3 and the nowcast

Compile with `pdflatex main && bibtex main && pdflatex main && pdflatex main`, or
upload the folder to Overleaf (it provides `IEEEtran.cls`). **This repository was
not compiled by its author's tools**: no TeX distribution was available when the
paper was drafted, so a first compile on Overleaf may show warnings to fix. The
tests check braces, environments, citations, references, macros and table
columns, not the typeset result.

## Why the numbers can be trusted, and what that does not cover

- They are computed from `data/cea/factors.csv` and `versions.csv` (their SHA-256
  prefixes are printed in the paper's Reproducibility section), by the same
  functions that write `docs/RQ1_RESULTS.md`, `RQ3_COMPLIANCE.md` and
  `NOWCAST_RESULTS.md`, and cross-checked against `docs/RQ2_RESULTS.md`.
- `tests/test_paper.py` fails if `main.tex` gains a literal number, if a
  committed table or number goes stale, or if the paper and the docs disagree.
- That makes the **numbers** reproducible. It does not make the **claims** true:
  the procedure text, the targets, the baseline year and the reference details are
  marked `\verify{...}` in red, 16 of them at the time of writing, and the paper
  cannot be submitted while any remain (`--submit-check`).

## Status (2026-11-12)

Every `erify{}` item has been resolved in the text: each is now either a cited statement or a stated
limitation (Section VIII of the paper). `python scripts/paper_build.py --submit-check` passes. What is
still open is not hidden in the paper, it is written there:

- the BEE file has no version label, and the notified targets, baseline year and treatment of process
  emissions come from a published summary (ICAP), not the gazette;
- the five-percent level is the one commonly applied in practice, cited to practitioner guidance;
- the reporting date is not fixed by the procedure in a way we could confirm;
- the registry is not yet deposited with a DOI, because CEA's permission request (sent 9 Nov 2026)
  has no reply.

`python scripts/paper_preview.py` writes `CarbonX_paper.pdf`, a rendering of `main.tex` in an
IEEE-like layout (not typeset by LaTeX). `CarbonX_paper_overleaf.zip` holds `main.tex`,
`numbers.tex`, `tables/` and `figs/` for a typeset copy on Overleaf (which provides `IEEEtran.cls`).

Updated 2026-11-30: restatement counts (Section V), the evidence pack (Section VII), the synthetic-data limitation
(Section VIII). 4 pages in the preview rendering. Not yet compiled with LaTeX; the venue is not yet chosen.

## Before a venue submission

1. Confirm the author order and add ORCID iDs if the venue wants them; add any funding statement.
2. Check the venue's template, page limit and reference style.
3. Mint the registry's DOI after CEA replies, and cite it in place of the repository address.
4. Check the AI-use wording against the venue's rule (see `docs/AI_USE.md`).
5. Do the independent hand check of the registry (`docs/paper/HAND_CHECK.csv`).
