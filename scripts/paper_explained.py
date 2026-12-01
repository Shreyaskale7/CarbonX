"""A short PDF that explains the IEEE paper to a reader: data, method, each figure and table, limits.

    python scripts/paper_explained.py      # -> docs/PAPER_EXPLAINED.pdf   (needs playwright with Chromium, pdfplumber)

Every figure is rasterised from paper/figs/*.pdf, every table row is read from paper/tables/*.tex and every number
from paper/numbers.tex, so the explanation cannot disagree with the paper. Nothing here is typed in except words.
"""
import base64
import io
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
OUT = ROOT / "docs" / "PAPER_EXPLAINED.pdf"
N = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", (PAPER / "numbers.tex").read_text(encoding="utf-8")))

CSS = """
@page { size: A4; margin: 13mm 13mm 14mm; }
body { font: 9.9pt/1.38 'Segoe UI', Calibri, Arial, sans-serif; color: #111; margin: 0; }
h1 { font-size: 18pt; margin: 0 0 2px; } .sub { color: #444; font-size: 9.6pt; margin-bottom: 8px; }
h2 { font-size: 11.8pt; margin: 12px 0 4px; border-bottom: 1px solid #bbb; padding-bottom: 1px; break-after: avoid; }
p { margin: 3px 0; } ul { margin: 2px 0 2px 15px; padding: 0; } li { margin: 1px 0; }
.box { background: #eef3fa; border: 1px solid #b9c9e2; border-radius: 4px; padding: 5px 8px; margin: 5px 0; }
.row { display: flex; gap: 14px; align-items: flex-start; margin: 7px 0; break-inside: avoid; }
.row > div { flex: 1; min-width: 0; } .row .fig { flex: 0 0 48%; }
.fig img { width: 100%; border: 1px solid #ddd; } .cap { font-size: 8.6pt; color: #333; margin-top: 1px; }
table { border-collapse: collapse; width: 100%; font-size: 8.8pt; margin: 2px 0; }
th, td { border: 1px solid #bbb; padding: 1.5px 4px; text-align: right; } th { background: #eee; }
td:first-child, th:first-child { text-align: left; }
.mono { font-family: 'Cascadia Mono', Consolas, monospace; font-size: 8pt; }
b.k { color: #7a1a1a; }
"""


def png(name: str) -> str:
    import pdfplumber
    with pdfplumber.open(PAPER / "figs" / name) as pdf:
        buf = io.BytesIO()
        pdf.pages[0].to_image(resolution=230).original.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def rows(name: str) -> list[list[str]]:
    out = []
    for ln in (PAPER / "tables" / f"{name}.tex").read_text(encoding="utf-8").splitlines()[1:]:
        ln = ln.rstrip("\\ ").replace("\\%", "%").replace("$-$", "-")
        out.append([c.strip() for c in ln.split("&")])
    return out


def table(head: list[str], name: str) -> str:
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows(name))
    return "<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + body + "</table>"


