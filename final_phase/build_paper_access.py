"""The paper in IEEE Access layout, from paper/main.tex (the words, numbers, tables and figures are main.tex's).

    python final_phase/build_paper_access.py
      -> final_phase/out/CarbonX_paper_IEEE_Access_draft.pdf         (Chromium rendering in an IEEE Access look; not LaTeX output)
      -> final_phase/out/CarbonX_paper_IEEE_Access_overleaf.zip      (main.tex for the ieeeaccess class, plus numbers, tables, figs)

The Access class (ieeeaccess.cls) comes with IEEE's template on Overleaf. This script cannot compile it here, so the first
compile may need small fixes; the zip's README says how to use it.
"""
import html
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import paper_preview as pp

OUT = ROOT / "final_phase" / "out"
tex = (ROOT / "paper" / "main.tex").read_text(encoding="utf-8")
TITLE = re.search(r"\\title\{(.*)\}", tex)[1]

ACCESS_CSS = """
@page { size: Letter; margin: 0.7in 0.6in 0.8in; }
body { font: 9.2pt/1.13 'Times New Roman', Times, serif; margin: 0; text-align: justify; hyphens: auto; }
.top { font: 7.5pt Arial, sans-serif; color: #1a4f8b; border-bottom: 2px solid #1a4f8b; padding-bottom: 3px; margin-bottom: 14px; display: flex; justify-content: space-between; }
.head { column-span: all; margin-bottom: 8px; }
h1 { font: bold 22pt/1.12 Arial, Helvetica, sans-serif; margin: 6px 0 10px; text-align: left; }
.authors { font: 10.5pt Arial, sans-serif; text-align: left; }
.authors .n { font-weight: bold; text-transform: uppercase; letter-spacing: .2px; }
.aff { font: italic 9pt 'Times New Roman', serif; margin-top: 4px; text-align: left; }
.corr { font-size: 8pt; margin-top: 4px; text-align: left; }
.cols { column-count: 2; column-gap: 0.25in; }
.abstract { column-span: all; border-top: 1px solid #000; border-bottom: 1px solid #000; padding: 6px 0; margin: 8px 0 10px; font-size: 9pt; }
.abstract b { font-family: Arial, sans-serif; }
h2 { font: bold 9.4pt Arial, Helvetica, sans-serif; text-align: center; text-transform: uppercase; margin: 10px 0 3px; }
h3 { font: bold italic 9.4pt 'Times New Roman', serif; margin: 6px 0 2px; }
p { margin: 0 0 4px; }
figure, .tbl { margin: 6px 0; break-inside: avoid; text-align: center; }
figure img { width: 90%; }
figcaption, .tcap { font-size: 8pt; text-align: justify; margin-top: 2px; }
.tcap { text-align: center; margin-bottom: 3px; text-transform: uppercase; }
table { border-collapse: collapse; width: 100%; font-size: 7.6pt; margin: 0 auto; }
th, td { padding: 1px 3px; text-align: right; border-top: 1px solid #000; }
td:first-child, th:first-child { text-align: left; }
tr:first-child th { border-top: 2px solid #000; border-bottom: 1px solid #000; }
tr:last-child td { border-bottom: 2px solid #000; }
.eq { display: flex; justify-content: space-between; align-items: center; margin: 4px 0; }
code { font: 8pt 'Cascadia Mono', Consolas, monospace; }
.v { color: #c00; font-weight: bold; }
ul { margin: 0 0 4px 14px; padding: 0; } li { margin: 0; }
.refs { font-size: 7.5pt; line-height: 1.08; } .refs p { margin: 0 0 1px 14px; text-indent: -14px; overflow-wrap: anywhere; } .refs code { overflow-wrap: anywhere; }
h2, h3 { break-after: avoid; }
"""


