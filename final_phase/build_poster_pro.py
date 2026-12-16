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
tiles3 = "".join(f'<div class="stat"><b>{a}</b><span>{b}</span><em>{c}</em></div>' for a, b, c in (stats[0], stats[2], stats[4]))
tech = "".join(f"<span>{t}</span>" for t in ["Python", "PostgreSQL 16", "FastAPI", "SQLAlchemy 2", "Alembic", "Hypothesis", "scikit-learn", "RapidOCR", "pdfplumber", "JavaScript", "GitHub Actions", "GitHub Pages"])

def at(x, y, w, h):
    """A box at the reference poster's own coordinates, in inches."""
    return f'style="left:{x*96:.0f}px;top:{y*96:.0f}px;width:{w*96:.0f}px;height:{h*96:.0f}px"'


def bar(title, x, y, w=8.02):
    return f'<div class="bar" {at(x, y, w, .38)}>{title}</div>'


page = f"""<!doctype html><meta charset="utf-8"><style>
* {{ box-sizing:border-box; margin:0; }}
body {{ position:relative; width:{W}px; height:{H}px; overflow:hidden; font-family:'Segoe UI',system-ui,sans-serif; color:#e8f0fa; background:#4472c4; }}
div.a, .bar {{ position:absolute; }}
.col {{ position:absolute; border-radius:26px; border:2px solid #cfe0ff;
  background: linear-gradient(#ffffff06 1px,transparent 1px) 0 0/42px 42px, linear-gradient(90deg,#ffffff06 1px,transparent 1px) 0 0/42px 42px, radial-gradient(700px 600px at 90% 0%, #0e4a40 0%, transparent 65%), #070f21; }}
.bar {{ background:#ffc000; border:1.5px solid #3b3000; color:#0b2a6f; text-align:center; font:700 24px/34px 'Comic Sans MS',cursive; z-index:3; box-shadow:0 0 22px #ffc00055; }}
.head {{ position:absolute; background:#fff; border:1.5px solid #111; }}
.head img {{ position:absolute; left:10px; top:8px; height:172px; }}
.head .t {{ position:absolute; left:190px; right:130px; text-align:center; font-family:'Trebuchet MS',sans-serif; }}
.go {{ position:absolute; right:20px; top:8px; font:italic 20px Georgia,serif; color:#4a3b8f; }}
.cl {{ position:absolute; right:40px; bottom:14px; font:700 27px 'Trebuchet MS',sans-serif; color:#843c0c; }}
p, li {{ font-size:19.5px; line-height:1.42; color:#cfdcec; }} li {{ margin:7px 0 0 22px; }} li::marker {{ color:#2ee6a6; }}
p b, li b {{ color:#fff; }}
.stats {{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-top:12px; }}
.stat {{ border:1px solid #2ee6a640; border-radius:14px; padding:8px 4px; text-align:center; background:linear-gradient(160deg,#ffffff12,#ffffff04); }}
.stat b {{ display:block; font-size:33px; line-height:1.05; color:#2ee6a6; font-weight:800; }} .stat span {{ display:block; font-size:12.5px; font-weight:600; }} .stat em {{ display:block; font-size:11px; color:#9fb3c8; font-style:normal; }}
.hook {{ margin-top:12px; border-radius:12px; padding:10px 14px; background:#ff5d7314; border-left:5px solid #ff5d73; }}
.pipe {{ display:flex; flex-direction:column; gap:30px; }}
.step {{ position:relative; display:grid; grid-template-columns:96px 1fr; align-items:center; border-radius:16px; padding:11px 16px 11px 6px; background:linear-gradient(100deg,#12305a,#0b1a34); border:1px solid #58a6ff66; }}
.step:not(:last-child)::after {{ content:"\\25BC"; position:absolute; left:50%; bottom:-28px; color:#2ee6a6; font-size:19px; }}
.step i {{ grid-row:span 3; text-align:center; font-style:normal; font-size:50px; font-weight:800; color:#58a6ff; opacity:.6; }}
.step b {{ font-size:21px; letter-spacing:3px; }} .step span {{ font-size:16.5px; color:#cfdcec; }} .step em {{ font-size:15px; color:#2ee6a6; font-style:normal; }}
.eq {{ font-family:Cambria,Georgia,serif; font-size:29px; text-align:center; color:#fff; padding:12px 8px; margin:10px 0 8px; border-radius:14px; background:#2ee6a60f; border:1px dashed #2ee6a666; }}
.tech {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; }}
.tech span {{ display:flex; align-items:center; justify-content:center; text-align:center; height:64px; border-radius:14px; font-size:16.5px; font-weight:600; background:#58a6ff14; border:1px solid #58a6ff66; color:#bcd8ff; }}
svg {{ width:100%; display:block; }} svg .grid {{ stroke:#ffffff14; }} svg .ax {{ fill:#9fb3c8; font-size:12.5px; }}
.cap {{ font-size:15px; text-align:center; margin:-2px 0 6px; }}
.worlds {{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin:10px 0; }}
.worlds div {{ border-radius:12px; padding:9px 6px; text-align:center; background:#ffffff0a; border-top:4px solid; }}
.worlds b {{ display:block; font-size:30px; }} .worlds span {{ font-size:12.5px; color:#9fb3c8; line-height:1.25; display:block; }}
.shot {{ width:100%; height:236px; object-fit:cover; object-position:top; border-radius:12px; border:1px solid #ffffff33; display:block; }}
.qrrow {{ display:flex; gap:16px; align-items:center; margin-top:12px; background:#fff; border-radius:16px; padding:8px 14px; color:#060d1c; box-shadow:0 0 34px #2ee6a644; }}
.qrrow img {{ width:112px; }} .qrrow b {{ display:block; font-size:23px; }} .qrrow span {{ font-size:15px; }}
.fine {{ font-size:12px !important; color:#8ea3bb !important; margin-top:8px; text-align:center; }}
</style>

<div class="head" {at(.1, .04, 16.33, 1.96)}><img src="{LOGO}">
<div class="t" style="top:16px;font-size:32px;font-weight:700;color:#002060">RV College of Engineering, Bengaluru &ndash; 560059.</div>
<div class="t" style="top:64px;font-size:31px;font-weight:700;color:#843c0c">Title: CarbonX &ndash; Traceable, Reproducible Carbon Accounting</div>
<div class="t" style="top:110px;font:23px/1.28 'Times New Roman',serif;color:#002060">Sushma Bhandari | Ishita Rawal | Yash Bhalotia | Shreyas Kale<br>1RV24CS293 | 1RV24CS106 | 1RV24CI142 | 1RV24CD049</div>
<div class="go">Go, change the world</div><div class="cl">Cluster: CSE</div></div>

<div class="col" {at(.16, 2.15, 8.16, 21.1)}></div>
<div class="col" {at(8.42, 2.15, 8.02, 21.1)}></div>

{bar("Introduction", .28, 2.35, 7.92)}
<div class="a" {at(.32, 2.82, 7.84, 2.95)}><p>India&rsquo;s Carbon Credit Trading Scheme sets emission targets for industrial plants. <b>CarbonX</b> is a time-travelling carbon ledger: every emission figure is <b>traceable to its evidence</b>, and every past report is <b>reproducible to the byte</b>.</p><div class="stats">{tiles3}</div></div>

{bar("Problem Definition", .28, 5.8, 7.92)}
<div class="a" {at(.32, 6.27, 7.84, 2.05)}><p>Calculating emissions is one multiplication. <b>Proving them is not.</b></p>
<ul><li>Evidence is scattered over bills, spreadsheets and email</li><li>CEA revises the grid emission factor, including past years</li><li>BEE&rsquo;s rule says use the <b>&ldquo;latest&rdquo;</b> factor, but not as of when</li></ul></div>

{bar("Objectives", .28, 8.37, 7.92)}
<div class="a" {at(.32, 8.8, 7.84, 3.05)}><ul><li>Open registry of India&rsquo;s grid-factor history</li><li>Past reports reproducible after any revision</li><li>Tamper-evident audit trail enforced by the database</li><li>Wrong units rejected before a number exists</li><li>Measure when the rule, not the plant, decides</li><li>A free calculator for plants to check their own bills</li></ul></div>

{bar("Methodology", .28, 11.94, 7.92)}
<div class="a" {at(.6, 12.5, 7.28, 10.65)}><div class="pipe">{pipe}</div>
<div class="eq"><i>r</i> &nbsp;&ge;&nbsp; 1 &minus; (1 &minus; <i>t</i>) / (1 + <i>s</i>&middot;<i>d</i>)</div>
<p class="cap"><i>r</i> real reduction, <i>t</i> target, <i>s</i> Scope 2 share, <i>d</i> factor shift under a reading</p></div>

{bar("Tools used", 8.53, 2.35, 7.8)}
<div class="a" {at(8.6, 2.93, 7.66, 2.9)}><div class="tech">{tech}</div></div>

{bar("Results and Discussions", 8.53, 5.91, 7.8)}
<div class="a" {at(8.6, 6.35, 7.66, 6.75)}>{sensitivity()}<p class="cap">CEA series choice alone crosses the 5% threshold at a <b>23%</b> Scope 2 share</p>{window()}<p class="cap">At disclosed shares, the reading alone decides a 1% target over <b>0.07 to 1.39 points</b></p></div>

{bar("Conclusions", 8.53, 13.12, 7.8)}
<div class="a" {at(8.62, 13.6, 7.62, 3.2)}><p>One rule, three factors a verifier could apply for FY2025-26 (tCO<sub>2</sub>/MWh):</p>
<div class="worlds"><div style="border-color:#58a6ff"><b>0.7275</b><span>same as the baseline year</span></div><div style="border-color:#ffc531"><b>0.7097</b><span>&ldquo;latest&rdquo; when reports were due</span></div><div style="border-color:#ff5d73"><b>0.6751</b><span>&ldquo;latest&rdquo; once v22 came out</span></div></div>
<p>Same plant, same electricity, <b>three different emission figures</b>. Naming the factor version in the rule would remove the ambiguity.</p></div>

{bar("Outcome of the work", 8.53, 16.84, 7.8)}
<div class="a" {at(8.62, 17.3, 7.62, 5.9)}><ul style="margin-top:-7px"><li>Working ledger on PostgreSQL 16, <b>384 tests passing</b></li><li>Public bills calculator, live on the web</li><li>Research paper prepared in IEEE format</li></ul>
<img class="shot" style="margin-top:12px" src="{SHOT}">
<div class="qrrow"><img src="{QR}"><div><b>SCAN &amp; TRY IT LIVE</b><span>shreyaskale7.github.io/CarbonX<br>github.com/Shreyaskale7/CarbonX</span></div></div>
<p class="fine">Research prototype and decision support for accredited verifiers. It does not verify emissions or issue assurance opinions.</p></div>
"""

OUT.mkdir(exist_ok=True)
target = OUT / "CarbonX_EL_Final_Poster"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": W, "height": H})
    pg.set_content(page)
    over = pg.evaluate("""() => [...document.querySelectorAll('div.a')].map(d => [d.style.top, Math.round(d.scrollHeight - d.clientHeight)]).filter(x => x[1] > 2)""")
    print("sections that overflow (top, px):", over)
    pg.screenshot(path=f"{target}.png")
    pg.pdf(path=f"{target}.pdf", width=f"{W}px", height=f"{H}px", print_background=True, page_ranges="1")
    b.close()
