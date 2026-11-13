"""A short PDF: what a company submits under CCTS (BEE's procedure), with a SAMPLE Form I and Form A worksheet.

    python scripts/bee_submission_pack.py     # -> docs/BEE_SUBMISSION_PACK_SAMPLE.pdf   (needs playwright with Chromium)

The sample figures are read from the console's embedded `bee` data (src/carbonx/api/static/console.html), which
scripts/build_console.py computes with carbonx.compliance from a synthetic plant. Nothing here is typed in except words.
Every page says it is a sample: the plant is synthetic, the targets are fictional, nothing is signed, and the layout
follows BEE's Form I (Annexure V) and Form A (Annexure VI) but is not BEE's form. Page numbers refer to the BEE file
read for this project (`data/raw/bee/bee_ccts_compliance_procedure.pdf`, 45 pages, no version label).
"""
import html
import json
import re
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONSOLE = ROOT / "src" / "carbonx" / "api" / "static" / "console.html"
OUT = ROOT / "docs" / "BEE_SUBMISSION_PACK_SAMPLE.pdf"

CSS = """
@page { size: A4; margin: 13mm 14mm 15mm; }
body { font: 9.6pt/1.38 'Segoe UI', Calibri, Arial, sans-serif; color: #111; margin: 0; }
h1 { font-size: 17pt; margin: 0 0 2px; color: #1f4e79; } h2 { font-size: 12pt; margin: 11px 0 4px; color: #1f4e79; border-bottom: 1px solid #bbb; padding-bottom: 2px; }
p { margin: 3px 0; } ul { margin: 3px 0 3px 16px; padding: 0; } li { margin: 1px 0; }
.sample { background: #fdecec; border: 1px solid #c00; color: #7a0000; padding: 5px 9px; margin: 6px 0 8px; font-size: 9pt; border-radius: 3px; }
.sub { color: #444; font-size: 9pt; margin-bottom: 4px; }
table { border-collapse: collapse; width: 100%; font-size: 8.7pt; margin: 4px 0; }
th, td { border: 1px solid #aaa; padding: 3px 6px; vertical-align: top; text-align: left; } th { background: #1f4e79; color: #fff; }
td.n { text-align: right; font-family: 'Cascadia Mono', Consolas, monospace; white-space: nowrap; }
td.m { color: #666; } .ok { color: #1a6b2e; font-weight: 600; } .bad { color: #a00000; font-weight: 600; } .k { font-weight: 600; }
.pb { break-before: page; } .note { font-size: 8.3pt; color: #444; }
.box { border: 1px solid #aab; background: #eef3fa; border-radius: 3px; padding: 5px 9px; margin: 6px 0; }
"""


def data() -> dict:
    s = CONSOLE.read_text(encoding="utf-8")
    return json.loads(re.search(r'<script id="data"[^>]*>(.*?)</script>', s, re.DOTALL).group(1))


def e(x: object) -> str:
    return html.escape(str(x))


def dp(x: str | None, places: int) -> str:
    return "not recorded" if x is None else format(Decimal(x).quantize(Decimal(1).scaleb(-places)), ",f")


def rows(items: list[tuple[str, str, str]]) -> str:
    return "".join(f"<tr><td class=k>{e(a)}</td><td class=n>{b}</td><td class=m>{e(c)}</td></tr>" for a, b, c in items)


