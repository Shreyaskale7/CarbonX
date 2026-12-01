"""Certain verdicts: which compliance outcomes hold under every admissible reading of the grid-factor rule.

Each reading of the rule is a possible world; an outcome is *certain* if it is the same in all of them (the
database notion of a certain answer). Normalise the baseline intensity to 1. Let s be the Scope 2 share of the
target basis, d a reading's factor change against the baseline factor (f_a/f_b - 1), t the target reduction and
r a physical reduction, applied alike to fuel and electricity per unit of product. Then

    achieved intensity = (1 - r) (1 + s d)        target intensity = 1 - t
    the plant meets the target under that reading  iff  r >= r*(d) = 1 - (1 - t) / (1 + s d)

r* increases with d, so over a set of readings only the smallest and largest d matter:
    r <  r*(min d)                 misses under every reading
    r >= r*(max d)                 meets under every reading
    otherwise                      decided by the reading, not by the plant

Exact fractions, pure, no database. Assumes the physical reduction is uniform across fuel and electricity.
"""

from __future__ import annotations

from collections.abc import Iterable
from fractions import Fraction

MEETS, MISSES, DEPENDS = "meets under every reading", "misses under every reading", "decided by the reading"


def required_reduction(s: Fraction, d: Fraction, target: Fraction) -> Fraction:
    """The smallest physical reduction that meets the target under a reading with factor change d."""
    if not 0 <= s <= 1 or d <= -1 or not 0 <= target < 1:
        raise ValueError("need 0 <= share <= 1, factor change > -100% and 0 <= target < 100%")
    return 1 - (1 - target) / (1 + s * d)


def window(s: Fraction, changes: Iterable[Fraction], target: Fraction) -> tuple[Fraction, Fraction]:
    """The half-open range [lo, hi) of physical reduction in which the readings disagree."""
    ds = list(changes)
    if not ds:
        raise ValueError("at least one reading is needed")
    return required_reduction(s, min(ds), target), required_reduction(s, max(ds), target)


def verdict(s: Fraction, changes: Iterable[Fraction], target: Fraction, reduction: Fraction) -> str:
    lo, hi = window(s, changes, target)
    if reduction >= hi:
        return MEETS
    return MISSES if reduction < lo else DEPENDS
