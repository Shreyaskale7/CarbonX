"""Extract consumption_kwh from a bill's text, with calibrated confidence.

Two extractors, so the learned one has a floor to beat:

  baseline()          hand-written rules (written from the training layouts only)
  ConsumptionModel    every number in the document is a candidate; a logistic
                      regression scores each from the words around it, its
                      table header and simple numeric cues; the top candidate
                      wins. Its confidence is temperature-scaled on a held-out
                      validation split, because raw scores are over-confident.

The model covers consumption_kwh, the value that feeds emissions. The billing
period and meter id are read by rules only (period, meter_id); the issuer is
not extracted.

Invariant 6: the confidence stored for an extraction must be the CALIBRATED
one. ece() measures how far confidence is from accuracy.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date
from itertools import pairwise
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

from carbonx.extraction.tokens import CURRENCY, ENERGY, RIVALS, undouble, unit_of

NUMBER = re.compile(r"^([(₹$]*)(\d[\d,]*(?:\.\d+)?)[).,;:]*$")
WORD = re.compile(r"[a-z]+")
RULE = re.compile(r"units?\s+(?:consumed|billed)|billed\s+units|consumption\s*\(kwh\)"
                  r"|energy\s+consumed", re.IGNORECASE)


@dataclass(frozen=True)
class Candidate:
    value: float
    raw: str
    features: dict[str, float]
    unit: str | None = None    # tokens.unit_of(): 'kwh', 'kvah', 'currency', 'units', ...
    context: str = ""          # the line it was read from, for a reviewer
    unit_shared: bool = False  # the unit came from a row label shared by several numbers


@dataclass(frozen=True)
class Extraction:
    value: float | None
    raw: str | None
    confidence: float | None   # calibrated for the model; None for the baseline
    method: str
    needs_review: bool = False       # a person must confirm it before it is used
    reasons: tuple[str, ...] = ()    # why it was sent to review


# A candidate whose own unit says it is not kWh (kVAh, RKVAH, kVA, kW, MD, a
# power factor) or that is an amount of money loses this many logits. It is a
# strong penalty, not a rule: a bill that prints its consumption only in a
# kVAh cell still returns that cell, sent to review. Fixed before any
# evaluation was run, not tuned on it.
RIVAL_PENALTY = 3.0
# Confidence is capped here, and the extraction sent to review, when the top
# two values are within CLOSE_MARGIN of each other or the winner's unit is not
# exactly kWh. A confidence the model has not earned is not reported.
CONFIDENCE_CAP = 0.5
CLOSE_MARGIN = 0.25
# Also sent to review: a winner the model itself gives under CONFIDENCE_CAP, and a winner whose runner-up is
# another value in kWh/units still holding RUNNER_UP_MASS (two plausible consumption figures that disagree).
RUNNER_UP_MASS = 0.15
# A figure of this many digits or more is an account, bill or meter number, not a consumption.
MAX_DIGITS = 11


def text_from_pdf(path: Path) -> str:
    """The text of a digital PDF bill, as the extractors expect it."""
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _value(token: str) -> float | None:
    m = NUMBER.match(token)
    return float(m[2].replace(",", "")) if m else None


def _words(text: str) -> list[str]:
    return WORD.findall(text.lower())


def _is_product(v: float, window: list[float]) -> bool:
    """Is `v` the product of two other numbers close by? Consumption is a meter's reading difference times
    its multiplication factor, so on a meter table the true figure usually is. (A bill amount is units times
    a rate, so this cue alone does not settle it; the model combines it with the words around.) Factors of 1
    and numbers equal to `v` itself are ignored, and the match allows for OCR dropping decimal places."""
    if v < 100:
        return False
    tol = max(0.5, 2e-3 * v)
    nums = sorted({x for x in window if x != v and x != 1})
    return any(abs(a * b - v) <= tol for i, a in enumerate(nums) for b in nums[i + 1:] if a * b >= v / 2)


def _header_above(lines: list[str], values: list[list[float | None]], i: int,
                  cells: list[str]) -> list[str] | None:
    """The header cells of the table this line belongs to: the nearest line above, within a few lines,
    with no numbers and the same number of two-space cells. Lines in between must have that many cells
    too (the rows of the same table)."""
    for k in range(i - 1, max(-1, i - 7), -1):
        above = re.split(r"\s{2,}", lines[k].strip())
        if len(above) != len(cells):
            return None
        if not any(x is not None for x in values[k]):
            return above
    return None


def _paired_header_word(lines: list[str], tokens: list[list[str]], values: list[list[float | None]],
                        i: int, j: int) -> str | None:
    """For a line that is all numbers below a line of words, the header word over number j, when the
    header has exactly one word per number (single-space text, as pdfplumber gives it)."""
    if i == 0 or any(v is None for v in values[i]) or any(v is not None for v in values[i - 1]):
        return None
    head = tokens[i - 1]
    return head[j] if len(head) == len(tokens[i]) else None


def _unit(row: list[str], j: int, header_cell: str | None) -> tuple[str | None, str | None]:
    """The unit this number is stated in, and where it was read: (unit, source). Nearest wins: the token
    after it ('1,234 kWh'), then a unit or currency just before it ('Consumption (kVAh) 39,023.8',
    'Rs. 9,500'), then the label at the start of its row ('KVAH 100 200 ...' in a meter table), then its
    column header. 'Units' is weaker than a named unit and is used only when nothing more specific is
    found."""
    found: list[tuple[str | None, str]] = []
    if j + 1 < len(row):
        found.append((unit_of(row[j + 1]), "beside"))
    label = j > 0 and _value(row[0]) is None      # the row starts with a word: its label
    found += [(unit_of(t), "beside") for t in reversed(row[max(int(label), j - 2):j])]
    if label:
        found.append((unit_of(row[0]), "row"))
    if header_cell:
        found += [(unit_of(t), "header") for t in header_cell.split()]
    specific = next(((u, src) for u, src in found if u and u != "units"), None)
    if specific:
        return specific
    generic = next(((u, src) for u, src in found if u == "units"), None)
    return generic or (None, None)


def candidates(text: str) -> list[Candidate]:
    text = undouble(text)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    tokens = [ln.split() for ln in lines]
    values = [[_value(t) for t in row] for row in tokens]
    flat = {v for row in values for v in row if v is not None}
    diffs = {a - b for a in flat for b in flat if a > b}
    counts: dict[float, int] = {}
    for row in values:
        for v in row:
            if v is not None:
                counts[v] = counts.get(v, 0) + 1
    out = []
    for i, row in enumerate(tokens):
        window = [v for r in values[max(0, i - 2):i + 3] for v in r if v is not None and v > 0]
        cells = re.split(r"\s{2,}", lines[i].strip())
        numbers_here = sum(v is not None for v in values[i])
        header = _header_above(lines, values, i, cells) if len(cells) > 1 else None
        for j, tok in enumerate(row):
            v = values[i][j]
            if v is None:
                continue
            f: dict[str, float] = {
                "log10": math.log10(v + 1), "decimal": float("." in tok),
                "line_pos": i / len(lines), "numbers_in_line": float(numbers_here),
                "last_in_line": float(j == len(row) - 1),
                "is_difference": float(v in diffs),
                "is_product": float(_is_product(v, window)),
                "repeats": math.log(counts[v]),
            }
            for w in _words(" ".join(row[max(0, j - 4):j])):
                f[f"L={w}"] = 1.0
            for w in _words(" ".join(row[j + 1:j + 3])):
                f[f"R={w}"] = 1.0
            # Table: the header cell above this number's cell.
            header_cell = None
            if header is not None:
                cell = next((k for k, c in enumerate(cells) if tok in c.split()), None)
                if cell is not None:
                    header_cell = header[cell]
                    for w in _words(header_cell):
                        f[f"H={w}"] = 1.0
            elif numbers_here == len(row) and i:   # a line of numbers only: label above
                header_cell = _paired_header_word(lines, tokens, values, i, j)
                for w in _words(lines[i - 1]):
                    # A unit word over a row of numbers belongs to one column, not
                    # to every number: 'KWH KVAH RKVAH' over three numbers used to
                    # give all three the 'kwh' cue.
                    # A paired column's own unit arrives as HP= below.
                    if unit_of(w) is not None:
                        if header_cell is None:
                            f["H_unit_unpaired"] = 1.0
                        continue
                    f[f"H={w}"] = 1.0
                if header_cell is not None:
                    for w in _words(header_cell):
                        f[f"HP={w}"] = 1.0
                if i + 1 < len(lines):
                    for w in _words(lines[i + 1]):
                        f[f"N={w}"] = 1.0
            # The same words, position-free: 'kwh' beside a number and 'kwh' in
            # a column header are the same cue. Without this the vocabulary is
            # split by position and nothing transfers to a new layout.
            for key in [k for k in f if "=" in k]:
                f["A=" + key.split("=", 1)[1]] = 1.0
            # The number's own unit, whatever the layout calls it.
            unit, source = _unit(row, j, header_cell)
            if NUMBER.match(tok)[1].strip("("):    # '₹1,200', '$84.10'
                unit, source = CURRENCY, "beside"
            f[f"U={unit or 'none'}"] = 1.0
            f["unit_kwh"] = float(unit == ENERGY)
            f["unit_rival"] = float(unit in RIVALS)
            f["unit_currency"] = float(unit == CURRENCY)
            # A unit read from a row label ('KWH 100 200 100 1 100') says which
            # row, not which column: every number on the row gets it.
            shared = source == "row" and numbers_here > 2
            out.append(Candidate(v, tok, f, unit, lines[i].strip(), shared))
    return out


def baseline(text: str) -> Extraction:
    """Rules written from the training layouts. No confidence: rules have none."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    for i, line in enumerate(lines):
        m = RULE.search(line)
        if not m:
            continue
        after = [(_value(t), t) for t in line[m.end():].split()]
        hit = next(((v, t) for v, t in after if v is not None), None)
        if hit is None and i + 1 < len(lines):      # table header: last number below
            below = [(_value(t), t) for t in lines[i + 1].split()]
            hit = next(((v, t) for v, t in reversed(below) if v is not None), None)
        if hit:
            return Extraction(hit[0], hit[1], None, "baseline")
    return Extraction(None, None, None, "baseline")


