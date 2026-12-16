"""Flowcharts and diagrams for the final report, light theme.

    python final_phase/report_figures.py   ->  final_phase/assets/report/*.png
"""
import html
import pathlib

from playwright.sync_api import sync_playwright

OUT = pathlib.Path(__file__).resolve().parent / "assets" / "report"
INK = "#1e293b"
BLUE, GREEN, AMBER, RED, VIOLET, GREY = (("#e8f0fe", "#2563eb"), ("#e6f6ec", "#15803d"), ("#fff4d6", "#b7791f"),
                                         ("#fde8e8", "#c0392b"), ("#f0eafc", "#6d28d9"), ("#f1f5f9", "#64748b"))


class D:
    def __init__(self, w, h, title):
        self.w, self.h, self.lines, self.items = w, h, [], []
        self.text(w / 2, 34, title, 24, INK, 700)
        self.items.append(f'<rect x="{w / 2 - 40}" y="56" width="80" height="4" rx="2" fill="{BLUE[1]}"/>')

    def text(self, x, y, s, size=17, color=INK, weight=400):
        rows = s.split("\n")
        y0 = y - (len(rows) - 1) * size * 0.62
        for i, r in enumerate(rows):
            self.items.append(f'<text x="{x}" y="{y0 + i * size * 1.24}" font-size="{size}" fill="{color}" font-weight="{weight}" '
                              f'text-anchor="middle" dominant-baseline="middle">{html.escape(r)}</text>')

    def box(self, x, y, s, c=BLUE, w=230, h=84, sub=None, round_=14):
        self.items.append(f'<rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" rx="{round_}" fill="{c[0]}" stroke="{c[1]}" stroke-width="2"/>')
        if sub:
            n = sub.count("\n") + 1
            self.text(x, y - 10 * n, s, 18, c[1], 700)
            self.text(x, y + 16, sub, 14.5)
        else:
            self.text(x, y, s, 17, c[1], 600)

    def ask(self, x, y, s, w=250, h=130, c=AMBER):
        p = f"{x - w / 2},{y} {x},{y - h / 2} {x + w / 2},{y} {x},{y + h / 2}"
        self.items.append(f'<polygon points="{p}" fill="{c[0]}" stroke="{c[1]}" stroke-width="2"/>')
        self.text(x, y, s, 15.5, INK, 600)

    def go(self, *pts, label=None, at=None):
        d = " ".join(f"{'M' if i == 0 else 'L'}{x},{y}" for i, (x, y) in enumerate(pts))
        self.lines.append(f'<path d="{d}" fill="none" stroke="#475569" stroke-width="2" stroke-linejoin="round" marker-end="url(#m)"/>')
        if label:
            x, y = at or ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2 - 16)
            self.text(x, y, label, 14, "#475569", 600)

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" font-family="Segoe UI, Arial">'
                '<defs><marker id="m" markerWidth="11" markerHeight="9" refX="9.5" refY="4.5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L11,4.5 L0,9 z" fill="#475569"/></marker></defs>'
                f'<rect width="100%" height="100%" fill="#fff"/><rect x="1" y="1" width="{self.w - 2}" height="{self.h - 2}" rx="18" fill="none" stroke="#e2e8f0" stroke-width="2"/>'
                f'{"".join(self.lines)}{"".join(self.items)}</svg>')


def overview():
    d = D(1150, 530, "How CarbonX works")
    top = [("1. Collect", "bills, fuel records,\nproduction", BLUE), ("2. Fingerprint", "SHA-256 hash of\nevery document", VIOLET), ("3. Choose factor", "right CEA version,\nrecorded by name", AMBER)]
    bot = [("6. Share", "evidence pack\nanyone can check", GREEN), ("5. Lock", "report saved with\nits own hash", VIOLET), ("4. Calculate", "units checked first,\nthen exact maths", BLUE)]
    xs = [215, 575, 935]
    for (a, s, c), x in zip(top, xs):
        d.box(x, 185, a, c, 280, 120, s)
    for (a, s, c), x in zip(bot, xs):
        d.box(x, 410, a, c, 280, 120, s)
    d.go((355, 185), (433, 185)); d.go((715, 185), (793, 185)); d.go((935, 247), (935, 348))
    d.go((795, 410), (717, 410)); d.go((435, 410), (357, 410))
    return d


