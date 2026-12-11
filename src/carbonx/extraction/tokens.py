"""Clean a bill's text before candidates are formed, and read units beside numbers.

Pure Python, no model: everything here is mechanical and unit-tested.

  undouble()         a broken PDF text layer that prints every character twice
                     ('kkWWhh  44,,882222') is collapsed back ('kWh  4,822').
  text_from_boxes()  OCR word boxes become lines of text whose cells are
                     separated by two spaces and aligned to the table's
                     columns, with '-' for an empty cell, so a number can be
                     paired with the header cell above it.
  unit_of()          the unit a token names (kWh, kVAh, kVA, currency, ...).
"""

from __future__ import annotations

import re
import statistics

# ---- doubled characters -------------------------------------------------------


def _is_doubled(tok: str) -> bool:
    """Every character printed twice: 'kkWWhh', '4488,,222266', '::'."""
    return len(tok) >= 2 and len(tok) % 2 == 0 and all(
        tok[i] == tok[i + 1] for i in range(0, len(tok), 2))


def _verdict(line: str) -> bool | None:
    """Was this line printed twice? Decided from its words, not its numbers: '1100' is a plain number, but
    a line whose words read 'CCoonnssuummppttiioonn' was doubled. None when the line has no words to go on."""
    words = [t for t in line.split() if len(t) >= 4 and any(c.isalpha() for c in t)]
    if not words:
        return None
    return sum(_is_doubled(t) for t in words) >= max(1, 2 * len(words) / 3)


def _collapse(line: str) -> str:
    return re.sub(r"\S+", lambda m: m[0][::2] if _is_doubled(m[0]) else m[0], line)


def undouble(text: str) -> str:
    """Collapse the lines of a text layer that prints every character twice.

    Decided line by line from the words on the line, so an ordinary line holding '1100' or 'Mill' is left
    alone. A line with no words (a row of numbers) follows the document: if most lines with words were
    doubled (half or more), it is collapsed, but only when every token on it is doubled."""
    lines = text.splitlines()
    verdicts = [_verdict(ln) for ln in lines]
    decided = [v for v in verdicts if v is not None]
    doc_doubled = bool(decided) and sum(decided) >= len(decided) / 2
    out = []
    for ln, v in zip(lines, verdicts, strict=True):
        if v or (v is None and doc_doubled and ln.split() and all(_is_doubled(t) for t in ln.split())):
            ln = _collapse(ln)
        out.append(ln)
    return "\n".join(out)


# ---- OCR boxes to aligned rows ----------------------------------------------------


def _rows(boxes: list[dict], tol: float) -> list[list[dict]]:
    """Boxes whose vertical centres lie within `tol` box heights form one row."""
    rows: list[list[dict]] = []
    for b in sorted(boxes, key=lambda b: (b["y0"] + b["y1"]) / 2):
        yc, h = (b["y0"] + b["y1"]) / 2, max(b["y1"] - b["y0"], 1)
        if rows:
            last = rows[-1]
            ly = sum((x["y0"] + x["y1"]) / 2 for x in last) / len(last)
            if abs(yc - ly) <= tol * h:
                last.append(b)
                continue
        rows.append([b])
    return [sorted(r, key=lambda b: b["x0"]) for r in rows]


def _cells(row: list[dict], gap: float) -> list[tuple[float, float, str]]:
    """Words closer than `gap` (in units of the row's box height) join one cell."""
    h = statistics.median(max(b["y1"] - b["y0"], 1) for b in row)
    cells: list[list[dict]] = [[row[0]]]
    for b in row[1:]:
        if b["x0"] - cells[-1][-1]["x1"] > gap * h:
            cells.append([b])
        else:
            cells[-1].append(b)
    return [(c[0]["x0"], c[-1]["x1"], " ".join(b["text"] for b in c)) for c in cells]


def _column(cell: tuple[float, float, str], anchors: list[tuple[float, float]]) -> int:
    """The anchor column this cell overlaps most, or else the nearest by centre."""
    x0, x1, _ = cell
    overlap = [min(x1, a1) - max(x0, a0) for a0, a1 in anchors]
    if max(overlap) > 0:
        return overlap.index(max(overlap))
    c = (x0 + x1) / 2
    return min(range(len(anchors)), key=lambda k: abs((anchors[k][0] + anchors[k][1]) / 2 - c))


def text_from_boxes(boxes: list[dict], row_tol: float = 0.55, gap: float = 1.2) -> str:
    """Rebuild lines from OCR word boxes ({'text', 'x0', 'x1', 'y0', 'y1'}).

    Splitting OCR output on whitespace loses which number sits under which
    column header. Here consecutive rows with two or more cells form a table;
    its columns are the cells of its widest row, every row is laid out on
    those columns (an empty cell becomes '-'), and cells are separated by two
    spaces. A header row and a value row then have the same number of cells,
    which is what candidates() needs to pair them."""
    rows = [_cells(r, gap) for r in _rows(boxes, row_tol)]
    out: list[str] = []
    i = 0
    while i < len(rows):
        if len(rows[i]) < 2:
            out.append(rows[i][0][2])
            i += 1
            continue
        j = i
        while j < len(rows) and len(rows[j]) >= 2:
            j += 1
        block = rows[i:j]
        widest = max(block, key=len)
        anchors = [(c[0], c[1]) for c in widest]
        for row in block:
            slots: list[list[str]] = [[] for _ in anchors]
            for cell in row:
                slots[_column(cell, anchors)].append(cell[2])
            out.append("  ".join(" ".join(s) if s else "-" for s in slots))
        i = j
    return "\n".join(out)


# ---- units ---------------------------------------------------------------------

ENERGY = "kwh"
RIVALS = frozenset({"kvah", "rkvah", "kva", "kw", "kvar", "md", "pf", "pct"})
CURRENCY = "currency"
_UNIT_WORDS = {
    "kwh": "kwh", "kwhr": "kwh",
    "kvah": "kvah", "kvarh": "rkvah", "rkvah": "rkvah", "rkvarh": "rkvah",
    "kva": "kva", "kw": "kw", "kvar": "kvar", "md": "md",
    "pf": "pf", "%": "pct",
    "units": "units", "unit": "units",
    "rs": CURRENCY, "inr": CURRENCY, "₹": CURRENCY, "$": CURRENCY, "usd": CURRENCY,
    "cad": CURRENCY, "rupees": CURRENCY,
}


def unit_of(token: str) -> str | None:
    """The unit a token names, ignoring case and brackets: '(kWh)' -> 'kwh',
    'KVAH' -> 'kvah', 'Rs.' -> 'currency'. A token naming two units at once
    ('kWh/kVAh') names none."""
    t = token.lower().strip("()[]{}:;,.")
    if t in ("₹", "$", "%"):
        return _UNIT_WORDS[t]
    t = t.strip("₹$")
    return _UNIT_WORDS.get(t)