def _softmax(z: np.ndarray) -> np.ndarray:
    e = np.exp(z - z.max())
    return e / e.sum()


class ConsumptionModel:
    def __init__(self) -> None:
        self.vec = DictVectorizer()
        self.clf = LogisticRegression(max_iter=5000, class_weight="balanced")
        self.temperature = 1.0

    def fit(self, texts: list[str], truths: list[float]) -> ConsumptionModel:
        feats, labels = [], []
        for text, truth in zip(texts, truths, strict=True):
            for c in candidates(text):
                feats.append(c.features)
                labels.append(int(c.value == truth))
        self.clf.fit(self.vec.fit_transform(feats), labels)
        return self

    def _scores(self, text: str) -> tuple[list[Candidate], np.ndarray]:
        cands = candidates(text)
        if not cands:
            return cands, np.array([])
        z = self.clf.decision_function(self.vec.transform([c.features for c in cands]))
        penalty = np.array([RIVAL_PENALTY * (c.unit in RIVALS or c.unit == CURRENCY) + 3 * RIVAL_PENALTY * (c.value >= 10 ** MAX_DIGITS)
                            for c in cands])
        return cands, z - penalty

    def _by_value(self, text: str, calibrated: bool) -> list[tuple[float, float, list[Candidate]]]:
        """(value, probability, its candidates), most probable first. A value printed in several places
        (a summary and a detail table) is one answer: its candidates' probabilities are added, as the
        temperature fit already does."""
        cands, z = self._scores(text)
        if not cands:
            return []
        p = _softmax(z / (self.temperature if calibrated else 1.0))
        groups: dict[float, tuple[float, list[Candidate]]] = {}
        for c, pc in sorted(zip(cands, p, strict=True), key=lambda x: -x[1]):
            mass, members = groups.get(c.value, (0.0, []))
            groups[c.value] = (mass + float(pc), [*members, c])
        return sorted(((v, m, cs) for v, (m, cs) in groups.items()), key=lambda x: -x[1])

    def fit_leave_one_layout_out(self, texts: list[str], truths: list[float],
                                 layouts: list[int]) -> float:
        """Fit on everything, but calibrate for LAYOUT SHIFT.

        A temperature fitted on documents from layouts the model trained on is
        fitted where the model is nearly always right, so it learns to be more
        confident, and is then confidently wrong on a new layout. Instead:
        hold each training layout out in turn, train on the rest, and score
        the held-out one. The temperature is fitted on those out-of-layout
        scores. Returns the leave-one-layout-out accuracy, an estimate of
        accuracy on unseen layouts that uses training data only.
        """
        docs, right = [], 0
        for held in sorted(set(layouts)):
            fold = ConsumptionModel().fit(
                [t for t, g in zip(texts, layouts, strict=True) if g != held],
                [y for y, g in zip(truths, layouts, strict=True) if g != held])
            for text, truth, g in zip(texts, truths, layouts, strict=True):
                if g != held:
                    continue
                cands, z = fold._scores(text)
                hit = np.array([c.value == truth for c in cands])
                right += bool(len(z)) and bool(hit[int(z.argmax())])
                if hit.any():
                    docs.append((z, hit))
        self.fit(texts, truths)
        self._fit_temperature(docs)
        return right / len(texts)

    def calibrate(self, texts: list[str], truths: list[float]) -> float:
        """Temperature scaling on held-out documents from the SAME layouts.
        Kept for comparison: see fit_leave_one_layout_out for why it is not
        enough."""
        docs = []
        for text, truth in zip(texts, truths, strict=True):
            cands, z = self._scores(text)
            hit = np.array([c.value == truth for c in cands])
            if hit.any():
                docs.append((z, hit))
        return self._fit_temperature(docs)

    def _fit_temperature(self, docs: list[tuple[np.ndarray, np.ndarray]]) -> float:
        """One scalar T minimising the negative log-likelihood of the true
        candidate over the given documents."""

        def nll(log_t: float) -> float:
            t = math.exp(log_t)
            return -sum(math.log(max(_softmax(z / t)[hit].sum(), 1e-12))
                        for z, hit in docs)

        # T >= 1 only: calibration may soften confidence, never sharpen it. If
        # the held-out documents contain no errors, the likelihood is maximised
        # by T -> 0 (certainty), which is "never seen failing", not evidence.
        self.temperature = math.exp(minimize_scalar(nll, bounds=(0, 5),
                                                    method="bounded").x)
        return self.temperature

    def predict(self, text: str, calibrated: bool = True) -> Extraction:
        ranked = self._by_value(text, calibrated)
        if not ranked:
            return Extraction(None, None, None, "model")
        value, conf, members = ranked[0]
        reasons = []
        if len(ranked) > 1 and conf - ranked[1][1] < CLOSE_MARGIN:
            reasons.append("top two candidates are close")
        elif len(ranked) > 1 and ranked[1][1] >= RUNNER_UP_MASS and {c.unit for c in ranked[1][2]} & {ENERGY, "units"}:
            reasons.append("another kWh figure also looks plausible")
        if conf < CONFIDENCE_CAP:
            reasons.append("the model is not confident")
        # 'Units' is how Indian bills say kWh, so it passes; a rival unit, an
        # amount or no unit at all does not.
        units = {c.unit for c in members}
        if not units & {ENERGY, "units"}:
            named = sorted(u for u in units if u)
            reasons.append("unit is " + "/".join(named) if named else "no unit beside the number")
        elif all(c.unit_shared for c in members if c.unit in (ENERGY, "units")):
            reasons.append("kWh is the row's label and several numbers share it")
        if reasons:
            conf = min(conf, CONFIDENCE_CAP)
        return Extraction(value, members[0].raw, conf, "model", bool(reasons), tuple(reasons))

    def top_candidates(self, text: str, k: int = 3) -> list[dict[str, object]]:
        """Review mode: the k most likely values, each with its probability, unit and the line it was
        read from, for a person to pick the right one."""
        return [{"value": v, "probability": round(m, 4), "unit": cs[0].unit, "context": cs[0].context}
                for v, m, cs in self._by_value(text, calibrated=True)[:k]]


