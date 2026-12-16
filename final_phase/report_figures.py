"""Diagrams for the final report (ER, DFD, architecture, normalization, automaton).

    python final_phase/report_figures.py   ->  final_phase/assets/report/*.png
"""
import html
import math
import pathlib

from playwright.sync_api import sync_playwright

OUT = pathlib.Path(__file__).resolve().parent / "assets" / "report"
INK, BLUE, PINK, GREEN, AMBER = "#1f2937", "#8fa8e8", "#f08ad6", "#9fd68a", "#ffd166"


class D:
    """A few SVG shapes. Lines are drawn under boxes, so edges can run centre to centre."""

    def __init__(self, w, h, title=None):
        self.w, self.h, self.lines, self.items = w, h, [], []
        if title:
            self.rect(w / 2, 26, 520, 34, title, GREEN, size=17, stroke=GREEN, color="#fff")

    def text(self, x, y, s, size=14, color=INK, weight=400, anchor="middle", deco=""):
        rows = s.split("\n")
        y0 = y - (len(rows) - 1) * size * 0.6
        for i, r in enumerate(rows):
            self.items.append(f'<text x="{x}" y="{y0 + i * size * 1.2}" font-size="{size}" fill="{color}" font-weight="{weight}" '
                              f'text-anchor="{anchor}" dominant-baseline="middle" text-decoration="{deco}">{html.escape(r)}</text>')

    def rect(self, x, y, w, h, s, fill=BLUE, size=14, stroke=INK, color=INK, rx=3):
        self.items.append(f'<rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>')
        self.text(x, y, s, size, color, 600)

    def oval(self, x, y, s, key=False, w=132):
        self.items.append(f'<ellipse cx="{x}" cy="{y}" rx="{w / 2}" ry="19" fill="{PINK}" stroke="{INK}"/>')
        self.text(x, y, s, 12, deco="underline" if key else "")

    def diamond(self, x, y, s, w=146, h=64):
        p = f"{x - w / 2},{y} {x},{y - h / 2} {x + w / 2},{y} {x},{y + h / 2}"
        self.items.append(f'<polygon points="{p}" fill="{GREEN}" stroke="{INK}"/>')
        self.text(x, y, s, 12)

    def circle(self, x, y, r, s, fill=AMBER, size=13, double=False):
        self.items.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{INK}"/>')
        if double:
            self.items.append(f'<circle cx="{x}" cy="{y}" r="{r - 6}" fill="none" stroke="{INK}"/>')
        self.text(x, y, s, size, weight=600)

    def line(self, a, b):
        self.lines.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#6b7280"/>')

    def arrow(self, a, b, label="", ta=0, tb=0, dy=-10, size=11.5):
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        p = (a[0] + ta * math.cos(ang), a[1] + ta * math.sin(ang))
        q = (b[0] - tb * math.cos(ang), b[1] - tb * math.sin(ang))
        self.items.append(f'<line x1="{p[0]}" y1="{p[1]}" x2="{q[0]}" y2="{q[1]}" stroke="#374151" marker-end="url(#m)"/>')
        if label:
            self.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + dy, label, size, "#374151")

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" font-family="Segoe UI, Arial">'
                '<defs><marker id="m" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0,0 L10,4 L0,8 z" fill="#374151"/></marker></defs>'
                f'<rect width="100%" height="100%" fill="#fff"/>{"".join(self.lines)}{"".join(self.items)}</svg>')


def architecture():
    d = D(1100, 520, "CarbonX system architecture")
    layers = [("Presentation", ["Verifier's console", "Public bills calculator", "Workbench pages"], "#dbeafe"),
              ("Service", ["FastAPI REST API", "Bill extraction", "Compliance worksheets", "Evidence pack"], "#dcfce7"),
              ("Domain", ["Factor resolution", "Typed calculation engine", "Materiality engine", "Uncertainty and sampling"], "#fef3c7"),
              ("Database\nPostgreSQL 16", ["Bitemporal tables", "Exclusion constraints", "Guard triggers", "Hash-chained audit log"], "#fce7f3")]
    for i, (name, boxes, c) in enumerate(layers):
        y = 115 + i * 112
        d.items.append(f'<rect x="20" y="{y - 46}" width="1060" height="92" rx="12" fill="{c}" stroke="#9ca3af"/>')
        d.text(105, y, name, 15, weight=700)
        w = 860 / len(boxes)
        for j, b in enumerate(boxes):
            d.rect(205 + w * (j + 0.5), y, w - 16, 52, b, "#fff", 13)
        if i:
            d.arrow((630, y - 66), (630, y - 46))
    return d