def pdf() -> Path:
    pp.CSS = ACCESS_CSS
    page = pp.build()
    names = re.search(r"\\IEEEauthorblockN\{([^}]*)\}", tex)[1]
    plain = re.sub(r",? and ", ", ", names)
    affil = re.search(r"\\IEEEauthorblockA\{([^\\]*)\\\\", tex)[1].strip()
    emails = re.sub(r"^\\texttt\{(.*)\}$", r"\1", re.search(r"\\newcommand\{\\authoremails\}\{(.*)\}\s*\n", tex)[1]).replace("\\{", "{").replace("\\}", "}")
    head = (f"<div class=top><span>Date of publication xxxx 00, 0000, date of current version xxxx 00, 0000.</span>"
            f"<span>Digital Object Identifier 10.1109/ACCESS.2026.DOI</span></div>"
            f"<div class=head><h1>{html.escape(TITLE)}</h1><div class=authors><span class=n>{html.escape(plain)}</span></div>"
            f"<div class=aff>{html.escape(affil)} ({html.escape(emails)})</div>"
            f"<div class=corr>Corresponding author: Shreyas Kale (e-mail: shreyaskale.cd24@rvce.edu.in).</div></div>")
    # swap the preview's head for the Access head, and put the abstract and index terms in a full-width ruled block
    body = page.split("<div class=cols>", 1)[1]
    abstract = re.search(r"<p class=abs><i>Abstract</i>&mdash;(.*?)</p><p class=kw><i>Index Terms</i>&mdash;(.*?)</p>", body, re.DOTALL)
    rest = body[abstract.end():]
    absblock = (f"<div class=abstract><b>ABSTRACT</b> {abstract[1]}<br><b>INDEX TERMS</b> {abstract[2]}</div>")
    doc = f"<!doctype html><meta charset=utf-8><style>{ACCESS_CSS}</style>{head}{absblock}<div class=cols>{rest}"
    from playwright.sync_api import sync_playwright
    target = OUT / "CarbonX_paper_IEEE_Access_draft.pdf"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.set_content(doc)
        pg.pdf(path=str(target), format="Letter", print_background=True, margin={"top": "0.7in", "bottom": "0.8in", "left": "0.6in", "right": "0.6in"},
               display_header_footer=True, header_template="<span></span>",
               footer_template="<div style='font:7.5pt Arial,sans-serif;width:100%;padding:0 0.6in;display:flex;justify-content:space-between;color:#1a4f8b'>"
                               "<span>VOLUME 14, 2026</span><span class='pageNumber'></span></div>")
        b.close()
    return target


def latex() -> Path:
    t = tex
    t = t.replace("\\documentclass[conference]{IEEEtran}\n\\IEEEoverridecommandlockouts\n", "\\documentclass{ieeeaccess}\n")
    t = t.replace("% IEEE conference paper.", "% IEEE Access version (ieeeaccess class). Derived from main.tex by final_phase/build_paper_access.py.\n% IEEE conference paper.")
    names = re.search(r"\\IEEEauthorblockN\{([^}]*)\}", t)[1]
    people = [n.strip() for n in re.split(r",\s*(?:and\s+)?|\s+and\s+", names) if n.strip()]
    authors = ", ".join(f"\\uppercase{{{n}}}" for n in people[:-1]) + f", and \\uppercase{{{people[-1]}}}"
    title = re.search(r"\\title\{(.*)\}", t)[1]
    front_old = t[t.index("\\title{"):t.index("\\begin{abstract}")]
    front_new = ("\\history{Date of publication xxxx 00, 0000, date of current version xxxx 00, 0000.}\n"
                 "\\doi{10.1109/ACCESS.2026.DOI}\n\n"
                 f"\\title{{{title}}}\n"
                 f"\\author{{{authors}}}\n"
                 "\\address{RV College of Engineering, Bengaluru, India (e-mail: \\authoremails{})}\n"
                 "\\markboth{Bhandari \\headeretal: One Rule, Several Numbers}{Bhandari \\headeretal: One Rule, Several Numbers}\n"
                 "\\corresp{Corresponding author: Shreyas Kale (e-mail: shreyaskale.cd24@rvce.edu.in).}\n\n")
    t = t.replace(front_old, front_new)
    t = t.replace("\\begin{IEEEkeywords}", "\\begin{keywords}").replace("\\end{IEEEkeywords}", "\\end{keywords}\n\n\\titlepgskip=-15pt\n\\maketitle")
    t = t.replace("\\end{thebibliography}", "\\end{thebibliography}\n\n\\EOD")
    folder = OUT / "paper_access"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "main.tex").write_text(t, encoding="utf-8")
    z = OUT / "CarbonX_paper_IEEE_Access_overleaf.zip"
    readme = ("IEEE Access version of the paper.\n\n"
              "1. On Overleaf, open the IEEE Access template (search 'IEEE Access' in Templates) and create a project from it.\n"
              "2. Upload numbers.tex, the tables/ folder and the figs/ folder from this zip into that project.\n"
              "3. Replace the project's main.tex with the main.tex in this zip. Keep the template's ieeeaccess.cls and logo files.\n"
              "4. Compile with pdfLaTeX. If the class reports a missing command, compare with the template's own sample file.\n\n"
              "Nothing here has been compiled by the author's tools. All numbers come from numbers.tex, written by scripts/paper_build.py.\n")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(folder / "main.tex", "main.tex")
        zf.write(ROOT / "paper" / "numbers.tex", "numbers.tex")
        for sub in ("tables", "figs"):
            for f in sorted((ROOT / "paper" / sub).iterdir()):
                zf.write(f, f"{sub}/{f.name}")
        zf.writestr("README.txt", readme)
    return z


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    print(pdf())
    print(latex())
