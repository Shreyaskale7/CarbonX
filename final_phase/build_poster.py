"""A1 portrait poster: python final_phase/build_poster.py -> final_phase/out/CarbonX_EL_Final_Poster.pdf and .png"""
import base64
import io
import pathlib

import qrcode
from playwright.sync_api import sync_playwright
from pptx import Presentation

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "final_phase" / "assets"
OUT = ROOT / "final_phase" / "out"


def b64(path) -> str:
    return "data:image/png;base64," + base64.b64encode(pathlib.Path(path).read_bytes()).decode()


deck = Presentation(ROOT / "docs/CarbonX_EL_Phase2_SDG_format.pptx")
logo = next(sh for sh in deck.slides[2].slide_layout.shapes if sh.shape_type == 13)
logo_src = "data:image/png;base64," + base64.b64encode(logo.image.blob).decode()
buf = io.BytesIO()
qrcode.make("https://shreyaskale7.github.io/CarbonX/", box_size=8, border=1).save(buf, format="PNG")
qr2_src = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

HTML = f"""<!doctype html><meta charset=utf-8><style>
@page {{ size: 594mm 841mm; margin: 0 }}
* {{ box-sizing: border-box }}
body {{ margin: 0; width: 2245px; height: 3178px; font: 26px/1.28 'Bookman Old Style', Georgia, serif; color: #1f4e79; background: #fff; display: flex; flex-direction: column }}
header {{ background: #1f4e79; color: #fff; padding: 40px 70px; display: flex; align-items: center; gap: 50px }}
header img {{ height: 150px; background: #fff; border-radius: 18px; padding: 12px }}
h1 {{ font-size: 70px; line-height: 1.06; margin: 0 0 10px }}
.sub {{ font-size: 30px; opacity: .95 }}
.tag {{ display: inline-block; background: #c00000; color: #fff; padding: 6px 26px; border-radius: 40px; font-size: 26px; font-weight: bold; margin-top: 12px }}
main {{ padding: 34px 70px 20px; display: grid; grid-template-columns: 1fr 1fr; gap: 28px; flex: 1; align-content: start }}
section {{ background: #e8eef7; border-radius: 24px; padding: 26px 34px }}
section.plain {{ background: none; padding: 0 }}
.full {{ grid-column: 1 / -1 }}
h2 {{ color: #c00000; font-size: 38px; margin: 0 0 10px }}
ul {{ margin: 0; padding-left: 34px }} li {{ margin-bottom: 8px }}
.stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 22px; grid-column: 1 / -1 }}
.stat {{ background: #e8eef7; border-radius: 24px; text-align: center; padding: 20px 14px; font-size: 24px }}
.stat b {{ display: block; color: #c00000; font-size: 62px; line-height: 1.1 }}
img.fig {{ width: 100%; border-radius: 12px; border: 2px solid #c9d4e6; background: #fff }}
.cap {{ font-size: 22px; font-style: italic; margin-top: 10px }}
.steps {{ display: grid; gap: 16px }} .step {{ background: #fff; border-radius: 18px; padding: 10px 20px }} .step b {{ color: #c00000 }}
footer {{ padding: 22px 70px 30px; display: flex; gap: 40px; align-items: center; border-top: 6px solid #1f4e79; font-size: 22px }}
footer img {{ height: 130px }}
code {{ font: 23px Consolas, monospace }}
</style>
<header><img src="{logo_src}"><div>
<h1>CarbonX: traceable, reproducible carbon accounting under emission-factor revision</h1>
<div class=sub>Sushma Bhandari &middot; Ishita Rawal &middot; Yash Bhalotia &middot; Shreyas Kale &nbsp;|&nbsp; Mentor: Dr. Harsha &nbsp;|&nbsp; RV College of Engineering</div>
<span class=tag>SDG 13: Climate Action</span> &nbsp; <span class=tag style="background:#2a6fb0">SUSTAIN-A-THON 2026</span></div></header>
<main>
<section><h2>The problem</h2><ul>
<li>Under India's carbon trading scheme a plant's emission cut becomes a credit. A credit is only as good as the number behind it.</li>
<li>CEA revises the grid emission factor every year and corrects past years. Tools that overwrite values cannot rebuild a report already filed.</li>
<li>BEE says to use the <i>latest</i> factor but not latest <i>as of when</i>. Two honest readings can pass and fail the same plant.</li></ul></section>
<section><h2>What we built</h2><div class=steps>
<div class=step><b>1 Registry.</b> 23 CEA versions, 2,071 values, none ever overwritten, each with its source cell.</div>
<div class=step><b>2 Exact calculation.</b> Units checked before any number exists; the factor row used is pinned.</div>
<div class=step><b>3 Tamper-evident trail.</b> Document hashes and a hash-chained log, enforced by database triggers.</div>
<div class=step><b>4 Evidence pack.</b> A zip anyone can re-check with one standard-library script.</div><div class=step><b>5 Bills calculator.</b> Your bills in, your reduction out, split into your own use and the grid.</div></div></section>
<div class=stats>
<div class=stat><b>10,000 &times; 4</b>random edit sequences, old reports rebuilt identically, 0 failures</div>
<div class=stat><b>21.85%</b>spread of CEA's four averages, on the electricity share of a plant</div>
<div class=stat><b>4.87%</b>gap between two readings of &ldquo;latest&rdquo;</div>
<div class=stat><b>0.07-1.39 pts</b>window the reading decides, at disclosed Scope 2 shares of 1% to 19%</div></div>
<section class=full><h2>New result: who decides pass or fail, the plant or the reading?</h2>
<div style="display:grid;grid-template-columns:1.3fr 1fr;gap:30px;align-items:center">
<div><img class=fig src="{b64(ASSETS / 'window_vs_share.png')}"><div class=cap>Real reduction needed to meet a 1% target under three readings of the rule, by Scope 2 share. Readings: same factor as baseline year, latest at the deadline (&minus;2.45%), latest once FY2025-26 exists (&minus;7.20%).</div></div>
<ul><li>Each reading is a possible world. A pass that holds in every world is <b>certain</b>.</li>
<li>Only the smallest and largest factor change matter, so two exact calculations give the whole window.</li>
<li>At a 1% target: 0.72 points at a 10% share, 0.07 to 1.39 at seven disclosed company shares.</li>
<li>30% (2.19 points) is an upper-end illustration; disclosures are company totals.</li></ul></div></section>
<section><h2>The verifier's console</h2><img class=fig style="max-height:370px;object-fit:cover;object-position:top" src="{b64(ASSETS / 'c_matters.png')}"><div class=cap>One offline HTML file. Slide the plant's real reduction and see each reading's verdict. Synthetic plant data.</div></section>
<section><h2>Evidence you can check without trusting us</h2><ul>
<li>Every file in the pack has a SHA-256 in a manifest.</li>
<li><code>verify_pack.py</code> re-checks every hash and, with <code>--recompute</code>, rebuilds each line from its inputs.</li>
<li>Change one character and the check fails.</li>
<li>Credits = (target &minus; achieved intensity) &times; production, drafted as BEE Form I, Form A and entitlement.</li></ul>
<h2 style="margin-top:26px">Reading bills (AI/ML)</h2><ul><li>Digital PDFs 11 of 11; scanned 8 of 29, one utility.</li><li>Honest: the last cue was added after the first failures, so 19 of 40 is optimistic.</li></ul></section>
<section><h2>What we do not claim</h2><ul>
<li>A research prototype and decision support for accredited verifiers. Not accredited; no assurance opinion.</li>
<li>All plant data are synthetic; official targets are not loaded.</li>
<li>Every factor-change percentage applies to the Scope 2 share only.</li>
<li>The audit log is tamper-evident, not a blockchain.</li></ul></section>
<section><h2>Impact and next steps</h2><ul>
<li>CarbonX does not cut emissions. It helps make sure a claimed cut is real, traceable and judged by a clear rule.</li>
<li>Next: real bills from three utilities, cited sector shares, official targets, CEA's reply, then the open registry with a DOI.</li></ul></section>
</main>
<footer><img src="{qr2_src}"><div><b>Try the bills calculator (runs in your browser, uploads nothing):</b> shreyaskale7.github.io/CarbonX<br><br><b>Code and registry (public on GitHub):</b> github.com/Shreyaskale7/CarbonX<br>
Refs: CEA CO2 Baseline Database v1-v22; BEE detailed procedure for compliance under CCTS; GHG Protocol Corporate Standard and Scope 2 Guidance; SBTi Net-Zero Standard v2.0; Imielinski and Lipski, J. ACM 31(4), 1984.</div></footer>"""

OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 2245, "height": 3178})
    pg.set_content(HTML)
    pg.wait_for_timeout(500)
    over = pg.evaluate("document.documentElement.scrollHeight")
    print("content height", over, "of 3178")
    pg.pdf(path=str(OUT / "CarbonX_EL_Final_Poster.pdf"), width="594mm", height="841mm", print_background=True)
    pg.screenshot(path=str(OUT / "CarbonX_EL_Final_Poster.png"))
    b.close()
