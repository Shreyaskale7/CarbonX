"""The poster, made by filling a college reference poster (.pptx) with CarbonX's content.

    python final_phase/build_poster_rvce.py <reference_poster.pptx>
      -> final_phase/out/CarbonX_EL_Poster_Classic.pptx, .pdf, .png   (needs PowerPoint)

The frame, logo, yellow section bars and fonts are the reference's. Shapes are addressed by their index in that file.
"""
import copy
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pptx
import win32com.client
from matplotlib.patches import FancyBboxPatch
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ASSETS, OUT = HERE / "assets", HERE / "out"


def methodology(path: Path) -> None:
    steps = [("1. Source evidence", "Bills, meter readings, fuel records\nSHA-256 fingerprint at upload"),
             ("2. Emission factor registry", "23 CEA versions, 2,071 values\nsuperseded, never overwritten"),
             ("3. Unit-checked calculation", "kWh x kgCO2e/kWh is allowed\nkWh x kgCO2e/litre is refused"),
             ("4. Audit trail in the database", "PostgreSQL triggers\nhash-chained change log"),
             ("5. Report and evidence pack", "Old reports rebuild byte for byte\nanyone can re-check the pack")]
    cols = ["#1f4e79", "#2e7d32", "#3b5bab", "#6a4c93", "#c06b00"]
    fig, ax = plt.subplots(figsize=(7.12, 10.07), dpi=200)
    ax.set_xlim(0, 7.12), ax.set_ylim(0, 10.07), ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    h, gap = 1.52, 0.56
    for i, ((t, b), c) in enumerate(zip(steps, cols, strict=True)):
        y = 10.0 - (i + 1) * h - i * gap
        ax.add_patch(FancyBboxPatch((0.15, y), 6.82, h, boxstyle="round,pad=0,rounding_size=0.15", fc=c + "12", ec=c, lw=1.6))
        ax.text(3.56, y + h - 0.38, t, ha="center", va="center", fontsize=15.5, color=c, fontweight="bold")
        ax.text(3.56, y + 0.52, b, ha="center", va="center", fontsize=13, color="#13233a", linespacing=1.45)
        if i < len(steps) - 1:
            ax.annotate("", (3.56, y - gap + 0.05), (3.56, y - 0.05), arrowprops={"arrowstyle": "-|>", "lw": 2, "color": "#13233a", "mutation_scale": 20})
    fig.savefig(path), plt.close(fig)


def tools(path: Path) -> None:
    names = [["Python", "PostgreSQL 16", "FastAPI", "SQLAlchemy"],
             ["Alembic", "Hypothesis", "scikit-learn", "RapidOCR"],
             ["pdfplumber", "JavaScript", "GitHub Actions", "GitHub Pages"]]
    fig, ax = plt.subplots(figsize=(7.6, 2.55), dpi=220)
    ax.set_xlim(0, 4), ax.set_ylim(0, 3), ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    for r, row in enumerate(names):
        for c, n in enumerate(row):
            ax.add_patch(FancyBboxPatch((c + 0.05, 2 - r + 0.12), 0.9, 0.76, boxstyle="round,pad=0,rounding_size=0.1", fc="#eef3fb", ec="#1f4e79", lw=1.2))
            ax.text(c + 0.5, 2 - r + 0.5, n, ha="center", va="center", fontsize=11.5, color="#1f4e79", fontweight="bold")
    fig.savefig(path), plt.close(fig)


def set_text(tf, lines, size=None) -> None:
    """Replace the text, keeping the first paragraph's and first run's formatting for every line."""
    paras = list(tf.paragraphs)
    model = next((p for p in paras if p.runs), paras[0])._p
    proto = copy.deepcopy(model)
    for p in paras:
        p._p.getparent().remove(p._p)
    for line in lines:
        new = copy.deepcopy(proto)
        tf._txBody.append(new)
        para = tf.paragraphs[-1]
        runs = para.runs
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
        run = runs[0] if runs else para.add_run()
        run.text = line
        run.font.bold = False
        if size:
            run.font.size = Pt(size)


