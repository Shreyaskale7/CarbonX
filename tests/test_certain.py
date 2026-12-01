"""The certain-verdict rule against brute force over every reading, computed from tonnes rather than the formula."""
from fractions import Fraction

from hypothesis import given
from hypothesis import strategies as st

from carbonx.compliance import certain


def frac(lo: int, hi: int):
    return st.integers(lo, hi).map(lambda n: Fraction(n, 1000))


@given(s=frac(0, 1000), changes=st.lists(frac(-300, 300), min_size=1, max_size=6), target=frac(0, 200),
       reduction=frac(-200, 300), electricity=st.integers(1, 10**6), factor=frac(100, 1500))
def test_window_rule_equals_checking_every_reading(s, changes, target, reduction, electricity, factor):
    # a plant: s of its baseline emissions are electricity x factor, the rest combustion; one unit of product
    power = electricity * factor
    total = power / s if s else Fraction(electricity)
    combustion = total * (1 - s)
    met = []
    for d in changes:
        achieved = (1 - reduction) * (combustion + (total * s / factor) * factor * (1 + d))
        met.append(achieved <= (1 - target) * total)
    expected = certain.MEETS if all(met) else certain.MISSES if not any(met) else certain.DEPENDS
    assert certain.verdict(s, changes, target, reduction) == expected


def test_no_electricity_or_one_reading_leaves_nothing_to_decide():
    t = Fraction(2, 100)
    assert certain.window(Fraction(0), [Fraction(-7, 100), Fraction(0)], t) == (t, t)
    lo, hi = certain.window(Fraction(1, 2), [Fraction(-7, 100)], t)
    assert lo == hi


def test_more_electricity_widens_the_window():
    ds, t = [Fraction(-72, 1000), Fraction(0)], Fraction(1, 100)
    widths = [hi - lo for lo, hi in (certain.window(Fraction(s, 10), ds, t) for s in range(11))]
    assert widths == sorted(widths) and widths[0] == 0 and widths[-1] > Fraction(7, 100)