def er_activity():
    d = D(1150, 700, "ER diagram: organisations, facilities, evidence and activity")
    E = {"ORGANISATION": (215, 170), "FACILITY": (575, 170), "PRODUCTION_BASIS": (935, 170),
         "SOURCE_DOCUMENT": (215, 500), "ACTIVITY": (575, 500), "PRODUCTION_RECORD": (935, 500)}
    attrs = {"ORGANISATION": ["org_id*", "name", "ccts_sector"], "FACILITY": ["facility_id*", "state", "grid_region"],
             "PRODUCTION_BASIS": ["basis_id*", "product_code", "valid_time"], "SOURCE_DOCUMENT": ["document_id*", "sha256", "doc_type"],
             "ACTIVITY": ["activity_id*", "quantity", "system_time"], "PRODUCTION_RECORD": ["production_id*", "quantity", "period"]}
    for n, (x, y) in E.items():
        up = -1 if y < 300 else 1
        for k, a in enumerate(attrs[n]):
            p = (x + (k - 1) * 138, y + up * (90 if k == 1 else 68))
            d.line((x, y), p)
            d.oval(*p, a.rstrip("*"), a.endswith("*"))
    for a, b, s, m, n in [("ORGANISATION", "FACILITY", "owns", "1", "N"), ("FACILITY", "PRODUCTION_BASIS", "defines", "1", "N"),
                          ("FACILITY", "ACTIVITY", "records", "1", "N"), ("SOURCE_DOCUMENT", "ACTIVITY", "evidences", "1", "N"),
                          ("PRODUCTION_BASIS", "PRODUCTION_RECORD", "measures", "1", "N")]:
        (x1, y1), (x2, y2) = E[a], E[b]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        d.line((x1, y1), (x2, y2))
        d.diamond(mx, my, s)
        v = x1 == x2
        d.text(*((x1 + 16, y1 + 58) if v else (x1 + 116, y1 - 14)), m, 14, weight=700)
        d.text(*((x2 + 16, y2 - 58) if v else (x2 - 116, y2 - 14)), n, 14, weight=700)
    for n, (x, y) in E.items():
        d.rect(x, y, 195, 48, n, size=13.5)
    return d


def er_calc():
    d = D(1150, 700, "ER diagram: factors, calculations, reports and credits")
    E = {"FACTOR_SOURCE": (215, 170), "EMISSION_FACTOR": (575, 170), "RESOLUTION_POLICY": (935, 170),
         "CREDIT": (215, 500), "REPORT": (575, 500), "CALCULATION": (935, 500)}
    attrs = {"FACTOR_SOURCE": ["source_id*", "version_label", "file_sha256"], "EMISSION_FACTOR": ["factor_id*", "value", "valid_time"],
             "RESOLUTION_POLICY": ["policy_id*", "code", "description"], "CREDIT": ["credit_id*", "state", "vintage_year"],
             "REPORT": ["report_id*", "as_of", "output_sha256"], "CALCULATION": ["calculation_id*", "result_value", "engine_version"]}
    for n, (x, y) in E.items():
        up = -1 if y < 300 else 1
        for k, a in enumerate(attrs[n]):
            p = (x + (k - 1) * 138, y + up * (90 if k == 1 else 68))
            d.line((x, y), p)
            d.oval(*p, a.rstrip("*"), a.endswith("*"))
    rel = [("FACTOR_SOURCE", "EMISSION_FACTOR", "publishes", "1", "N"), ("EMISSION_FACTOR", "CALCULATION", "pinned by", "1", "N"),
           ("RESOLUTION_POLICY", "CALCULATION", "selects for", "1", "N"), ("EMISSION_FACTOR", "REPORT", "read AS OF by", "N", "M"),
           ("REPORT", "CREDIT", "supports", "1", "N")]
    for a, b, s, m, n in rel:
        (x1, y1), (x2, y2) = E[a], E[b]
        d.line((x1, y1), (x2, y2))
        d.diamond((x1 + x2) / 2, (y1 + y2) / 2, s)
        for t, lab in ((0.2, m), (0.8, n)):
            d.text(x1 + (x2 - x1) * t + 18, y1 + (y2 - y1) * t - 14, lab, 14, weight=700)
    for n, (x, y) in E.items():
        d.rect(x, y, 205, 48, n, size=13.5)
    return d


