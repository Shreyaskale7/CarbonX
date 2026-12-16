"""Word fills the contents table's page numbers and writes the PDF copy of the report. Run after build_report.py."""
import os
import re

import win32com.client

src = os.path.abspath("final_phase/out/CarbonX_EL_Final_Report.docx")
app = win32com.client.Dispatch("Word.Application")
app.Visible = False
d = app.Documents.Open(src)
try:
    d.Repaginate()
    pages = {}
    for para in d.Paragraphs:
        if para.Style.NameLocal == "Heading 1":
            m = re.match(r"\d+\.\s*(.*)", para.Range.Text.strip())
            name = (m.group(1) if m else para.Range.Text.strip()).strip()
            pages[name] = para.Range.Information(3)
    tbl = d.Tables(4)   # the cover has 3 tables
    for r in range(2, tbl.Rows.Count + 1):
        topic = re.sub(r"[\r\x07]", "", tbl.Cell(r, 2).Range.Text).strip()
        tbl.Cell(r, 3).Range.Text = str(pages.get(topic, "?"))
    figs = {}
    for para in d.Paragraphs:
        m = re.match("Figure (\\d+) \u2013", para.Range.Text)
        if m:
            figs[m.group(1)] = para.Range.Information(3)
    lof = d.Tables(5)
    for r in range(2, lof.Rows.Count + 1):
        n = re.sub(r"[\r\x07]", "", lof.Cell(r, 1).Range.Text).strip()
        lof.Cell(r, 3).Range.Text = str(figs.get(n, "?"))
    d.Save()
    d.ExportAsFixedFormat(src.replace(".docx", ".pdf"), 17)
    print("pages", d.ComputeStatistics(2), pages)
finally:
    d.Close(False)   # only this document; the Word window is left to the user if they have others open
    if app.Documents.Count == 0:
        app.Quit()