def page() -> str:
    D = data()
    B = D["bee"]
    fi = B["form_i"]
    sc = {s["id"]: s for s in B["scenarios"]}
    below, above = sc["below"], sc["above"]
    pr, sp = fi["production"], fi["5.1(c)(iii) specific GHG emissions"]
    tag = "Synthetic plant and fictional targets. Not a filing, not signed, not BEE's form."
    org = D["meta"]["org"]

    submit = [
        ("Monitoring plan", "The company; BEE approves it", "Within about three months of a compliance cycle starting (from a law-firm summary; not confirmed in the BEE file we read)",
         "Meters, methods and sources are stored. A plan draft is not built."),
        ("Form I: Annual Energy and GHG Emissions (Annexure V, pp. 36-37)", "The company", "Every year",
         "Draft worksheet for the rows CarbonX computes (page 2)."),
        ("Baseline-year intensity (p. 8, clause 3.4(5))", "The company, from verified data", "Once, for the baseline year",
         "A cited, versioned baseline record. The BEE text does not name the year."),
        ("Form A: Performance Assessment Document (Annexure VI, p. 42)", "The company, verified by the agency", "Within three months of the end of the compliance cycle (p. 15)",
         "Draft worksheet (page 3). Entity details, measures, signature and seal are left to the company."),
        ("Form D: Compliance of GHG Emission Norms (Annexure IX, p. 45)", "The company", "With the compliance cycle's close", "Not built."),
        ("Form B: Certificate of Verification (Annexure VII, p. 43)", "The accredited carbon verification agency", "With Form A", "Never produced by CarbonX."),
        ("Form C: Certificate of Check Verification (Annexure VIII, p. 44)", "The accredited carbon verification agency", "After check verification", "Never produced by CarbonX."),
        ("Certificates earned or to buy (pp. 4 and 22)", "Worked out from Form A and the verified figures", "At the end of the cycle",
         "CarbonX gives the signed tonnes. BEE's file does not say what one certificate is worth, so no count is given."),
    ]
    sub_rows = "".join(f"<tr><td class=k>{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td><td>{e(d)}</td></tr>" for a, b, c, d in submit)

    form_i_rows = rows([
        ("Production (equivalent product)", f"{dp(pr['quantity'], 1)} {e(pr['unit'])}" if pr else "not recorded", pr["product_code"].replace("_", " ") if pr else ""),
        ("5.1(b)(i) Electricity purchased", f"{dp(fi['5.1(b)(i) electricity purchased (million kWh)'], 3)} million kWh", "inside the plant's gate"),
        ("5.1(b)(xi) Direct GHG, energy related", f"{dp(fi['5.1(b)(xi) direct GHG, energy related (tCO2e)'], 3)} tCO2e", "fuel burned on site"),
        ("5.1(b)(xii) Indirect GHG, energy related", f"{dp(fi['5.1(b)(xii) indirect GHG, energy related (tCO2e)'], 3)} tCO2e", "bought electricity"),
        ("5.1(b)(xiii) Direct GHG, process related", "not recorded", "CarbonX does not record process emissions yet"),
        ("5.1(b)(xiv) Total direct and indirect", "not given", "it includes process emissions"),
        ("Subtotal without process emissions", f"{dp(fi['subtotal_excluding_process_tco2e'], 3)} tCO2e", "what CarbonX can state"),
        ("5.1(c)(iii) Specific GHG emissions", f"{dp(sp['value'], 6)} {e(sp['unit'])}" if sp else "withheld", "total over production"),
    ])
    not_provided = "; ".join(e(k) for k in B["not_provided"])

    fa, en = below["form_a"], below["entitlement"]
    a7, f8 = fa["7 achieved specific GHG emissions"], fa["8 production (baseline)"]
    t = en["target"]
    form_a_rows = rows([
        ("1 to 6  Entity, registration number, sector, sub-sector, verifier, Form I status", "to be filled by the company", "BEE assigns the registration number"),
        ("7  Achieved specific GHG emissions", f"{dp(a7['value'], 6)} {e(a7['unit'])}" if a7 else "withheld", "the same figure as Form I"),
        ("8  Production: baseline-year output", "not recorded", "the form does not say which reading it means; both are shown"),
        ("8  Production: this cycle", f"{dp(f8['production_in_this_cycle']['quantity'], 1)} {e(f8['production_in_this_cycle']['unit'])}", ""),
        ("9  Certificates issued or purchased", "no count is given", "BEE's file does not say what one certificate is worth or how fractions round"),
        ("10 to 11  Reduction measures (year, GHG before and after, investment)", "to be filled by the company", "not verified by CarbonX"),
        ("Undertaking, signature, name, designation, seal", "the company's alone", "never generated"),
    ])
    credit = (f"<tr><td class=k>Official target (FICTIONAL)</td><td class=n>{dp(t['value'], 6)} {e(t['unit'])}</td><td class=m>{e(t['source_citation'])}</td></tr>"
              f"<tr><td class=k>Actual intensity</td><td class=n>{dp(en['achieved']['value'], 6)} {e(en['achieved']['unit'])}</td><td class=m>from Form I</td></tr>"
              f"<tr><td class=k>Production</td><td class=n>{dp(en['production']['quantity'], 1)} {e(en['production']['unit'])}</td><td class=m></td></tr>"
              f"<tr><td class=k>Result: target 2% below actual</td><td class='n bad'>{dp(en['entitlement_tco2e_equivalent'], 6)} tCO2e shortfall</td><td class=m>the company must buy certificates</td></tr>"
              f"<tr><td class=k>Result: target 2% above actual</td><td class='n ok'>+{dp(above['entitlement']['entitlement_tco2e_equivalent'], 6)} tCO2e surplus</td><td class=m>the company earns certificates</td></tr>")

    return f"""<h1>CCTS submission pack</h1>
<div class=sub>What a company submits under India's Carbon Credit Trading Scheme, and a sample of how CarbonX drafts it.</div>
<div class=sample><b>SAMPLE.</b> {e(tag)} The layout follows BEE's Form I (Annexure V) and Form A (Annexure VI) in their order, but it is a worksheet, not BEE's form. Page numbers refer to the BEE procedure file read for this project (45 pages, no version label).</div>

<h2>1. What a company submits, and who does what</h2>
<table><tr><th>Document</th><th>Who</th><th>When</th><th>In CarbonX</th></tr>{sub_rows}</table>
<div class=box><b>The company's part is Forms I, A and D and the monitoring plan.</b> The accredited verifier issues Forms B and C. CarbonX supports both sides with traceable figures, but it is a decision-support tool: it is not accredited and gives no assurance opinion.</div>

<h2>2. Evidence the company keeps ready (and how CarbonX records it)</h2>
<ul>
<li><b>Electricity bills and invoices</b> for each month, stored with a SHA-256 fingerprint so any later change shows.</li>
<li><b>Meter calibration certificates</b>, stored with the meter; a meter's stated uncertainty is accepted only with its certificate.</li>
<li><b>Production records</b> per product and period, with a declared conversion into the equivalent product where a plant makes several.</li>
<li><b>Fuel records</b> with calorific value (NCV) and oxidation factor, and the emission factor applied from BEE's fuel table.</li>
<li><b>Grid factor and its version:</b> CEA's published factor, with the exact version, sheet and cell used.</li>
<li><b>The gate-to-gate boundary:</b> for each activity, whether it is inside the notified unit, and why.</li>
</ul>

<div class=pb></div>
<h1>Form I worksheet (section 5.1): annual energy and emissions</h1>
<div class=sub>{e(org)} &middot; {e(B['fy'])} &middot; report #{e(B['report_id'])} ({e(B['policy'])})</div>
<div class=sample><b>SAMPLE.</b> {e(tag)}</div>
<table><tr><th>Row</th><th>Value</th><th>Note</th></tr>{form_i_rows}</table>
<p class=note><b>Not provided by CarbonX:</b> {not_provided}. Form I also has sections for thermal power stations (5.2) and refineries (5.3), which are not covered.</p>
<div class=box>Only activities tagged <b>inside</b> the gate-to-gate boundary are counted, and an untagged line makes the figures incomplete rather than assumed. Each figure is recomputed exactly from the inputs the saved report pinned, and rounded once when printed.</div>

<div class=pb></div>
<h1>Form A worksheet: performance assessment</h1>
<div class=sub>{e(org)} &middot; {e(B['fy'])} &middot; sample target: 2% below actual</div>
<div class=sample><b>SAMPLE.</b> {e(tag)}</div>
<table><tr><th>Field</th><th>Value</th><th>Note</th></tr>{form_a_rows}</table>
<h2>Credits earned or owed</h2>
<p><b>credits = (official target - actual intensity) &times; production</b> (BEE pp. 4 and 22)</p>
<table><tr><th>Item</th><th>Value</th><th>Note</th></tr>{credit}</table>
<p class=note>A target that was not read from a notification is marked <b>assumed</b> and the result says not to rely on it. The two sample targets are invented for this page; no real target is loaded in CarbonX. Verification (Form B) and the certificate count are not produced here.</p>

<h2>Before a company files</h2>
<ul>
<li>Replace the sample with its own records; load its notified target and baseline from the gazette, citing the page.</li>
<li>Mark every activity inside or outside the gate, with the reason.</li>
<li>Fill the entity fields, reduction measures, undertaking, signature and seal itself.</li>
<li>Give the accredited agency the evidence pack; Forms B and C are theirs to issue.</li>
</ul>"""


def main() -> None:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.set_content(f"<!doctype html><meta charset=utf-8><style>{CSS}</style>{page()}")
        pg.pdf(path=str(OUT), format="A4", print_background=True, display_header_footer=True, header_template="<span></span>",
               footer_template="<div style='font:7.5pt sans-serif;width:100%;text-align:center;color:#a00'>SAMPLE: synthetic plant, fictional targets. Not a filing. &mdash; page <span class='pageNumber'></span> of <span class='totalPages'></span></div>",
               margin={"top": "13mm", "bottom": "16mm", "left": "14mm", "right": "14mm"})
        b.close()
    print("wrote", OUT)


if __name__ == "__main__":
    main()