def frames(shapes):
    for sh in shapes:
        if sh.shape_type == 6:
            yield from frames(sh.shapes)
        elif sh.has_text_frame:
            yield sh.text_frame


def put_picture(slide, old, path: Path, box=None) -> None:
    """Put path where old was, fitted inside old's box (or box, in inches) without stretching."""
    left, top, w, h = [Inches(v) for v in box] if box else (old.left, old.top, old.width, old.height)
    pic = slide.shapes.add_picture(str(path), left, top)
    k = min(w / pic.width, h / pic.height)
    pic.width, pic.height = int(pic.width * k), int(pic.height * k)
    pic.left, pic.top = int(left + (w - pic.width) / 2), int(top + (h - pic.height) / 2)
    old._element.getparent().remove(old._element)


prs = pptx.Presentation(sys.argv[1])
slide = prs.slides[0]
s = list(slide.shapes)

set_text(s[2].text_frame, ["CarbonX: Traceable, Reproducible Carbon Accounting"], 24)
for r in s[2].text_frame.paragraphs[0].runs:
    r.font.bold = True
set_text(s[3].text_frame, ["Sushma Bhandari | Ishita Rawal | Yash Bhalotia | Shreyas Kale",
                           "1RV24CS293 | 1RV24CS106 | 1RV24CI142 | 1RV24CD049"], 16)
set_text(s[29].text_frame, ["Cluster: CSE"], 20)
set_text(s[25].text_frame, [("India's Carbon Credit Trading Scheme sets emission-intensity targets for industrial plants. Calculating emissions is easy; proving them is not. "
                            "CarbonX is a research prototype that links every reported figure to its source document and emission-factor version, and rebuilds any past report exactly.")], 16)
set_text(s[27].text_frame, [("Evidence for one reported number is spread over bills, spreadsheets and email, and CEA revises the grid emission factor every year. "
                            "BEE's rule says to use the \"latest\" factor without saying as of when, so the same plant can pass or fail depending on the reading.")], 20)
objectives = next(tf for tf in frames(slide.shapes) if "Minimize expensive" in tf.text)
set_text(objectives, ["Build an open registry of India's grid emission factor history.",
                      "Make every past report reproducible after factors change.",
                      "Enforce a tamper-evident audit trail in the database.",
                      "Block calculations with wrong units.",
                      "Measure when the factor reading decides pass or fail.",
                      "Give plants a free calculator for their own bills."], 19)
set_text(s[34].text_frame, [("The two readings of \"latest\" differ by 4.87% in the factor. At the Scope 2 shares disclosed by seven companies (1% to 19.3%), "
                            "the range of real performance in which the reading alone decides a 1% target is 0.07 to 1.39 points. Naming the factor version in the rule would close it.")], 19)
set_text(s[33].text_frame, ["Working ledger on PostgreSQL 16; 384 automated tests pass.",
                            "Open record of 23 CEA database versions.",
                            "Research paper in IEEE format.",
                            "Live calculator: shreyaskale7.github.io/CarbonX"], 19)

methodology(ASSETS / "poster_methodology.png")
tools(ASSETS / "poster_tools.png")
put_picture(slide, s[35], ASSETS / "poster_methodology.png")
put_picture(slide, s[36], ASSETS / "poster_tools.png", (8.6, 2.83, 7.65, 2.98))
s[37]._element.getparent().remove(s[37]._element)
put_picture(slide, s[38], ASSETS / "rq1_sensitivity.png")
put_picture(slide, s[39], ASSETS / "window_vs_share.png")
put_picture(slide, s[40], ASSETS / "calc_split.png")

OUT.mkdir(exist_ok=True)
target = OUT / "CarbonX_EL_Poster_Classic.pptx"
prs.save(target)

app = win32com.client.Dispatch("PowerPoint.Application")
had = app.Presentations.Count
pr = app.Presentations.Open(str(target), True, False, False)
pr.SaveAs(str(target.with_suffix(".pdf")), 32)
pr.Slides(1).Export(str(target.with_suffix(".png")), "PNG", 1654, 2339)
pr.Close()
if had == 0:
    app.Quit()
print("wrote", target)