def relational():
    d = D(1150, 610, "ER to relational mapping (core relations)")
    T = {"organisation": (150, 140, ["org_id  PK", "name", "ccts_sector", "is_obligated"]),
         "facility": (450, 140, ["facility_id  PK", "org_id  FK", "name", "grid_region"]),
         "activity": (750, 140, ["activity_id  PK", "facility_id  FK", "document_id  FK", "quantity, unit", "system_time_range"]),
         "source_document": (1010, 140, ["document_id  PK", "facility_id  FK", "sha256  UNIQUE", "doc_type"]),
         "factor_source": (150, 440, ["source_id  PK", "version_label", "file_sha256"]),
         "emission_factor": (450, 440, ["factor_id  PK", "source_id  FK", "value", "valid_time", "system_time_range"]),
         "calculation": (750, 440, ["calculation_id  PK", "activity_id  FK", "factor_id  FK", "policy_id  FK", "result_value"]),
         "report": (1010, 440, ["report_id  PK", "org_id  FK", "policy_id  FK", "as_of", "output_sha256"])}
    for n, (x, y, cols) in T.items():
        h = 34 + 30 * len(cols)
        d.items.append(f'<rect x="{x - 118}" y="{y - 60}" width="236" height="34" fill="{BLUE}" stroke="{INK}"/>')
        d.text(x, y - 43, n.upper(), 14, weight=700)
        for i, c in enumerate(cols):
            d.items.append(f'<rect x="{x - 118}" y="{y - 26 + i * 30}" width="236" height="30" fill="{"#fdf2f8" if "FK" in c else "#fff"}" stroke="{INK}"/>')
            d.text(x, y - 11 + i * 30, c, 12.5)
        del h
    for a, b in [((332, 140), (268, 140)), ((632, 140), (568, 140)), ((868, 170), (892, 140)), ((332, 440), (268, 440)),
                 ((632, 470), (568, 440)), ((750, 380), (750, 264))]:
        d.arrow(a, b)
    return d


def dfd0():
    d = D(1100, 520, "DFD Level 0: context diagram")
    c = (550, 285)
    ext = {"Plant / company": (140, 130), "Accredited verifier": (960, 130), "CEA factor\npublications": (140, 450), "BEE forms and\nevidence pack": (960, 450)}
    flows = {"Plant / company": ("bills, fuel records, production", "emission figures"),
             "Accredited verifier": ("queries, sample results", "evidence, audit trail"),
             "CEA factor\npublications": ("versioned workbooks", "restatement log"),
             "BEE forms and\nevidence pack": ("targets, baselines", "Form I, Form A, pack")}
    for n, p in ext.items():
        i, o = flows[n]
        s = 1 if p[1] < 285 else -1
        d.arrow((p[0], p[1] - 14), (c[0], c[1] - 14), i, 110, 125, dy=-16)
        d.arrow((c[0], c[1] + 14), (p[0], p[1] + 14), o, 125, 110, dy=18 if s else 0)
        d.rect(*p, 210, 62, n)
    d.circle(*c, 112, "0\nCarbonX\ncarbon ledger", size=17)
    return d


