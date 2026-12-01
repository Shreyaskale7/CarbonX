# Who decides pass or fail: the plant or the reading?

**One line:** BEE's grid-factor rule can be read in more than one way, so there is a range of real performance where
a plant passes under one reading and fails under another. We compute that range exactly.

## The idea in plain words
Treat each reading of the rule as one possible world. If a plant passes in every world, the pass is **certain**. If it
fails in every world, the fail is certain. Otherwise the reading decides. Databases with incomplete information call
the first kind a *certain answer* (Imielinski and Lipski, 1984).

## The formula
`s` = share of the plant's emissions that is bought electricity, `d` = a reading's factor change, `t` = target
reduction. Under that reading the plant passes if its real reduction is at least

    r(d) = 1 - (1 - t) / (1 + s*d)

`r(d)` rises with `d`, so only the smallest and largest `d` matter: two calculations, however many readings.

## Example (30% electricity share, 1% reference target)
A plant anywhere from **1.19% worse** to **1.00% better** than its baseline passes or fails depending only on which
reading is used. That window is 2.19 points wide, more than twice the target.

**How big is it really?** 30% is an illustration. The few company disclosures collected in `COMPANY_SHARES.md`
show Scope 2 shares of about 1% to 19%, where the window is correspondingly narrower. Say this if asked.

## Where it is
- Rule: `src/carbonx/compliance/certain.py` (exact fractions)
- Test: `tests/test_certain.py` checks it against trying every reading one by one, on generated plants
- Try it: console, "How much it matters"
- Paper: Section IV

## What to say if asked
- **Is it new?** The certain-answer idea is old. We apply it to emission-factor ambiguity; we have **not** searched
  the literature systematically, so do not claim a first.
- **Assumptions?** Fuel and electricity fall by the same fraction; the baseline year is FY2023-24 (not confirmed);
  1% is a reference figure, not any plant's notified target.
- **Does it judge a real company?** No. It is arithmetic on published factors.