def ece(confidences: list[float], correct: list[bool], bins: int = 10) -> float:
    """Expected calibration error: the weighted gap between confidence and
    accuracy over equal-width confidence bins. 0 is perfectly calibrated."""
    conf, ok = np.array(confidences), np.array(correct, dtype=float)
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for lo, hi in pairwise(edges):
        mask = (conf > lo) & (conf <= hi) if lo else (conf >= lo) & (conf <= hi)
        if mask.any():
            total += mask.mean() * abs(ok[mask].mean() - conf[mask].mean())
    return float(total)


# ---- other fields: rules only ------------------------------------------------
# Written from the training layouts (1-5) and never adjusted after seeing the
# others. There is no model and no confidence for these fields.

_DATE = re.compile(r"\b(\d{2})[-/](\d{2})[-/](\d{4})\b|\b(\d{2}) ([A-Z][a-z]{2}) (\d{4})\b"
                   r"|\b(\d{4})-(\d{2})-(\d{2})\b")
_MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], start=1)}
_METER = re.compile(r"\bmeter(?:\s+(?:no|serial|id))?\s*:?\s+([A-Z]{2,4}\d{4,})",
                    re.IGNORECASE)


def _dates(line: str) -> list[date]:
    out = []
    for m in _DATE.finditer(line):
        try:
            if m[1]:
                out.append(date(int(m[3]), int(m[2]), int(m[1])))
            elif m[4]:
                out.append(date(int(m[6]), _MONTHS[m[5]], int(m[4])))
            else:
                out.append(date(int(m[7]), int(m[8]), int(m[9])))
        except (ValueError, KeyError):
            pass
    return out


def period(text: str) -> tuple[date, date] | None:
    """The billing period: the first line that carries two dates."""
    for line in text.splitlines():
        found = _dates(line)
        if len(found) >= 2 and found[0] < found[1]:
            return found[0], found[1]
    return None


def meter_id(text: str) -> str | None:
    m = _METER.search(text)
    return m[1] if m else None