def dfd1():
    d = D(1150, 650, "DFD Level 1")
    P = [("1.0\nCapture\nevidence", 190, 180), ("2.0\nResolve\nfactor", 575, 180), ("3.0\nCalculate", 960, 180),
         ("4.0\nGenerate\nreport", 960, 500), ("5.0\nVerify and\nrebuild", 575, 500), ("6.0\nExport\nevidence pack", 190, 500)]
    d.arrow(P[0][1:], P[1][1:], "activity rows", 76, 76)
    d.arrow(P[1][1:], P[2][1:], "pinned factor row", 76, 76)
    d.arrow(P[2][1:], P[3][1:], "", 76, 76)
    d.text(1055, 340, "calculation\nlines", 12)
    d.arrow(P[3][1:], P[4][1:], "report + SHA-256", 76, 76)
    d.arrow(P[4][1:], P[5][1:], "verified report", 76, 76)
    for x, y, s in [(190, 345, "D1  source_document, activity"), (575, 345, "D2  factor_source, emission_factor"), (880, 345, "D3  calculation, report")]:
        d.rect(x, y, 275, 40, s, "#e5e7eb", 12.5)
    d.arrow((190, 256), (190, 325)); d.arrow((575, 325), (575, 256)); d.arrow((925, 250), (900, 325)); d.arrow((790, 365), (625, 440))
    for s, x, y in P:
        d.circle(x, y, 76, s)
    return d


def dfd2_calc():
    d = D(1150, 330, "DFD Level 2: process 3.0 Calculate")
    xs = [120, 347, 575, 803, 1030]
    names = ["3.1\nRead current\nactivity", "3.2\nApply\nresolution\npolicy", "3.3\nType-check\nunits", "3.4\nExact\narithmetic", "3.5\nInsert line,\npin factor_id"]
    labs = ["activity", "factor row", "typed program", "tCO2e"]
    for i in range(4):
        d.arrow((xs[i], 185), (xs[i + 1], 185), "", 88, 88)
        d.text((xs[i] + xs[i + 1]) / 2, 300, labs[i], 12.5, "#374151")
    for x, s in zip(xs, names):
        d.circle(x, 185, 88, s, size=12.5)
    return d


def dfd2_audit():
    d = D(1150, 330, "DFD Level 2: audit trigger on every write")
    xs = [120, 347, 575, 803, 1030]
    names = ["A.1\nTake\nadvisory\nlock", "A.2\nRead last\nevent_hash", "A.3\nSerialise\nold and new\nrow", "A.4\nSHA-256\n(prev + row)", "A.5\nAppend\naudit_event"]
    labs = ["lock held", "prev_hash", "payload", "event_hash"]
    for i in range(4):
        d.arrow((xs[i], 185), (xs[i + 1], 185), "", 88, 88)
        d.text((xs[i] + xs[i + 1]) / 2, 300, labs[i], 12.5, "#374151")
    for x, s in zip(xs, names):
        d.circle(x, 185, 88, s, fill="#fbcfe8", size=12.5)
    return d


def bitemporal():
    d = D(1100, 420, "One factor, two timelines")
    d.arrow((110, 355), (1050, 355)); d.text(580, 390, "transaction time: when the database learned the value", 14)
    d.arrow((110, 355), (110, 70)); d.text(112, 56, "value held for one financial year", 14, anchor="start")
    d.items.append(f'<rect x="190" y="220" width="400" height="90" fill="{BLUE}" stroke="{INK}"/>')
    d.text(390, 265, "row 1: first published value\nsystem_time [t1, t2)", 14, weight=600)
    d.items.append(f'<rect x="590" y="120" width="440" height="90" fill="{GREEN}" stroke="{INK}"/>')
    d.text(810, 165, "row 2: restated value, supersedes row 1\nsystem_time [t2, infinity)", 14, weight=600)
    for x, s in [(190, "t1"), (590, "t2: CEA restates")]:
        d.line((x, 355), (x, 100)); d.text(x + 6, 338, s, 13, anchor="start")
    d.text(390, 130, "report filed here\nstill reads row 1", 13, "#b91c1c", 600)
    d.arrow((390, 155), (390, 220))
    return d


def table_svg(d, x, y, title, cols, rows, cw, fill):
    d.text(x, y - 16, title, 14, weight=700, anchor="start")
    for r, row in enumerate([cols] + rows):
        cx = x
        for c, v in enumerate(row):
            d.items.append(f'<rect x="{cx}" y="{y + r * 32}" width="{cw[c]}" height="32" fill="{fill if r == 0 else "#fff"}" stroke="{INK}"/>')
            d.text(cx + cw[c] / 2, y + r * 32 + 17, v, 12.5, weight=600 if r == 0 else 400)
            cx += cw[c]


