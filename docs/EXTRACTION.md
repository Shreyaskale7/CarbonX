# Document extraction: method, what development found, and limits

Code: `src/carbonx/extraction/` (`synthetic.py`, `extract.py`). Results,
generated: `docs/EXTRACTION_RESULTS.md`. Tests: `tests/test_extraction.py`.
This is component 7 of CLAUDE.md (AI/ML), in the reduced form the council
proposed on 26 Sep 2026: *a rule baseline plus a small model with calibrated
confidence and an honest held-out split.*

> **Everything here runs on synthetic bills.** No real bill has been collected.
> The numbers describe the pipeline, not real-world accuracy. Do not quote
> them as accuracy on Indian electricity bills.

## 1. What is built

- **Task.** Find `consumption_kwh` in a bill's text. This is the one value that
  feeds emissions, and the only field with a model. The billing period and
  meter id are read by rules only (below). The issuer is not extracted.
- **Input.** The text pdfplumber extracts from a digital PDF
  (`text_from_pdf`). Scanned bills (OCR) are not handled.
- **Rule baseline** (`baseline`). Regular expressions written from the
  training layouts only. It is the floor the model has to beat. It returns no
  confidence, because rules have none.
- **Model** (`ConsumptionModel`). Every number in the document is a candidate.
  A logistic regression scores each candidate from:
  - the words near it (left, right, table header above, lines around a lone
    number), both with their position and position-free;
  - simple numeric cues: magnitude, decimals, position in the line and page;
  - whether the number equals the difference of two others (present reading
    minus previous reading).

  The highest-scoring candidate is the answer. Its confidence is the softmax
  over that document's candidates.
- **Calibration.** Temperature scaling, fitted by leave-one-layout-out (§3).

## 2. Data and splits

Synthetic bills from 11 fictional issuers (`SYNTH-DISCOM-1` … `11`), 300 each.
Layouts differ in label wording, inline versus table structure, number and date
formats, distractors (readings, kVAh, demand, amounts) and multiplying
factors.

| Split | Layouts | Role |
|---|---|---|
| Train | 1–5 (80% of each) | fit the model; leave-one-layout-out calibration |
| Seen test | 1–5 (20% of each) | in-distribution check |
| Development | 6–8 | unseen in training, **but used for error analysis** |
| **Test** | **9–11** | **written after the model was frozen; evaluated once** |

Splitting by layout, not by document, is the point. A document-level split of
the same layouts measures memorisation of a template. The plan's "held-out by
DISCOM" is this, with synthetic layouts standing in for DISCOMs.

## 3. What development found (kept, because it is the lesson)

**First version** (position-specific features; temperature fitted on a
validation split of the *training* layouts):

- seen layouts 100%, unseen layouts 66.7%;
- layout 6 was **0% correct at 99.6% mean confidence**;
- calibration made unseen-layout ECE *worse*, 0.265 → 0.332.

Two causes, both instructive:

1. **Features did not transfer.** "kWh" beside a number and "kWh" in a column
   header were different features, so a new table layout looked unfamiliar.
   Fix: every context word is also added position-free.
2. **In-distribution calibration teaches over-confidence.** On validation
   documents from layouts it trained on, the model is nearly always right, so
   the fitted temperature *sharpened* it (T = 0.16). It was then confidently
   wrong on a new layout. Fix: fit the temperature on **leave-one-layout-out**
   predictions (train on four layouts, score the fifth), which are
   out-of-layout by construction.

A third problem appeared with that fix. Leave-one-layout-out accuracy on the
five training layouts was 100%, so there were no errors to learn from, and the
likelihood was maximised by T → 0 (certainty). "Never observed failing" is not
evidence of certainty. **Rule adopted before the test was run: calibration may
soften confidence, never sharpen it (T ≥ 1).**

Because layouts 6–8 drove these changes, they are no longer a fair test. Three
new layouts (9–11) were then written with the model frozen, chosen as hard,
realistic cases: a tariff table where consumption is just "Qty"; time-of-day
slabs where several numbers are kWh; and consumption history printed beside
the current figure.

## 4. Result (see `EXTRACTION_RESULTS.md` for the generated tables)

| Evaluated on | Rule baseline | Model | ECE (calibrated) | Mean confidence |
|---|---|---|---|---|
| Seen layouts | 100% | 100% | 0.000 | 100% |
| Development layouts (6–8) | 0% | 100% | 0.255 | 74.5% |
| **Test layouts (9–11)** | **0%** | **33.3%** | **0.347** | 42.0% |

Reading it honestly:

- **The model beats the rule baseline on unseen layouts**, which is the bar
  the plan set. The rules get 0% on every layout they were not written for.