def three_readings():
    d = D(1150, 500, "Same plant, same electricity, three answers")
    d.box(575, 145, "One plant in FY2025-26", GREY, 420, 90, "nothing physical has changed since FY2023-24")
    cols = [(210, "Baseline year's factor", "0.7275 tCO2/MWh", "No change\n0.00%", RED),
            (575, "'Latest' when reports were due", "0.7097 tCO2/MWh", "Looks a little better\n-2.45%", AMBER),
            (940, "'Latest' after the new release", "0.6751 tCO2/MWh", "Looks much better\n-7.20%", GREEN)]
    for x, a, b, r, c in cols:
        d.go((575, 190), (575, 225), (x, 225), (x, 262))
        d.box(x, 310, "", BLUE, 335, 96)
        d.text(x, 294, a, 16.5, BLUE[1], 700); d.text(x, 326, b, 16)
        d.go((x, 358), (x, 398))
        d.box(x, 440, r, c, 290, 82)
    return d


def calculation():
    d = D(1150, 650, "How one emission figure is calculated")
    d.box(200, 150, "Activity recorded", BLUE, 270, 90, "e.g. 1,200 MWh, April 2025")
    d.box(575, 150, "Pick the factor version", BLUE, 290, 90, "using the selected rule")
    d.ask(950, 150, "Do the units\nmatch?", 260, 140)
    d.box(950, 365, "Stop: show the error", RED, 290, 90, "no number is produced")
    d.box(575, 365, "Multiply exactly", BLUE, 290, 90, "quantity x factor")
    d.box(200, 365, "Record the line", VIOLET, 280, 100, "figure + document\n+ factor version")
    d.box(200, 565, "Add up all lines", BLUE, 280, 90, "Scope 1 + Scope 2")
    d.box(575, 565, "Divide by production", BLUE, 290, 90, "emission intensity")
    d.box(950, 565, "Save the report", GREEN, 290, 90, "with a SHA-256 hash")
    d.go((337, 150), (428, 150)); d.go((722, 150), (818, 150))
    d.go((950, 222), (950, 318), label="No", at=(980, 268))
    d.go((880, 190), (880, 270), (575, 270), (575, 318), label="Yes", at=(725, 248))
    d.go((428, 365), (342, 365)); d.go((200, 417), (200, 518)); d.go((342, 565), (428, 565)); d.go((722, 565), (803, 565))
    return d


def revision():
    d = D(1150, 560, "What happens when CEA revises a factor")
    d.box(225, 160, "March: report filed", BLUE, 310, 96, "uses the factor as published then")
    d.box(225, 345, "August: CEA revises it", AMBER, 310, 96, "new value for the same year")
    d.box(690, 160, "Old value is kept", GREEN, 330, 96, "marked as replaced, never deleted")
    d.box(690, 345, "New value is added", GREEN, 330, 96, "with the date it was learned")
    d.go((225, 210), (225, 295)); d.go((382, 345), (523, 345)); d.go((382, 330), (450, 330), (450, 160), (523, 160))
    d.box(690, 490, "Old report rebuilt: identical to the byte   |   New reports: use the new value", VIOLET, 860, 70)
    d.go((690, 395), (690, 453))
    return d


def tamper():
    d = D(1150, 520, "How a hidden edit gets caught")
    for i, x in enumerate([205, 575, 945]):
        d.box(x, 190, f"Entry {i + 1}", GREEN, 300, 130, ["bill added\nhash = A7F2", "reading: 1,200 MWh\ncontains A7F2, hash = 9C41", "report saved\ncontains 9C41, hash = E305"][i])
    d.go((357, 190), (423, 190)); d.go((727, 190), (793, 190))
    d.box(575, 385, "Someone changes 1,200 to 900", RED, 370, 80)
    d.go((575, 343), (575, 258))
    d.box(575, 475, "Entry 2 now hashes to something else, so the chain no longer matches: ALERT", RED, 900, 58)
    d.go((575, 427), (575, 444))
    return d


def verdict():
    d = D(1150, 600, "Deciding pass, fail, or 'depends on the reading'")
    d.box(575, 140, "Take the plant's real reduction", BLUE, 390, 76)
    d.ask(575, 290, "Does it meet the target\nunder the STRICTEST\nreading?", 390, 160)
    d.ask(575, 500, "Does it meet the target\nunder the EASIEST\nreading?", 390, 160)
    d.box(985, 290, "Certain PASS", GREEN, 260, 100, "whichever reading\nis used")
    d.box(985, 500, "THE READING DECIDES", AMBER, 290, 100, "pass under one,\nfail under another")
    d.box(165, 500, "Certain FAIL", RED, 260, 100, "whichever reading\nis used")
    d.go((575, 180), (575, 208)); d.go((772, 290), (853, 290), label="Yes")
    d.go((575, 372), (575, 418), label="No", at=(605, 392))
    d.go((772, 500), (838, 500), label="Yes"); d.go((378, 500), (297, 500), label="No")
    return d