def nf1():
    d = D(1100, 400, "1NF: remove the repeating group")
    table_svg(d, 130, 90, "Not in 1NF: one column per month", ["facility", "apr_kwh", "may_kwh", "jun_kwh"], [["Plant A", "1,200", "1,340", "1,280"]], [210] * 4, "#fecaca")
    d.arrow((550, 165), (550, 215))
    table_svg(d, 130, 250, "In 1NF: one row per period (the activity table)", ["facility", "period", "quantity", "unit"], [["Plant A", "April", "1,200", "kWh"], ["Plant A", "May", "1,340", "kWh"], ["Plant A", "June", "1,280", "kWh"]], [210] * 4, "#bbf7d0")
    return d


def nf2():
    d = D(1100, 420, "2NF: remove partial dependencies")
    table_svg(d, 75, 90, "Key (version, factor_key, FY); published_on and file_sha256 depend on version alone", ["version", "factor_key", "FY", "value", "published_on", "file_sha256"], [["v20", "grid.avg", "2023-24", "0.7275", "(of v20)", "(of v20)"]], [140, 160, 140, 140, 185, 185], "#fecaca")
    d.arrow((550, 165), (550, 220))
    table_svg(d, 75, 265, "factor_source", ["source_id", "version", "published_on", "file_sha256"], [["20", "v20", "(date)", "(hash)"]], [100, 85, 145, 135], "#bbf7d0")
    table_svg(d, 575, 265, "emission_factor", ["source_id", "factor_key", "FY", "value"], [["20", "grid.avg", "2023-24", "0.7275"]], [105, 130, 110, 105], "#bbf7d0")
    return d


def nf3():
    d = D(1100, 420, "3NF: remove transitive dependencies")
    table_svg(d, 100, 90, "activity_id -> facility_id -> state, grid_region", ["activity_id", "quantity", "facility_id", "state", "grid_region"], [["101", "1,200", "7", "Karnataka", "Southern"]], [180] * 5, "#fecaca")
    d.arrow((550, 165), (550, 220))
    table_svg(d, 75, 265, "activity", ["activity_id", "quantity", "facility_id"], [["101", "1,200", "7"]], [155] * 3, "#bbf7d0")
    table_svg(d, 580, 265, "facility", ["facility_id", "state", "grid_region"], [["7", "Karnataka", "Southern"]], [150] * 3, "#bbf7d0")
    return d


def automaton():
    d = D(1100, 450, "Credit lifecycle: deterministic finite automaton")
    N, I, H, S, R = (120, 250), (400, 250), (690, 250), (970, 130), (970, 370)
    d.arrow(N, I, "issue", 64, 64)
    d.arrow(I, H, "transfer", 64, 64)
    d.arrow(H, S, "surrender", 64, 64, dy=-18)
    d.arrow(H, R, "retire", 64, 64, dy=20)
    d.items.append('<path d="M 400 190 Q 660 20 908 112" fill="none" stroke="#374151" marker-end="url(#m)"/>')
    d.text(590, 82, "surrender", 11.5)
    d.items.append('<path d="M 400 310 Q 660 470 908 390" fill="none" stroke="#374151" marker-end="url(#m)"/>')
    d.text(560, 418, "retire", 11.5)
    d.items.append('<path d="M 668 190 C 610 100 770 100 712 190" fill="none" stroke="#374151" marker-end="url(#m)"/>')
    d.text(690, 147, "transfer", 11.5)
    for p, s, dbl in [(N, "NONE", False), (I, "ISSUED", False), (H, "HELD", False), (S, "SURRENDERED", True), (R, "RETIRED", True)]:
        d.circle(*p, 64, s, size=12, double=dbl)
    return d


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    figs = [architecture, er_activity, er_calc, relational, dfd0, dfd1, dfd2_calc, dfd2_audit, bitemporal, nf1, nf2, nf3, automaton]
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(device_scale_factor=2)
        for f in figs:
            d = f()
            pg.set_viewport_size({"width": d.w, "height": d.h})
            pg.set_content(f'<!doctype html><style>body{{margin:0}}</style>{d.svg()}')
            pg.screenshot(path=str(OUT / f"{f.__name__}.png"))
        b.close()
    print("wrote", len(figs), "figures to", OUT)