- **It does not generalise reliably.** On the test it gets the
  consumption-history layout right (100%) and fails the tariff table and the
  time-of-day slabs completely (0%).
- **Development accuracy overstated test accuracy** (100% versus 33.3%). So
  did leave-one-layout-out accuracy on five similar training layouts (100%).
  Neither is a trustworthy estimate of performance on a new layout.
- **The confidence ranks well but is not calibrated.** On the test layouts
  every wrong answer has confidence below 0.4 and every right answer above
  it, so low confidence does flag the failures. But ECE is 0.347: the model
  is under-confident when right, and still gives about 30% to answers that
  are always wrong.
- **As a review queue.** Across all 1,800 unseen-layout bills (development and
  test), accepting only extractions with confidence ≥ 0.5 would auto-accept
  47.9% of them with no errors among them. That threshold was read off this
  data after the fact, so it is an observation, not a validated rule.

## 5. Consequences for the rest of CarbonX

- **Invariant 6 is not yet met for extraction.** It requires extraction
  uncertainty to come from *calibrated* confidence. On unseen layouts this
  confidence is not calibrated. So Phase 7 (uncertainty propagation) must not
  consume it as a probability until calibration is shown on real bills. Until
  then an extracted value is a point estimate that a human confirms
  (`extraction_result.human_verified`).
- **The intended use is triage**, which is what a verifier's sampling queue
  needs: send low-confidence extractions to a person.
- **Storing results.** `extraction/review.py` records each extraction in
  `extraction_result` with the model version, and queues it for a person to
  confirm, least confident first. Only the confirmation can change afterwards
  (migration 0010). Its tests pass on the local development Postgres (`scripts/dev_pg.py`, 2026-10-05). That is Postgres 18 in compatibility mode, not the target Postgres 16; CI (Postgres 16) ran green on 2026-10-22 and is the authority.

## 6. Limits

- **Synthetic data, designed by the same people who built the model.** Real
  bills will differ in ways these layouts do not anticipate. Layouts 9–11 are
  an honest hard test, but they are still our guess at what is hard.
- **Eleven layouts, five for training.** That is too few to estimate
  generalisation, as §4 shows.
