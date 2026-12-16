"""The showcase poster: HTML + inline SVG, printed by Chromium.

    python final_phase/build_poster_pro.py   ->  final_phase/out/CarbonX_EL_Final_Poster.pdf and .png   (needs playwright, qrcode)
"""
import base64
import io
from pathlib import Path

import qrcode
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ASSETS, OUT = HERE / "assets", HERE / "out"
W, H = 1587, 2245   # 16.53 x 23.39 in at 96 dpi: the college poster size


def b64(data: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(data).decode()


buf = io.BytesIO()
qrcode.make("https://shreyaskale7.github.io/CarbonX/", box_size=10, border=2).save(buf, format="PNG")
QR, LOGO, SHOT = b64(buf.getvalue()), b64((ASSETS / "rvce_logo.png").read_bytes()), b64((ASSETS / "calc_split.png").read_bytes())


def sensitivity() -> str:
    """RQ1: change in total = Scope 2 share x factor change."""
    x0, y0, w, h, top = 58, 268, 560, 228, 25.0
    def px(s): return x0 + w * s / 100
    def py(v): return y0 - h * v / top
    o = ['<svg viewBox="0 0 720 322" style="max-height:292px">']
    for v in (0, 5, 10, 15, 20, 25):
        o.append(f'<line x1="{x0}" x2="{x0+w}" y1="{py(v)}" y2="{py(v)}" class="grid"/><text x="{x0-10}" y="{py(v)+4}" class="ax" text-anchor="end">{v}%</text>')
    for s in (0, 20, 40, 60, 80, 100):
        o.append(f'<text x="{px(s)}" y="{y0+22}" class="ax" text-anchor="middle">{s}%</text>')
    o.append(f'<text x="{x0+w/2}" y="{y0+46}" class="ax" text-anchor="middle">Scope 2 share of the target basis</text>')
    o.append(f'<line x1="{x0}" x2="{x0+w}" y1="{py(5)}" y2="{py(5)}" stroke="#ff5d73" stroke-width="2" stroke-dasharray="7 6"/><text x="{x0+w-6}" y="{py(5)-10}" fill="#ff8b9b" font-size="13" font-weight="600" text-anchor="end">5% rebaselining threshold</text>')
    for d, c, label in ((21.85, "#2ee6a6", "Series choice"), (4.87, "#ffc531", "Reading of latest"), (0.78, "#58a6ff", "Revision")):
        o.append(f'<line x1="{px(0)}" y1="{py(0)}" x2="{px(100)}" y2="{py(d)}" stroke="{c}" stroke-width="4" stroke-linecap="round"/>')
        o.append(f'<circle cx="{px(100)}" cy="{py(d)}" r="6" fill="{c}"/><text x="{px(100)+14}" y="{py(d)+(-4 if d < 1 else -2)}" fill="{c}" font-size="17" font-weight="700">{d}%</text>')
        o.append(f'<text x="{px(100)+14}" y="{py(d)+(10 if d < 1 else 14)}" fill="#9fb3c8" font-size="10.5">{label}</text>')
    xc = px(5 / 21.85 * 100)
    o.append(f'<circle cx="{xc}" cy="{py(5)}" r="13" fill="none" stroke="#fff" stroke-width="2"/><circle cx="{xc}" cy="{py(5)}" r="5" fill="#fff"/><text x="{xc}" y="{py(5)-28}" fill="#fff" font-size="14" font-weight="700" text-anchor="middle">crosses at 23%</text>')
    return "".join(o) + "</svg>"


def window() -> str:
    """RQ3: real reduction needed for a 1% target, r = 1 - (1-t)/(1+s*d), for d = 0 and d = -7.20%."""
    x0, y0, w, h, lo, hi = 66, 262, 610, 232, -3.5, 3.0
    def px(s): return x0 + w * s / 50
    def py(v): return y0 - h * (v - lo) / (hi - lo)
    def low(s): return 100 * (1 - 0.99 / (1 - 0.072 * s / 100))
    pts = [(s, low(s)) for s in range(51)]
    curve = " ".join(f"{px(s):.1f},{py(v):.1f}" for s, v in pts)
    o = ['<svg viewBox="0 0 720 322" style="max-height:292px"><defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#ffc531" stop-opacity=".25"/><stop offset="1" stop-color="#ff5d73" stop-opacity=".6"/></linearGradient></defs>']
    for v in (-3, -2, -1, 0, 1, 2, 3):
        o.append(f'<line x1="{x0}" x2="{x0+w}" y1="{py(v)}" y2="{py(v)}" class="grid"/><text x="{x0-10}" y="{py(v)+4}" class="ax" text-anchor="end">{v}%</text>')
    for s in (0, 10, 20, 30, 40, 50):
        o.append(f'<text x="{px(s)}" y="{y0+22}" class="ax" text-anchor="middle">{s}%</text>')
    o.append(f'<text x="{x0+w/2}" y="{y0+46}" class="ax" text-anchor="middle">Scope 2 share of the target basis</text>')
    o.append(f'<rect x="{px(1)}" y="{y0-h}" width="{px(19.3)-px(1)}" height="{h}" fill="#58a6ff" opacity=".10"/><text x="{(px(1)+px(19.3))/2}" y="{y0-10}" fill="#7db8ff" font-size="11" text-anchor="middle">shares disclosed by 7 companies</text>')
    o.append(f'<polygon points="{px(0)},{py(1)} {px(50)},{py(1)} ' + " ".join(f"{px(s):.1f},{py(v):.1f}" for s, v in reversed(pts)) + '" fill="url(#g)"/>')
    o.append(f'<line x1="{px(0)}" x2="{px(50)}" y1="{py(1)}" y2="{py(1)}" stroke="#2ee6a6" stroke-width="3.5"/><polyline points="{curve}" fill="none" stroke="#ff5d73" stroke-width="3.5"/>')
    o.append(f'<text x="{px(25)}" y="{py(2.1)}" fill="#2ee6a6" font-size="17" font-weight="700" text-anchor="middle">PASSES under every reading</text>')
    o.append(f'<text x="{px(38)}" y="{py(-.05)}" fill="#fff" font-size="17" font-weight="700" text-anchor="middle">THE READING DECIDES</text>')
    o.append(f'<text x="{px(32)}" y="{py(-2.75)}" fill="#ff8b9b" font-size="17" font-weight="700" text-anchor="middle">FAILS under every reading</text>')
    return "".join(o) + "</svg>"


steps = [("01", "CAPTURE", "Bills, meters, fuel records", "SHA-256 at upload"),
         ("02", "VERSION", "Bitemporal factor registry", "superseded, never overwritten"),
         ("03", "TYPE-CHECK", "Unit-safe calculation language", "kWh &times; kgCO2e/litre is refused"),
         ("04", "SEAL", "Triggers inside PostgreSQL", "hash-chained audit log"),
         ("05", "REPLAY", "Report AS OF any past date", "byte-identical output"),
         ("06", "PROVE", "Evidence pack", "re-checkable by anyone")]
pipe = "".join(f'<div class="step"><i>{n}</i><b>{t}</b><span>{a}</span><em>{b}</em></div>' for n, t, a, b in steps)
stats = [("23", "CEA database versions", "2006 &ndash; 2026"), ("2,071", "factor values", "each traced to its cell"),
         ("4.87%", "gap between two readings", "of the word &ldquo;latest&rdquo;"), ("21.85%", "spread across CEA&rsquo;s", "four average series"),
         ("384", "automated tests passing", "on PostgreSQL 16"), ("10,000", "random edit sequences", "old reports never changed")]
tiles = "".join(f'<div class="stat"><b>{a}</b><span>{b}</span><em>{c}</em></div>' for a, b, c in stats)
tech = "".join(f"<span>{t}</span>" for t in ["Python", "PostgreSQL 16", "btree_gist", "FastAPI", "SQLAlchemy 2", "Alembic", "Hypothesis", "mypy --strict", "scikit-learn", "RapidOCR", "pdfplumber", "GitHub Actions", "GitHub Pages"])

page = f"""<!doctype html><meta charset="utf-8"><style>
* {{ box-sizing:border-box; margin:0; }}
body {{ width:{W}px; height:{H}px; overflow:hidden; font-family:'Segoe UI',system-ui,sans-serif; color:#e8f0fa;
  background: radial-gradient(900px 600px at 88% 4%, #0e5c4a 0%, transparent 65%), radial-gradient(1000px 800px at 0% 100%, #152f6b 0%, transparent 62%), #060d1c; }}
body::before {{ content:""; position:absolute; inset:0; background-image:linear-gradient(#ffffff07 1px,transparent 1px),linear-gradient(90deg,#ffffff07 1px,transparent 1px); background-size:42px 42px; }}
.wrap {{ position:relative; padding:24px 40px 18px; display:flex; flex-direction:column; gap:16px; height:100%; }}
.top {{ display:flex; align-items:center; gap:22px; background:#fff; color:#14285a; border-radius:18px; padding:12px 26px; }}
.top img {{ height:96px; }} .top .c {{ flex:1; text-align:center; }}
.top h3 {{ font-size:31px; }} .top p {{ font-size:19px; margin-top:4px; }} .top p b {{ letter-spacing:.3px; }}
.top .r {{ text-align:right; font-size:17px; }} .top .r i {{ display:block; font-family:Georgia,serif; color:#4a3b8f; font-size:19px; margin-bottom:18px; }}
.top .r b {{ color:#8a3d0b; font-size:21px; }}
.hero {{ display:grid; grid-template-columns:1fr 250px; gap:26px; align-items:center; padding:8px 8px 0; }}
.kick {{ color:#2ee6a6; letter-spacing:6px; font-size:19px; font-weight:600; }}
.hero h1 {{ font-size:122px; line-height:.92; letter-spacing:-3px; font-weight:800; background:linear-gradient(95deg,#fff 30%,#2ee6a6 70%,#58a6ff); -webkit-background-clip:text; color:transparent; }}
.hero h2 {{ font-size:39px; line-height:1.2; font-weight:600; margin-top:6px; }} .hero h2 u {{ text-decoration:none; color:#ffc531; }}
.qr {{ background:#fff; border-radius:20px; padding:12px; text-align:center; color:#060d1c; box-shadow:0 0 50px #2ee6a655; }}
.qr img {{ width:100%; }} .qr b {{ display:block; font-size:19px; }} .qr span {{ font-size:12.5px; }}
.stats {{ display:grid; grid-template-columns:repeat(6,1fr); gap:14px; }}
.stat {{ border:1px solid #2ee6a640; border-radius:16px; padding:14px 10px; text-align:center; background:linear-gradient(160deg,#ffffff12,#ffffff04); }}
.stat b {{ display:block; font-size:44px; line-height:1.05; color:#2ee6a6; font-weight:800; }} .stat span {{ display:block; font-size:14.5px; font-weight:600; margin-top:4px; }} .stat em {{ display:block; font-size:12.5px; color:#9fb3c8; font-style:normal; }}
.box {{ border:1px solid #ffffff1f; border-radius:20px; padding:18px 22px; background:linear-gradient(160deg,#0f1d38e6,#0a1428e6); }}
.box h4 {{ font-size:15px; letter-spacing:4px; color:#ffc531; font-weight:700; margin-bottom:10px; display:flex; align-items:center; gap:12px; }}
.box h4::after {{ content:""; flex:1; height:1px; background:linear-gradient(90deg,#ffc53188,transparent); }}
.box p, .box li {{ font-size:19px; line-height:1.42; color:#cfdcec; }} .box li {{ margin:7px 0 0 20px; }} .box li::marker {{ color:#2ee6a6; }} .box b {{ color:#fff; }}
.row {{ display:grid; gap:20px; }} .three {{ grid-template-columns:1fr 1fr 1.08fr; }} .two {{ grid-template-columns:1fr 1fr; }}
.pipe {{ display:grid; grid-template-columns:repeat(6,1fr); gap:26px; }}
.step {{ position:relative; border-radius:16px; padding:14px 12px 16px; text-align:center; background:linear-gradient(170deg,#12305a,#0b1a34); border:1px solid #58a6ff55; }}
.step:not(:last-child)::after {{ content:"\\276F"; position:absolute; right:-23px; top:50%; transform:translateY(-50%); color:#2ee6a6; font-size:27px; }}
.step i {{ display:block; font-style:normal; font-size:42px; font-weight:800; color:#58a6ff; opacity:.55; line-height:1; }}
.step b {{ display:block; font-size:19px; letter-spacing:2px; margin:6px 0 5px; }} .step span {{ display:block; font-size:14.5px; color:#cfdcec; line-height:1.3; }} .step em {{ display:block; font-size:13px; color:#2ee6a6; font-style:normal; margin-top:6px; line-height:1.3; }}
svg {{ width:100%; display:block; }} svg .grid {{ stroke:#ffffff14; }} svg .ax {{ fill:#9fb3c8; font-size:12.5px; }}
.cap {{ font-size:16.5px !important; margin-top:6px; }}
.eq {{ font-family:Cambria,Georgia,serif; font-size:30px; text-align:center; color:#fff; padding:16px 8px; margin:6px 0 12px; border-radius:14px; background:#2ee6a60f; border:1px dashed #2ee6a666; }}
.worlds {{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-top:14px; }}
.worlds div {{ border-radius:12px; padding:10px 6px; text-align:center; background:#ffffff0a; border-top:4px solid; }}
.worlds b {{ display:block; font-size:28px; }} .worlds span {{ font-size:12.5px; color:#9fb3c8; line-height:1.25; display:block; }}
.shot img {{ width:100%; height:318px; object-fit:cover; object-position:top; border-radius:12px; border:1px solid #ffffff33; box-shadow:0 12px 40px #000a; display:block; }}
.tech {{ display:flex; flex-wrap:wrap; gap:6px; justify-content:center; }}
.tech span {{ padding:7px 10px; border-radius:99px; font-size:13.5px; background:#58a6ff14; border:1px solid #58a6ff55; color:#bcd8ff; }}
.foot {{ margin-top:auto; display:flex; justify-content:space-between; font-size:14px; color:#8ea3bb; border-top:1px solid #ffffff1a; padding-top:12px; }}
</style>
<div class="wrap">
<div class="top"><img src="{LOGO}"><div class="c"><h3>RV College of Engineering, Bengaluru &ndash; 560059</h3>
<p><b>Sushma Bhandari</b> 1RV24CS293 &nbsp;|&nbsp; <b>Ishita Rawal</b> 1RV24CS106</p><p><b>Yash Bhalotia</b> 1RV24CI142 &nbsp;|&nbsp; <b>Shreyas Kale</b> 1RV24CD049</p><p>Faculty Mentor: Dr. Harsha</p></div>
<div class="r"><i>Go, change the world</i><b>Cluster: CSE</b><br>Experiential Learning<br>SDG 13: Climate Action</div></div>

<div class="hero"><div><div class="kick">INDIA&rsquo;S CARBON CREDIT TRADING SCHEME</div><h1>CarbonX</h1>
<h2>A time-travelling carbon ledger: every emission figure <u>traceable to its evidence</u>, every past report <u>reproducible to the byte</u>.</h2></div>
<div class="qr"><img src="{QR}"><b>SCAN &amp; TRY IT LIVE</b><span>shreyaskale7.github.io/CarbonX</span></div></div>

<div class="stats">{tiles}</div>

<div class="row three">
<div class="box"><h4>THE PROBLEM</h4><p>Calculating emissions is one multiplication. <b>Proving them is not.</b></p>
<ul><li>Evidence is scattered over bills, spreadsheets and email</li><li>CEA revises the grid emission factor, including past years</li><li>BEE&rsquo;s rule says use the <b>&ldquo;latest&rdquo;</b> factor, but not as of when</li></ul></div>
<div class="box"><h4>OBJECTIVES</h4><ul style="margin-top:-7px"><li>Open registry of India&rsquo;s grid-factor history</li><li>Past reports reproducible after any revision</li><li>Tamper-evident audit trail enforced by the database</li><li>Wrong units rejected before a number exists</li><li>Measure when the rule, not the plant, decides</li></ul></div>
<div class="box"><h4>ONE RULE, THREE NUMBERS</h4><p>Grid factor a verifier could apply for FY2025-26, in tCO<sub>2</sub>/MWh:</p>
<div class="worlds"><div style="border-color:#58a6ff"><b>0.7275</b><span>same as the baseline year</span></div><div style="border-color:#ffc531"><b>0.7097</b><span>&ldquo;latest&rdquo; when reports were due</span></div><div style="border-color:#ff5d73"><b>0.6751</b><span>&ldquo;latest&rdquo; once v22 came out</span></div></div>
<p class="cap">Same plant. Same electricity. <b>Three different emission figures.</b></p></div>
</div>

<div class="box"><h4>ARCHITECTURE</h4><div class="pipe">{pipe}</div></div>

<div class="row two">
<div class="box"><h4>RESULT 1 &middot; WHEN DOES THE FACTOR MATTER?</h4>{sensitivity()}<p class="cap">The choice of CEA series alone crosses the 5% threshold once electricity is over <b>23%</b> of a plant&rsquo;s target-basis emissions. Effects apply to the Scope 2 part only.</p></div>
<div class="box"><h4>RESULT 2 &middot; WHO DECIDES PASS OR FAIL?</h4>{window()}<p class="cap">Real reduction needed for a 1% reference target. At the shares seven companies disclose, the reading alone decides over a band <b>0.07 to 1.39 points</b> wide.</p></div>
</div>

<div class="row two" style="grid-template-columns:1.08fr 1fr">
<div class="box shot"><h4>LIVE PRODUCT &middot; BRING YOUR OWN BILLS</h4><img src="{SHOT}"><p class="cap">Splits a reduction into <b>what you saved</b> and <b>what the grid gave you</b>. Runs in the browser, uploads nothing. (Example data.)</p></div>
<div class="box"><h4>THE MATHEMATICS</h4><p>A plant meets target <i>t</i> under a reading that shifts the factor by <i>d</i> if and only if its real reduction <i>r</i> satisfies</p>
<div class="eq"><i>r</i> &nbsp;&ge;&nbsp; 1 &minus; (1 &minus; <i>t</i>) / (1 + <i>s</i>&middot;<i>d</i>)</div>
<p>where <i>s</i> is the Scope 2 share. The bound is monotone in <i>d</i>, so <b>two evaluations settle the outcome under every reading</b>, a certain answer in the sense of Imieli&#324;ski and Lipski (1984).</p>
<h4 style="margin-top:26px">CONCLUSION &amp; OUTCOMES</h4>
<ul style="margin-top:-7px"><li>Naming the factor version in the rule would remove the ambiguity</li><li>Working ledger, public calculator and open code</li><li>Research paper prepared in IEEE format</li><li>Next: per-sector curves, bills from more utilities, a pilot plant</li></ul></div>
</div>

<div class="tech">{tech}</div>
<div class="foot"><span>Research prototype and decision support for accredited verifiers. It does not verify emissions or issue assurance opinions.</span><span>github.com/Shreyaskale7/CarbonX</span></div>
</div>"""

OUT.mkdir(exist_ok=True)
target = OUT / "CarbonX_EL_Final_Poster"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": W, "height": H})
    pg.set_content(page)
    used = pg.evaluate("""() => { const f = document.querySelector('.foot'); f.style.marginTop = '0';
        const b = f.getBoundingClientRect().bottom; f.style.marginTop = 'auto'; return Math.round(b); }""")
    print("content height", used, "of", H)
    pg.screenshot(path=f"{target}.png")
    pg.pdf(path=f"{target}.pdf", width=f"{W}px", height=f"{H}px", print_background=True, page_ranges="1")
    b.close()