def bills():
    d = D(1150, 640, "How an electricity bill is read")
    d.box(195, 150, "Bill uploaded", BLUE, 270, 88, "PDF or scan")
    d.ask(575, 150, "Is it a\ndigital PDF?", 260, 140)
    d.box(955, 150, "Run OCR", BLUE, 260, 88, "RapidOCR reads the image")
    d.box(575, 345, "Find the units consumed", VIOLET, 330, 100, "model ranks every number\nand gives a confidence")
    d.ask(575, 535, "Has a person\nconfirmed it?", 280, 150)
    d.box(955, 535, "Counted in emissions", GREEN, 290, 90, "kWh x grid factor")
    d.box(195, 535, "Waits in review queue", AMBER, 300, 90, "not counted")
    d.go((332, 150), (443, 150)); d.go((707, 150), (823, 150), label="No")
    d.go((575, 222), (575, 293), label="Yes", at=(607, 252)); d.go((955, 196), (955, 345), (742, 345))
    d.go((575, 397), (575, 458)); d.go((717, 535), (808, 535), label="Yes"); d.go((433, 535), (347, 535), label="No")
    return d


def credit():
    d = D(1150, 470, "Life of a carbon credit")
    d.box(170, 270, "Issued", BLUE, 230, 100, "plant beat\nits target")
    d.box(550, 270, "Held", VIOLET, 230, 100, "can be transferred\nany number of times")
    d.box(960, 150, "Surrendered", GREEN, 270, 100, "used to meet\nan obligation")
    d.box(960, 390, "Retired", GREY, 270, 100, "taken out of\ncirculation for good")
    d.go((287, 270), (433, 270), label="transfer")
    d.go((667, 250), (740, 250), (740, 150), (823, 150), label="surrender", at=(745, 126))
    d.go((667, 290), (740, 290), (740, 390), (823, 390), label="retire", at=(745, 415))
    d.go((170, 218), (170, 105), (823, 105), label="surrender directly", at=(440, 84))
    d.go((170, 322), (170, 432), (823, 432), label="retire directly", at=(440, 411))
    return d


def evidence():
    d = D(1150, 570, "How an outsider checks a CarbonX report")
    d.box(210, 165, "Receive the pack", BLUE, 300, 100, "report + evidence list\n+ hashes, in one zip")
    d.box(600, 165, "Run the checker", BLUE, 300, 100, "one small script,\nno CarbonX needed")
    d.ask(600, 385, "Do all hashes and\nsums match?", 330, 160)
    d.box(985, 385, "Pack is intact", GREEN, 260, 100, "verifier moves on to\njudging the evidence")
    d.box(210, 385, "Pack was altered", RED, 280, 100, "checker names the\nfile that changed")
    d.go((362, 165), (448, 165)); d.go((600, 217), (600, 303))
    d.go((767, 385), (853, 385), label="Yes"); d.go((433, 385), (352, 385), label="No")
    d.text(575, 522, "A match proves nothing was changed. Whether the bills are genuine is still the verifier's call.", 16, "#475569", 600)
    return d


def journey():
    d = D(1150, 330, "Using the public bills calculator")
    steps = [("Add bills", "dates, units,\nreading"), ("Confirm", "check each\nvalue"), ("Emissions", "per financial\nyear"), ("Reduction", "your saving vs\nthe grid's"), ("Export", "file with factor\nand checksum")]
    for i, (a, s) in enumerate(steps):
        x = 130 + i * 222
        d.box(x, 200, a, [BLUE, AMBER, BLUE, VIOLET, GREEN][i], 186, 150, s)
        if i:
            d.go((x - 127, 200), (x - 95, 200))
    return d


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    figs = [overview, three_readings, calculation, revision, tamper, verdict, bills, credit, evidence, journey]
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(device_scale_factor=2)
        for f in figs:
            d = f()
            pg.set_viewport_size({"width": d.w, "height": d.h})
            pg.set_content(f"<!doctype html><style>body{{margin:0}}</style>{d.svg()}")
            pg.screenshot(path=str(OUT / f"{f.__name__}.png"))
        b.close()
    print("wrote", len(figs), "figures to", OUT)