- **Digital text only.** No OCR, so no scanned or photographed bills.
- **One modelled field.** Only `consumption_kwh` has a model and a confidence.
  The billing period and meter id are read by rules written from the training
  layouts, with no confidence:
  - *Billing period:* 100% on every split. This says little: every synthetic
    layout prints both dates on one line, so the rule ("the first line with
    two dates") cannot fail on this corpus. Real bills will not be so tidy.
  - *Meter id:* 100% on the training layouts, 33.3% on development and test
    layouts. The rule looks for the word "meter"; unseen layouts call it
    "Device", "Instrument" or "Mtr". This is the rule baseline failing in the
    expected way, and it is why a learned model is needed for more than one
    field.
- **Which bills matter.** The council's First Principles advisor argued that
  CCTS plants take their electricity data from HT meters and SCADA, not
  scanned DISCOM bills. That question is still open. This pipeline does not
  answer it.

## 7. When real bills arrive

1. Redact them (names, addresses, account numbers) before they are stored;
   never commit a raw bill.
2. Annotate `consumption_kwh` (and the DISCOM).
3. Replace `synthetic.corpus` in `scripts/eval_extraction.py` with the real
   corpus, split **by DISCOM**, and run it unchanged.
4. Decision point from the scope proposal: fewer than about 30 real bills by
   week 4 means staying on synthetic data and saying so.

## 8. First contact with real bills (2026-10-31)

Real bills arrived: 41 monthly bills of **one utility** (JdVVNL, HT-5 industrial
form) for **three consumers**, one file of digital PDF pages and two of scans. The
team states that the bills' owners have consented to their use in this research
(recorded 2026-11-05 on the team member's word; not independently verified). The raw
bills and their redacted text stay out of the repository for now (`data/bills/` is
git-ignored) until a person has read every redacted file. What was measured, holding
one consumer out at a time on the 40 bills with a label (the 41st, a two-meter bill,
needs a human label): the rule baseline and the model trained on invented bills
found the right kWh on **0 of 40**; with the first real-bill training, **1 of 40**; with
the difference-times-factor cue, **19 of 40** (digital text 11 of 11, the two sets of
scans 5 of 12 and 3 of 17), and still **0 of 40** when trained on invented bills
alone. What can be said:

- **The pipeline failed on the first real form.** The rule baseline and the model
  trained on invented bills both found the right kWh on essentially none of them.
  This is the result that matters most: the synthetic results above did not carry
  over.
- **Why:** in a meter table the consumption has only numbers around it, so the
  model had no cue.
- **Change made:** one layout-independent feature, `is_product` (the number equals
  the product of two others close by: consumption is a reading difference times a
  multiplication factor). It fires on bill amounts too (units times a rate), so it
  is a cue, not a rule. Synthetic results are unchanged to within 0.1 point.
- **Effect, measured locally holding one consumer out at a time:** a large
  improvement, but only once the model also trained on **other consumers' real bills**
  of the same form. Trained on invented bills alone it stayed at essentially zero.
  Digital text did far better than OCR'd scans.
- **Read it as optimistic.** The feature was chosen after seeing that form fail;
  only one utility and three consumers were tested, so it says nothing about
  another utility's layout; and the labels were derived by a parser from the
  printed meter table (cross-checked, not read by a person).
- **Calibration is still not met** (invariant 6): the model's confidence tracked
  accuracy poorly, under-confident where it was right and over-confident where
  it was not.
- **Scans:** read with a local OCR engine. OCR runs words together, which broke
  the redaction until `redact(..., loose=True)` was added; a person must still read
  every redacted bill before it is stored.

Tools: `scripts/ingest_jdvvnl.py` and `scripts/jdvvnl_label.py` (labelling aid for
that one form, with three cross-checks), `scripts/eval_real_bills.py --by consumer
--local-analysis` (stamps its report "not for publication"). The test that
decides the project's claim, held out by **utility**, still needs 3 utilities.

## 9. Version 2 (11 Dec 2026): units, noisy text, honest confidence

Why: tried on public utility sample bills, the model picked the wrong number. On
an Indian HT bill charged on kVAh it chose the kVAh total at high confidence;
on a US bill a broken text layer printed every character twice; OCR boxes of
tables lost which number sat under which header. Those bills are not in this
repository and no accuracy on them is claimed (there were six).

What changed (`extract.py`, new `tokens.py`, `synthetic.py`):

- **Each candidate carries its own unit**: the unit token beside it, a unit or
  currency just before it, the label at the start of its row (`KVAH ...` in a
  meter table), or its column header, nearest first. A unit word over a row of
  numbers now goes only to its own column; before, `KWH KVAH RKVAH` gave every
  number the `kwh` cue.
- **kVAh, RKVAH, kVA, kW, MD, power factor and amounts of money lose 3 logits**
  (`RIVAL_PENALTY`, fixed before any evaluation). A strong penalty, not a rule: a
  bill that prints only a kVAh figure still answers, and goes to review.
- **A value printed in several places is one answer**: its candidates'
  probabilities are added (the temperature fit already did this).
- **Doubled text layers are collapsed** line by line (`tokens.undouble`), and
  **OCR boxes can be laid out as aligned table rows** (`tokens.text_from_boxes`)
  so a number pairs with its header. Nothing in the pipeline calls
  `text_from_boxes` yet; scans are still read outside this module.
- **Confidence is capped at 0.5 and the bill sent to review** when the top two
  values are within 0.25, when the winner's unit is not kWh or "Units", or when
  its only kWh cue is a row label shared by several numbers.
- **Review mode**: `ConsumptionModel.top_candidates(text, 3)` gives the three most
  likely values with probability, unit and the line each came from. It is not yet
  stored or shown in the workbench.
- **Layouts 12–14** (synthetic, written from scratch with the structure of three
  public formats; see `synthetic.py`) join the training layouts (`TRAIN`), and
  `MODEL_VERSION` is now `consumption-lr-synthetic-v2`.

Result, leave one layout out over all 14 layouts (`EXTRACTION_LOLO.md`):

- On a broken (doubled) text layer, layouts 1–11 go from 18% to 85% correct.
- Among bills **not** sent to review, wrong answers fall from 304 of 1,400 to 1
  of 901 (clean text). The price: about a third of bills go to review.
- Clean-text accuracy does not improve (78% → 76%). **Layout 11 regresses**,
  97% → 62%: it now splits between "consumption for billing" and "average
  consumption last six months", and every such bill goes to review with the right
  value in the top 3.
- The HT layout (12) is **0% when held out**: no other layout has a row-labelled
  meter table, so the model does not learn which column is consumption. With
  layout 12 in training, the HT test fixture is read correctly, but so it is by
  the version 1 extractor trained on the same layouts. **On that fixture the new
  layout, not the new features, finds the right number**; the features stop the
  kVAh pick and send the bill to review.

**The once-only test of §3 is spent again.** Re-running `eval_extraction.py`
(training on layouts 1–5 only) gives **0%** on layouts 9–11 with version 2,
against 33.3% for version 1: layout 11 flips to the six-month average. Every
layout-11 bill is sent to review with the right value in its top 3.
`EXTRACTION_RESULTS.md` has not been regenerated and still describes version 1.