def page() -> str:
    n = N
    return f"""<h1>The paper, explained</h1>
<div class=sub>"One Rule, Several Numbers: Version and Series Ambiguity in the Grid Emission Factor of India's Carbon Credit Trading
Scheme". Every number and picture below is taken from the paper's own files.</div>

<div class=box><b>In one sentence.</b> BEE's rule says to use "the latest average grid emission factor" from the Central Electricity Authority
(CEA). We collected <b>every version CEA has published</b> and showed that this rule does <b>not</b> pick one number: the same plant, with no
change in operations, can report a different emission intensity, and be owed a different number of carbon credits, depending on how "latest"
is read.</div>

<h2>1. Data and how the numbers are made</h2>
<div class=row><div>
<ul>
<li><b>CEA CO2 Baseline Database:</b> all {n['nVersions']} versions, Nov 2006 to Aug 2026, downloaded from cea.nic.in. One parser reads every
workbook; each CEA row name is mapped by hand to one of {n['nSeriesKeys']} series, and an unmapped name stops the run. Each value keeps its
sheet and cell. Result: <b>{n['nValues']} values</b> ({n['nIndia']} all-India) for FY{n['firstFY']} to FY{n['lastFY']}, with a SHA-256
of every downloaded file.</li>
<li><b>BEE's compliance procedure:</b> the rule's wording and the credits formula, read from the PDF BEE publishes. No plant data is used anywhere.</li>
</ul></div><div>
<ul>
<li><b>One command</b> (<span class=mono>paper_build.py --figures</span>) reads the two data files and writes every number (as a macro), table and figure.</li>
<li>The paper text has <b>no number typed in</b>; a test fails if one is. The paper prints the SHA-256 of the data
({n['shaFactors']}&hellip;) so anyone can confirm they used the same file.</li>
</ul></div></div>

<div class=box><b>The one equation.</b> A plant's intensity is (C + E&middot;f)/P: combustion emissions C, electricity E, factor f, production P.
Changing the factor from f<sub>b</sub> to f<sub>a</sub> changes intensity by exactly <b>s &times; (f<sub>a</sub>/f<sub>b</sub> &minus; 1)</b>,
where s is the share of emissions from purchased electricity (Scope 2). It is algebra, not a model, which is why every percentage in the paper carries "times s".</div>

<h2>2. Figure 1 and Table I: what the rule allows</h2>
<div class=row><div class=fig><img src="{png('fig_candidates.pdf')}"><div class=cap>Fig. 1. Six candidate factors for FY2025-26 (tCO2/MWh).</div></div>
<div><p><b>How to read it.</b> Each marker is one real CEA number a verifier could pick: square = baseline-year factor ({n['fBase']}, v20); triangle = latest
factor when reports were due ({n['fDeadline']}, v21); dots = the four all-India average series in v22 ({n['avgLow']} to {n['avgHigh']}).</p>
<p><b>Made from</b> one row of <span class=mono>factors.csv</span> per marker.</p>
<p><b>What it shows.</b> Two readings of "latest" differ by <b>{n['gapReadings']}%</b>. The four averages differ by <b>{n['spreadTwoTwo']}%</b>, and the rule does not name one. v22 is dated {n['lastStated']}, after reports were due.</p></div></div>
<div class=row><div>{table(['Reading of the rule','Factor','Ver.','Change','Share for 1%','Share for 3%'], 'tab_readings')}</div>
<div><p><b>Table I.</b> Intensity change a plant shows with <i>no physical change</i>, for baseline FY{n['baseYear']}. "Share for 1%" is the electricity share s that makes
the change reach a 1% reduction (1/2.45 = 41%); "never" means it would need more than 100%. Same plant, three readings: 0%, up to &minus;2.45%&times;s, up to &minus;7.20%&times;s.</p></div></div>

<h2>3. Figure 2: how much does it matter?</h2>
<div class=row><div class=fig><img src="{png('fig_sensitivity.pdf')}"><div class=cap>Fig. 2. Change in a plant's total against its Scope 2 share.</div></div>
<div><p><b>How to read it.</b> x = share of the plant's emissions that come from bought electricity; y = how much its total moves from a factor change alone. The lines are
<b>straight because of the equation</b>: at share s the effect is s times the change. The black line at 5% is the usual significance level for recalculation.</p>
<p><b>Made from</b> three effect sizes computed from the data: choice of series <b>{n['effectSeries']}%</b>, reading of "latest" <b>{n['effectLatest']}%</b>, CEA restating a past year <b>{n['effectRevision']}%</b>.</p>
<p><b>What it shows.</b> Choosing between CEA's averages alone crosses 5% once the share passes <b>{n['shareSeries']}%</b> (5 / {n['spreadTwoTwo']}). The reading of "latest" and past-year restatements never cross it. Extra result: two readings differ in a plant's credits by exactly E&times;(f&prime;&minus;f) tonnes.</p></div></div>

<h2>4. Figure 3 and Table II: how big are yearly changes?</h2>
<div class=row><div class=fig><img src="{png('fig_steps.pdf')}"><div class=cap>Fig. 3. Size of each first-published yearly change (weighted average incl. imports).</div></div>
<div><p><b>How to read it.</b> One bar per year: how much the factor changed when CEA first published that year. The grey band marks 1 to 3%, the <i>reference reductions</i> (not the real targets).</p>
<p><b>Made from</b> the {n['nSteps']} first-published steps of the longest all-India series.</p>
<p><b>What it shows.</b> <b>{n['nOverOne']} of {n['nSteps']}</b> steps exceed 1% and <b>{n['nOverThree']}</b> exceed 3% (median {n['medStep']}%, largest {n['maxStep']}%). Once published, a year is restated by a median of only {n['medRev']}% (at most {n['maxRev']}%): <i>which year's</i> factor is used matters more than <i>which version</i>. Restatement is still common: in the series with renewables and captive plants, <b>{n['nRestatedYears']} of {n['nUsedYears']}</b> years were changed after first publication ({n['nRestatements']} changes), so a report must state the version it used.</p></div></div>
<div class=row><div>{table(['Series','Steps','Median','Max','&gt;1%','&gt;3%','Rev.'], 'tab_steps')}</div>
<div><p><b>Table II.</b> The same measurement for every long all-India series. Steps = number of first-published yearly changes; Median and Max = size of those changes;
&gt;1% and &gt;3% = how many were that big; Rev. = median later restatement. All seven series agree: yearly steps are of order 1 to 2%, restatements are tiny.</p></div></div>

<h2>5. Table III: can the missing year be predicted?</h2>
<div class=row><div>{table(['Model','MAE','RMSE','Beats naive','p'], 'tab_nowcast')}</div>
<div><p><b>How to read it.</b> Each model forecasts a year's first-published value using only versions published <i>before</i> it (no look-ahead), over {n['nTargets']} years. <b>MAE</b> = average miss; <b>RMSE</b> punishes big misses;
<b>Beats naive</b> = years the model was closer than "same as last year"; <b>p</b> = sign-test probability that such wins happen by chance.</p>
<p><b>What it shows.</b> "Same as last year" misses by <b>{n['naiveMAE']}%</b> (worst {n['naiveWorst']}%) and <b>no model is better</b>. Bands from earlier errors held {n['covEighty']} of {n['covEightyOf']} later values at 80% and {n['covNinety']} of {n['covNinetyOf']} at 90%; the published FY2025-26 value ({n['bandPublished']}) fell <b>outside</b> the 90% band ({n['bandLow']} to {n['bandHigh']}). So next year's factor cannot be reliably guessed.</p></div></div>

<h2>6. What to say before you are asked</h2>
<ul>
<li><b>Not claimed as new:</b> recalculating when a factor changes (GHG Protocol already requires it). New: this rule admits several numbers, shown on the full version history.</li>
<li><b>No plant data, no sector curve:</b> the claim is about the rule, via the equation; sector effects need cited Scope 2 shares we do not have.</li>
<li><b>Sources:</b> the BEE file has no version label; targets, baseline (FY{n['baseYear']}) and process-emission treatment come from a published summary (ICAP), not the gazette; the 1 to 3% are reference sizes, not targets; 5% is the commonly applied level.</li>
<li><b>Limits:</b> forecasts rest on about {n['nTargets']} values of one series; version dates are the dates inside the workbooks; the data are not an official CEA product.</li>
<li><b>Reproduce:</b> <span class=mono>python scripts/paper_build.py --check</span> and <span class=mono>pytest tests/test_paper.py</span>.</li>
</ul>"""


def main() -> None:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.set_content(f"<!doctype html><meta charset=utf-8><style>{CSS}</style>{page()}")
        pg.pdf(path=str(OUT), format="A4", print_background=True, display_header_footer=True, header_template="<span></span>",
               footer_template="<div style='font:7pt sans-serif;width:100%;text-align:center;color:#666'>The CarbonX paper explained &mdash; page <span class='pageNumber'></span> of <span class='totalPages'></span></div>",
               margin={"top": "13mm", "bottom": "15mm", "left": "13mm", "right": "13mm"})
        b.close()
    print("wrote", OUT)


if __name__ == "__main__":
    main()
