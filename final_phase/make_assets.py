"""Pictures reused by the final-phase deck, report and poster. Run: python final_phase/make_assets.py

Console screenshots come from the offline page; the window chart is computed with carbonx.compliance.certain;
the factor-history figures are converted from docs/figures. Nothing here is typed in by hand except labels.
"""
import pathlib
import sys
from fractions import Fraction

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "final_phase" / "assets"
sys.path.insert(0, str(ROOT / "src"))
from carbonx.compliance import certain

READINGS = [Fraction(0), Fraction(-245, 10000), Fraction(-720, 10000)]   # 0.00%, -2.45%, -7.20%, as in the paper
VIEWS = {"Start here": "c_start", "Every figure": "c_figures", "BEE forms": "c_bee",
         "Factor history": "c_history", "How much it matters": "c_matters"}


def window_chart() -> None:
    xs = [i / 100 for i in range(51)]
    lo, hi = [], []
    for s in xs:
        a, b = certain.window(Fraction(s).limit_denominator(1000), READINGS, Fraction(1, 100))
        lo.append(float(a) * 100)
        hi.append(float(b) * 100)
    fig, ax = plt.subplots(figsize=(7.2, 4.1), dpi=200)
    ax.fill_between([x * 100 for x in xs], lo, hi, color="#2a6fb0", alpha=0.55, lw=0)
    ax.plot([x * 100 for x in xs], lo, color="#1b4f80", lw=1.6)
    ax.plot([x * 100 for x in xs], hi, color="#1b4f80", lw=1.6)
    ax.axvspan(1.0, 19.3, ymin=0, ymax=0.045, color="#444444")
    ax.text(10, -4.3, "company-wide disclosures: 1% to 19%\n(not the CCTS target basis)", ha="center", va="bottom", fontsize=7.5, color="#222222")
    ax.text(32, 4.6, "plant passes under every reading", fontsize=9.5, color="#222222", ha="center")
    ax.text(32, -3.3, "plant fails under every reading", fontsize=9.5, color="#222222", ha="center")
    ax.text(40, 0.0, "the reading\ndecides", fontsize=9.5, color="white", ha="center", va="center", fontweight="bold")
    ax.axhline(0, color="#777777", lw=0.8, ls=":")
    ax.set_xlim(0, 50)
    ax.set_ylim(-5, 6)
    ax.set_xlabel("Scope 2 share of the target basis (%)", fontsize=9.5)
    ax.set_ylabel("real reduction at the plant (%)", fontsize=9.5)
    ax.set_title("Real reduction needed to meet a 1% target, by reading of the rule", fontsize=10.5, loc="left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(labelsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / "window_vs_share.png")
    plt.close(fig)


def browser_assets() -> None:
    url = (ROOT / "src/carbonx/api/static/console.html").resolve().as_uri()
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 1000})
        pg.goto(url)
        pg.wait_for_timeout(800)
        for name, f in VIEWS.items():
            pg.get_by_text(name, exact=False).first.click()
            pg.wait_for_timeout(700)
            pg.screenshot(path=str(OUT / f"{f}.png"))
        pc = b.new_page(viewport={"width": 1100, "height": 900})
        pc.goto((ROOT / "src/carbonx/api/static/calculator.html").resolve().as_uri())
        pc.wait_for_timeout(800)
        pc.locator("#s3").screenshot(path=str(OUT / "calc_split.png"))
        pc.locator("#s2").screenshot(path=str(OUT / "calc_emissions.png"))
        pc.locator("#s4").screenshot(path=str(OUT / "calc_safe.png"))
        for svg in ("rq1_sensitivity", "rq2_steps"):
            pg2 = b.new_page(viewport={"width": 760, "height": 440}, device_scale_factor=3)
            pg2.goto((ROOT / "docs/figures" / f"{svg}.svg").resolve().as_uri())
            pg2.screenshot(path=str(OUT / f"{svg}.png"))
        b.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    window_chart()
    browser_assets()
    print("assets:", sorted(p.name for p in OUT.iterdir()))
