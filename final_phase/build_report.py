"""Final-phase report in the college's report layout.

    python final_phase/build_report.py   ->  final_phase/out/CarbonX_EL_Final_Report.docx   (then fill_toc.py adds page numbers, makes the PDF)

Section order follows the college's Phase-1 report: Introduction, Problem Definition, Objectives, Methodology,
Planning and Implementation, Results and Discussion, Prototype, Conclusion, References. Counts are read from the repository.
"""
import pathlib
import re
import subprocess

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "final_phase" / "assets"
FIG = ASSETS / "report"
OUT = ROOT / "final_phase" / "out"
FONT = "Bookman Old Style"


def sh(*a: str) -> str:
    return subprocess.run(a, cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip()


COMMITS = sh("git", "rev-list", "--count", "HEAD")
TEST_FILES = len(list((ROOT / "tests").glob("test_*.py")))
MIGRATIONS = len([p for p in (ROOT / "db" / "migrations").rglob("*.py") if p.name[:1].isdigit()])
LOC = sum(len(p.read_text(encoding="utf-8", errors="ignore").splitlines()) for p in (ROOT / "src").rglob("*.py"))

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Pt(36)
sec.top_margin, sec.bottom_margin = Pt(42.5), Pt(38)
sec.header_distance, sec.footer_distance = Pt(17), Pt(15)


def style_font(st, size, bold=False, before=0, after=6, line=1.0, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    rf = st.element.get_or_add_rPr().get_or_add_rFonts()
    for k in list(rf.attrib):
        del rf.attrib[k]                      # theme fonts would otherwise override the name (headings came out in Calibri)
    for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(k), FONT)
    st.font.size = Pt(size)
    st.font.bold = bold
    st.font.italic = False
    st.font.color.rgb = RGBColor(0, 0, 0)
    f = st.paragraph_format
    f.space_before, f.space_after, f.line_spacing, f.alignment = Pt(before), Pt(after), line, align


style_font(doc.styles["Normal"], 11, after=6, line=1.1)
style_font(doc.styles["Heading 1"], 15, True, 6, 6)
style_font(doc.styles["Heading 2"], 13, True, 8, 4)
style_font(doc.styles["Heading 3"], 11, True, 7, 3.5)
for name in ("Heading 1", "Heading 2", "Heading 3"):
    doc.styles[name].paragraph_format.keep_with_next = True
for name in ("List Bullet", "List Number"):
    style_font(doc.styles[name], 11, after=3, line=1.08)
    f = doc.styles[name].paragraph_format
    f.left_indent, f.first_line_indent = Pt(28), Pt(-14)


def para(text="", bold=False, italic=False, size=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY, style=None):
    p = doc.add_paragraph(style=style)
    p.alignment = align
    if text:
        r = p.add_run(text)
        r.bold, r.italic = bold, italic
        if size:
            r.font.size = Pt(size)
    return p


def rich(parts, style=None):
    """parts: list of (text, bold) pairs"""
    p = doc.add_paragraph(style=style)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for t, b in parts:
        p.add_run(t).bold = b
    return p


def bullets(items, style="List Bullet"):
    for it in items:
        if isinstance(it, tuple):
            rich([(it[0] + " ", True), (it[1], False)], style=style)
        else:
            para(it, style=style)


def h1(t):
    h = doc.add_heading(t, 1)
    h.paragraph_format.page_break_before = t.startswith("1.")
    if not t.startswith("1."):
        h.paragraph_format.space_before = Pt(16)
    return h


def h2(t):
    t = re.sub(r"^(\d+\.\d+) +", r"\1  ", t)
    return doc.add_heading(t, 3 if t.startswith("4.") else 2)   # the reference sets chapter 4's sub-sections at 11pt bold


def h3(t):
    return doc.add_heading(t, 3)


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def table(rows, widths=None, header=True, size=10, align_center=False):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = i < len(rows) - 1
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if align_center else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(val))
            r.font.size = Pt(size)
            if header and i == 0:
                r.bold = True
                shade(c, "D9E1EC")
            if widths:
                c.width = Cm(widths[j])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


fig_n = [0]


def figure(name, width_cm, caption):
    p = para(align=WD_ALIGN_PARAGRAPH.CENTER)
    p.paragraph_format.space_before, p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(7), Pt(2), 1.0
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(name), width=Cm(width_cm))
    fig_n[0] += 1
    c = para(f"Figure {fig_n[0]} \u2013 {caption}", italic=True, size=9, align=WD_ALIGN_PARAGRAPH.CENTER)
    c.paragraph_format.space_after, c.paragraph_format.line_spacing = Pt(5), 1.0
    return c


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------- cover
def cover(text, size, bold=True, before=2, after=2, italic=False):
    p = para(text, bold, italic, size, WD_ALIGN_PARAGRAPH.CENTER)
    f = p.paragraph_format
    f.space_before, f.space_after, f.line_spacing = Pt(before), Pt(after), 1.0
    return p


p = cover("", 11, before=0)
p.add_run().add_picture(str(ASSETS / "rvce_logo.png"), width=Cm(2.6))
cover("RV COLLEGE OF ENGINEERING", 18, before=1, after=1)
cover("Bengaluru \u2013 560 059", 12, before=0, after=4.5)
cover("REPORT ON", 18, after=1)
cover("EXPERIENTIAL LEARNING", 16, after=1)
cover("ACY 2026\u201327", 12, after=4.5)
cover("CLUSTER", 16)
cover("Computer Science", 16, bold=False, italic=True, after=4.5)
cover("Title of the Project", 16)
cover("CarbonX", 20, after=0.6)
cover("Traceable, Reproducible Carbon Accounting under Emission Factor Revision", 12, after=5)
cover("Students Group", 16, before=1.5, after=4)
table([["SL. No.", "USN", "Name", "Prog."],
       ["1", "1RV24CS293", "SUSHMA BHANDARI", "CS"],
       ["2", "1RV24CS106", "ISHITA RAWAL", "CS"],
       ["3", "1RV24CI142", "YASH BHALOTIA", "CI"],
       ["4", "1RV24CD049", "SHREYAS KALE", "CD"]], [2, 4.5, 9, 2], size=11, align_center=True)
cover("Project Evaluators", 16, before=0, after=3.5)
table([["SL. No.", "Name of the Evaluators (Enter the Names in Capitals)"], ["1", ""], ["2", ""], ["3", ""], ["4", ""], ["5", ""]], [2, 15.5], size=11, align_center=True)
table([["Dr. Harsha [Faculty Mentor]", ""], ["Name of the Faculty Mentor", "Name of the Cluster Head"]], [8.75, 8.75], header=False, size=10, align_center=True)
h = doc.add_paragraph()
h.paragraph_format.page_break_before = True
h.paragraph_format.space_after = Pt(0)

# ---------------------------------------------------------------- contents (page numbers filled in by fill_toc.py)
cover("Table of Contents", 16, before=4, after=4.5)
TOC_ROWS = ["Introduction", "Problem Definition", "Objectives", "Methodology", "Project Execution",
            "Results and Discussion", "Prototype (Software)", "Conclusion", "References"]
table([["Sr. No", "Topic", "Page No"]] + [[str(i + 1), t, ""] for i, t in enumerate(TOC_ROWS)], [2, 11, 3], size=10, align_center=False)

cover("List of Figures", 16, before=2, after=4.5)
FIG_TITLES = ["Layered architecture of CarbonX.", "A restated emission factor on the two timelines.", "Entity-relationship diagram: organisations, facilities, evidence and activity.", "Entity-relationship diagram: factors, calculations, reports and credits.", "Data flow from source document to evidence pack.", "Steps performed by the hash-chained audit trigger.", "Deterministic finite automaton for the credit life-cycle.", "Change in a plant's total emissions from a factor choice alone, by Scope 2 share. The dashed line is the 5% threshold.", "Size of the year-on-year changes in CEA's grid emission factor.", "Real reduction needed to meet a 1% target under the three readings, by Scope 2 share. Company-wide disclosures of seven firms (about 1% to 19%) are shown for scale; they are not the CCTS target basis.", "The console's 'How much it matters' view: the bar shows plant fails under every reading, the reading decides, or plant passes under every reading.", "The console's 'Every figure' view, listing each reported figure with its source.", "Home screen of the verifier's console.", "The console's plain-language starting page.", "Home page of the public bills calculator.", "Emissions per financial year, with the CEA version and source cell of each factor (synthetic example data).", "A reduction split into the part from the user's own energy use and the part from the grid factor (synthetic example data).", "How far the figure moves under a different factor version or reading.", "The console's factor-history view.", "The console's view of the drafted BEE forms."]
table([["Fig. No", "Figure", "Page No"]] + [[str(i + 1), c.split(":")[0].split(". ")[0].rstrip("."), ""] for i, c in enumerate(FIG_TITLES)], [2, 13, 2], size=10)

# ---------------------------------------------------------------- 1 introduction
h1("1. Introduction")
para("India's Carbon Credit Trading Scheme (CCTS) sets each notified plant a target for greenhouse-gas emission intensity, measured in "
     "tonnes of CO2-equivalent per unit of product, at the plant boundary and covering Scope 1 and Scope 2. A plant that beats its target "
     "earns credits; a plant that misses it must buy credits or pay a penalty. Nine sectors are notified, covering about 740 entities and "
     "more than 700 million tonnes of CO2e.")
para("Calculating an emission figure is simple arithmetic: activity data multiplied by an emission factor. The difficulty is proving the "
     "figure. To check a reported number an accredited verifier has to reconstruct which meter reading or invoice, which emission factor, "
     "which version of that factor, who entered it and what it was before any correction. In practice this evidence is spread over "
     "spreadsheets, PDFs and email.")
para("CarbonX is a research prototype that keeps that evidence together. It stores every emission factor version without overwriting, "
     "fingerprints every source document, logs every change in a tamper-evident chain, and can rebuild any past report exactly as it was "
     "filed. It also measures how much the choice among competing readings of BEE's grid-factor rule can change a compliance outcome.")
rich([("Scope of this report. ", True), (("CarbonX is decision support for accredited verifiers. It is not accredited, does not verify emissions and "
      "issues no assurance opinion. All plant data shown here are synthetic."), False)])

h2("1.1 Background")
para("The scheme moves India from an energy-efficiency regime to a carbon-intensity regime. The intensity of a plant is computed gate to gate: emissions from fuel burnt on site (Scope 1) and from electricity bought from the grid (Scope 2), divided by the quantity of product made. The nine notified sectors are aluminium, cement, chlor-alkali, fertiliser, iron and steel, pulp and paper, petrochemicals, petroleum refining and textiles. Because a figure below the target can be turned into a tradable certificate and a figure above it into a cost, a reported emission number has a direct financial value.")
para("The calculation is elementary. Electricity in MWh is multiplied by the grid emission factor in tCO2 per MWh, each fuel is multiplied by its own factor, the products are added and the total is divided by production. What makes the problem difficult is time. The Central Electricity Authority publishes a new version of its CO2 Baseline Database every year, later versions sometimes restate earlier years, meter readings are corrected after the fact, and a report filed today may be examined two years later by someone who was not present when it was made.")
h2("1.2 Scope of the Project")
para("CarbonX covers the full path from a source document to a defensible emission figure: evidence capture, activity records, factor selection, unit-checked calculation, report generation and reconstruction, materiality assessment, uncertainty, audit sampling and export. It deliberately does not trade credits, does not cover Scope 3, does not use a blockchain and does not connect to the live registry. Trading under CCTS takes place on the power exchanges, and verification is performed by a BEE-accredited agency; CarbonX supports that work and does not replace either.")
para("The project is graded under three courses, and each contributes a distinct part of the system: Database Management Systems (bitemporal ledger, constraints and triggers), Artificial Intelligence and Machine Learning (bill reading, uncertainty and sampling) and Theory of Computation (typed calculation language and credit life-cycle automaton). It addresses Sustainable Development Goal 13, Climate Action.")
h2("1.3 System at a Glance")
para("Figure 1 shows the system in four layers. The guiding rule is that a guarantee is placed in the lowest layer able to enforce it: protection of history lives in database triggers, rules about overlapping periods live in database constraints, and only presentation logic lives in the web pages. An error in the application therefore cannot silently rewrite a past record.")
figure(FIG / "architecture.png", 16.5, "Layered architecture of CarbonX.")

# ---------------------------------------------------------------- 2 problem
h1("2. Problem Definition")
para("The central problem is that the bottleneck in carbon reporting is provenance, not computation. Three concrete difficulties follow from it.")
bullets([
    ("Factors change.", ("The Central Electricity Authority (CEA) publishes a new grid emission factor database every year and sometimes corrects earlier years. "
     "A tool that overwrites old values cannot reproduce a report that was already filed.")),
    ("Evidence is scattered.", "A verifier must follow each figure back to a bill, a meter reading and a factor row. Nothing links them."),
    ("The rule leaves a gap.", ("BEE's compliance procedure names the 'latest' grid factors from the CEA database but does not say as of when 'latest' is judged. "
     "Reports for FY2025-26 were due when the newest published version covered FY2024-25.")),
])
h2("2.1 An Illustration")
para("Consider a plant whose fuel use, electricity use and production are exactly the same in FY2023-24 and in FY2025-26. Nothing physical has changed. If the verifier applies the baseline year's grid factor (0.7275 tCO2/MWh), the electricity emissions are unchanged. If the verifier applies the factor that was 'latest' when reports were due (0.7097), they appear to have fallen by 2.45%. If the verifier applies the factor published for FY2025-26 itself (0.6751), they appear to have fallen by 7.20%. The same plant, with the same operations, can therefore look as if it has made no progress, some progress or substantial progress. A system that applies one of these silently has made a regulatory decision inside its code.")
h2("2.2 Gap in Existing Practice")
para("Carbon accounting platforms exist, and evidence lineage is a standard feature of enterprise tools. The GHG Protocol already requires base-year recalculation when emission factors are updated, and SBTi uses a 5% change as its significance threshold. What we did not find in a form a student or a verifier could use directly was: a machine-readable record of how India's own grid factor has been published and restated, a tested guarantee that an old report still rebuilds identically after such revisions, and a statement of how large the effect is for a plant with a given electricity share. These three gaps define the project.")
h2("Research questions")
table([["RQ", "Question"],
       ["RQ1 Materiality", "At what Scope 2 share of total emissions does a grid-factor revision alone cross the 5% rebaselining threshold used by the GHG Protocol and SBTi?"],
       ["RQ2 Signal or noise", "Across CEA's published versions, how large are the yearly changes in the factor, and how often are they large?"],
       ["RQ3 Version ambiguity", "Which version should a verifier apply? If competing readings give different outcomes for identical physical performance, how large is the range in which the reading, not the plant, decides?"]],
      [3.5, 13.5])

# ---------------------------------------------------------------- 3 objectives
h1("3. Objectives")
para("The main objective is to produce the report BEE asks for, with proof behind every number, so that a company can claim the credits it has earned "
     "and a verifier can check them. The specific objectives are:")
bullets([
    "To build an open, machine-readable registry of India's grid emission factor history in which no value is ever overwritten.",
    "To guarantee that any report generated at a given time can be rebuilt byte for byte later, whatever factors were revised in between.",
    "To make the audit trail hold at the database layer, so it stays intact even when the application is wrong.",
    "To reject dimensionally wrong calculations before any number is produced.",
    "To measure, per Scope 2 share, how much factor revision alone moves a plant's total, and how large the pass-or-fail window left by competing readings is.",
    "To read electricity bills into structured data with honest, held-out measurements.",
    "To package a report with its evidence in a form an outsider can verify without trusting the tool.",
], style="List Number")

h2("3.1 Expected Outcomes")
table([["Objective", "Deliverable", "Acceptance test"],
       ["Factor registry", "23 versions of the CEA database in one schema", "Every value traceable to a file and a spreadsheet cell"],
       ["Reproducibility", "Report engine with AS OF rebuild", "Random sequences of edits and revisions never change an old report"],
       ["Audit trail", "Trigger-maintained hash chain", "A direct edit of a logged event is detected"],
       ["Unit safety", "Typed calculation language", "kWh x kgCO2e/litre declared as kgCO2e is refused"],
       ["Materiality and ambiguity", "Sensitivity curve and pass/fail window", "Formula agrees with trying every reading one by one"],
       ["Bill reading", "Extraction pipeline with review queue", "Held-out evaluation; no value counted before a person confirms it"],
       ["Outside checking", "Evidence pack", "A standalone script passes the pack and fails a modified copy"]], [3.6, 6.2, 7.2])
h2("3.2 Alignment with SDG 13")
para("SDG 13 calls for urgent action to combat climate change, and target 13.2 asks for climate measures to be integrated into national policies and planning. CCTS is such a measure for Indian industry. A carbon market only reduces emissions if the reductions it rewards are real, so the ability to check a claimed reduction, and to separate a plant's own improvement from a change in a published factor, is a direct contribution to that target.")

# ---------------------------------------------------------------- 4 methodology
h1("4. Methodology")
h2("4.1 Factor registry (data collection)")
para("The 23 CEA CO2 Baseline Database workbooks (2006 to 2026, 2,071 values) are parsed by one program. Each CEA row name is mapped by hand to a series, "
     "and a name with no mapping stops the run. Every value is stored with its file checksum and source cell, so any number can be traced to the sheet it came from.")
rich([("Tools used: ", True), ("Python, openpyxl, PostgreSQL 16.", False)])
h2("4.2 Bitemporal storage and factor policies")
para("Each factor has two timelines: the period it applies to, and when the database learned it. A revision adds a new row and closes the old one, "
     "so a report made earlier still reads the row it used. PostgreSQL exclusion constraints (with btree_gist) reject two current rows for the same period. "
     "Four resolution policies pick the factor for a calculation: newest available, vintage-matched, newest by the report deadline, and baseline year frozen.")
rich([("Tools used: ", True), ("PostgreSQL 16, btree_gist, Alembic migrations.", False)])
para("The two timelines are called valid time (when a fact is true in the world) and transaction time (when the database learned it). Figure 2 shows a restatement: the first published value is closed at time t2 and a new row is inserted. A report filed before t2 is rebuilt by asking for the rows current at its own filing time, so it keeps reading the old value for ever.")
figure(FIG / "bitemporal.png", 14.5, "A restated emission factor on the two timelines.")
para("The data model follows from this. Figure 3 shows what happened at the plant (organisations, facilities, evidence, activity and production) and Figure 4 shows how it is turned into a reported figure (factors, policies, calculations, reports and credits). Each calculation holds a foreign key to the exact factor row it used, which is what 'pinning' means in practice. The implemented database has 27 tables and 2 materialized views, built up through 17 versioned migrations.")
figure(FIG / "er_activity.png", 13, "Entity-relationship diagram: organisations, facilities, evidence and activity.")
figure(FIG / "er_calc.png", 13, "Entity-relationship diagram: factors, calculations, reports and credits.")
para("The flow of data through these tables has six steps, shown in Figure 5: capture the evidence, resolve the factor, calculate, generate the report, verify it by rebuilding it, and export it with its evidence.")
figure(FIG / "dfd1.png", 13.5, "Data flow from source document to evidence pack.")
h2("4.3 Calculation engine and unit checking")
para("A calculation is a short typed program in a small language with an LL(1) grammar. Units are checked first: kWh multiplied by kgCO2e/kWh gives kgCO2e and is "
     "accepted, while kWh multiplied by kgCO2e/litre is refused before any number exists. Arithmetic uses exact fractions. A soundness argument shows that a program that "
     "passes the check cannot produce a unit error. Each saved report pins the exact factor row it used.")
rich([("Tools used: ", True), ("Python 3.11+, mypy in strict mode on the units and factors packages.", False)])
h2("4.4 Evidence integrity and audit trail")
para("Every source document has a SHA-256 hash recorded at upload. Triggers reject UPDATE and DELETE on history tables and log every write, and each log entry stores the "
     "hash of the one before it, so tampering shows. This is tamper-evidence, not a blockchain. The application connects as a restricted role with no schema-change or delete rights.")
rich([("Tools used: ", True), ("PostgreSQL triggers, pgcrypto, SHA-256.", False)])
para("Figure 6 shows what happens inside the database on every write to an audited table. The trigger first takes a lock, because two concurrent transactions reading the same previous hash would otherwise split the chain into two valid-looking branches. A verification function later recomputes every hash and returns the first event that does not match.")
figure(FIG / "dfd2_audit.png", 16, "Steps performed by the hash-chained audit trigger.")
h2("4.5 Materiality and certain verdicts")
para("For RQ1, the change in a plant's total from a factor change alone is the Scope 2 share multiplied by the relative change in the factor. "
     "For RQ3 we treat each reading of BEE's rule as a possible world and ask when an outcome holds in all of them, the database notion of a certain answer "
     "(Imielinski and Lipski, 1984). Normalise baseline intensity to 1. Let s be the Scope 2 share of the target basis, d a reading's factor change against the baseline factor, "
     "t the target reduction and r the plant's real reduction, assumed uniform across fuel and electricity. The plant meets the target under that reading if and only if")
p = para("r  >=  1 - (1 - t) / (1 + s*d)", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
para("The right side rises with d, so only the smallest and largest d among the readings matter. Below the first bound the plant fails under every reading; at or above the second "
     "it passes under every reading; in between, the reading decides. The computation is exact (Python fractions) and is checked by property-based tests against brute force "
     "over the readings. We do not claim novelty for the idea, only its application here.")
rich([("Tools used: ", True), ("Python fractions, Hypothesis, a browser page whose arithmetic is tested against the Python code.", False)])
h2("4.6 Compliance worksheets and the evidence pack")
para("From a saved report the system drafts BEE's Form I, Form A and the credit entitlement: credits equal (target intensity minus achieved intensity) multiplied by production. "
     "An evidence pack bundles the report, a calculation card for every line, the worksheets, targets, boundary tags and a manifest of SHA-256 hashes into a deterministic zip. "
     "A standalone script using only the Python standard library re-checks every hash and, with an option, recomputes each line from its stated inputs.")
rich([("Tools used: ", True), ("Python standard library (zipfile, hashlib, json).", False)])
h2("4.7 Reading electricity bills (AI/ML)")
para("Digital bills are read with pdfplumber and scanned bills with RapidOCR. A rule baseline finds candidate numbers; a logistic-regression model ranks them using cues such as the number "
     "being the product of two nearby numbers. Evaluation holds out one customer, or one layout, at a time. Personal data are removed before a bill is stored. "
     "A labelled set of 50 synthetic bills from 10 utilities was added so that the next evaluation is on layouts never used in training; on that set, from one template, the rule baseline reads 0 of 50 and the model 50 of 50 (mean confidence 97.5%); it is synthetic and one template, so it says nothing about real bills. After the extraction update, the frozen test on unseen layouts 9 to 11 falls to 0% top choice because those bills are now sent to a person, and on 6 public sample bills (MSEDCL, APS, Con Edison; labels read by hand) the model was right on 1 when trained on invented bills only and 4 when also trained on our 40 real bills, a failure analysis and not an accuracy.")
rich([("Tools used: ", True), ("pdfplumber, RapidOCR, scikit-learn, NumPy, SciPy.", False)])
h2("4.8 Uncertainty, sampling and forecasting")
para("Factor uncertainty comes only from published IPCC 2006 ranges and meter certificates; where no empirical basis exists the system reports a point estimate and says so. Lines that share a factor move together, "
     "so their ranges add instead of cancelling. An audit sample is drawn in proportion to tonnes and can be re-derived from the report's hash. A nowcast of next year's factor is backtested using only "
     "versions published before each target year.")
h2("4.9 Credit life-cycle automaton (Theory of Computation)")
para("A carbon credit must not be surrendered twice, held by two organisations at once or created from nothing. These rules are modelled as a deterministic finite automaton with five states and four input symbols (Figure 7). The language it accepts is exactly: issue, followed by any number of transfers, followed by one surrender or one retirement. The two final states have no outgoing transitions, so a retired credit can never re-enter circulation. A test compares the automaton with the equivalent regular expression on all 21,845 words up to length 7.")
figure(FIG / "automaton.png", 15, "Deterministic finite automaton for the credit life-cycle.")
h2("4.10 Verification of the software")
para("Reproducibility is verified by property-based testing, not assertion: Hypothesis generates random sequences of edits, factor revisions and back-dated corrections, and after every sequence every old report must rebuild identically. "
     "The credit life-cycle is a five-state automaton whose safety properties are proved by induction and checked by machine. Continuous integration runs the full suite on PostgreSQL 16.")
rich([("Tools used: ", True), ("pytest, Hypothesis, ruff, mypy, GitHub Actions.", False)])

# ---------------------------------------------------------------- 5 planning
h1("5. Project Execution")
h2("5.1 Planning and Design")
para("The work was planned in phases, each with its own acceptance test, and the scope was fixed at the start. Items considered and cut include an order book, price discovery, "
     "multi-role access control, Scope 3, a blockchain, an LLM chatbot and a mobile app. Adding anything to the build list needs the whole team's written agreement; the items added later "
     "(compliance worksheets, evidence pack, restatement log, CSV import and controls map) are recorded as not yet signed in docs/SCOPE_PROPOSAL.md.")
table([["Period", "Work"],
       ["26 Sep", "Database schema, factor registry, unit-checked calculation, first end-to-end slice"],
       ["4 to 13 Oct", "Reproducibility test (10,000 random sequences), credit rules in the database, uncertainty, audit sampling, forecast backtest"],
       ["21 to 22 Oct", "Proofs also checked by machine; automated tests on PostgreSQL 16 pass"],
       ["24 to 27 Oct", "Dataset article and research paper drafted; every number generated from the data"],
       ["31 Oct to 5 Nov", "Real electricity bills arrive; bill-reading and redaction pipeline built"],
       ["9 to 13 Nov", "CEA permission requested; BEE worksheets; plain-language console; paper finalised"],
       ["14 Nov to 2 Dec", "Evidence pack, restatement log, CSV import, controls map, certain verdicts, company-share research, 50-bill labelled set"],
       ["Dec", "Final report, poster and presentation for SUSTAIN-A-THON 2026"]], [3.5, 13.5])
h2("5.2 Implementation")
para(f"The repository holds {COMMITS} commits, about {LOC:,} lines of Python under src/, {TEST_FILES} test files and a set of database migrations. "
     "One package exists per component:")
table([["Package", "What it does"],
       ["factors", "Bitemporal registry and the four resolution policies"],
       ["units, engine", "Typed calculation language, exact calculation, report generation and rebuild"],
       ["evidence, audit", "Document hashing, hash-chained change log, anchoring"],
       ["materiality, forecast", "5% threshold assessment, nowcast backtest"],
       ["compliance", "Form I, Form A, entitlement, boundary tags, certain verdicts, evidence pack"],
       ["ingest", "CEA workbook parser, restatement log, activity CSV import"],
       ["extraction", "Bill reading, redaction, review and synthetic bills"],
       ["uncertainty, sampling", "Correlated ranges, risk-weighted audit sample"],
       ["lifecycle", "Credit automaton and its safety properties"],
       ["api", "FastAPI service and the verifier's pages"]], [4, 13])

h2("5.3 Tools and Technologies")
table([["Layer", "Tools", "Used for"],
       ["Database", "PostgreSQL 16, btree_gist, pgcrypto", "Bitemporal tables, exclusion constraints, triggers, hashing"],
       ["Backend", "Python 3.11, FastAPI, SQLAlchemy 2.0, Pydantic v2", "REST API, calculation engine, report generation"],
       ["Schema changes", "Alembic", "Versioned, repeatable migrations"],
       ["AI/ML", "pdfplumber, RapidOCR, scikit-learn, NumPy, SciPy", "Reading bills, ranking candidate values, calibration"],
       ["Frontend", "HTML, CSS, JavaScript", "Verifier's console and public bills calculator"],
       ["Testing", "pytest, Hypothesis, ruff, mypy", "Unit and property-based tests, linting, type checking"],
       ["Delivery", "Git, GitHub Actions, GitHub Pages, Docker Compose", "Version control, continuous integration, hosting"]], [2.9, 6.4, 7.7])
h2("5.4 Challenges Faced and How They Were Handled")
bullets([
    ("Irregular source files.", "CEA's workbooks changed layout and row names over twenty years. The parser maps every row name by hand and stops on any name it does not recognise, so nothing is silently misread."),
    ("A race condition.", "Property-based testing found that two transactions could be assigned transaction times in the wrong order. Code review had not caught it. It was fixed with a database migration and the failing case was kept as a test."),
    ("Forks in the hash chain.", "Two concurrent writers could read the same previous hash. A transaction-scoped advisory lock serialises appends to the chain."),
    ("Bills that look alike but mean different things.", "Real bills print kWh, kVAh and rupee figures side by side. Values are therefore checked for unit, and nothing extracted is counted until a person confirms it."),
    ("Keeping the report honest.", "Numbers typed by hand drift from the data. Result documents and figures are generated by scripts, and continuous integration fails if a generated result no longer matches."),
])

# ---------------------------------------------------------------- 6 results
h1("6. Results and Discussion")
h2("6.1 Final Results")
h3("Factor history (RQ1 and RQ2)")
table([["Measure", "Result"],
       ["CEA versions parsed", "23 versions, 2,071 values, FY2000-01 to FY2025-26"],
       ["Yearly change in the factor", "Median 1.25%; 18 of 25 yearly steps above 1%; 4 above 3%; largest 6.01%"],
       ["Restatement of a published year", "Median 0.07%; largest 0.96%"],
       ["Restatements of the series used", "8 restatements in 6 of 10 years; the largest first-to-latest is 0.78% (FY2020-21)"],
       ["Choice among CEA's four averages", "Spread of 21.85%"],
       ["Two readings of 'latest'", "Gap of 4.87%"],
       ["Scope 2 share at which the 21.85% spread alone crosses 5%", "About 23%"]], [6.5, 10.5])
para("Every percentage in this table applies to the electricity (Scope 2) part of a plant's emissions. A plant whose emissions are mostly process emissions, as in cement, "
     "iron and steel and refining, is moved much less. The honest result is therefore a sensitivity curve by Scope 2 share, not a single headline.")
figure(ASSETS / "rq1_sensitivity.png", 13.5, "Change in a plant's total emissions from a factor choice alone, by Scope 2 share. The dashed line is the 5% threshold.")
import csv


def series_rows():
    seen = {}
    with open(ROOT / "data" / "cea" / "factors.csv", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["factor_key"] == "grid.weighted_avg_incl_re_captive.incl_imports" and r["geography"] == "IN":
                seen.setdefault(r["fy"], []).append((float(r["version_label"][1:]), r["version_label"], float(r["value"])))
    out = [["Financial year", "First version", "First value", "Newest version", "Newest value", "Change"]]
    for fy in sorted(seen):
        a, b = min(seen[fy]), max(seen[fy])
        out.append([fy, a[1], f"{a[2]:.4f}", b[1], f"{b[2]:.4f}", f"{(b[2] / a[2] - 1) * 100:+.2f}%"])
    return out


para("The series CarbonX uses by default is shown below, as each year was first published and as it stands in the newest version that carries it (values in tCO2/MWh).")
table(series_rows(), [3.2, 2.7, 2.6, 3.1, 2.8, 2.6], align_center=True)
para("The effect of each kind of factor change on a plant's total depends on its Scope 2 share. The next table applies four kinds of change at three different shares.")
table([["Kind of change", "Size", "At 10%", "At 30%", "At 50%", "Share needed for 5%"],
       ["Restatement of one past year", "0.78%", "0.08%", "0.23%", "0.39%", "Never"],
       ["Two readings of 'latest'", "4.87%", "0.49%", "1.46%", "2.44%", "Never"],
       ["Year-on-year step, FY2025-26", "4.93%", "0.49%", "1.48%", "2.46%", "Never"],
       ["Choice among four CEA averages", "21.85%", "2.19%", "6.55%", "10.93%", "About 23%"]], [5.2, 2.0, 2.0, 2.0, 2.0, 3.8], align_center=True)
h3("Who decides pass or fail (RQ3)")
para("Using CEA's own values with FY2023-24 as the baseline year (factor 0.7275), three readings give factor changes of 0.00% (same factor as the baseline year), "
     "-2.45% ('latest' when reports were due, 0.7097) and -7.20% ('latest' once the FY2025-26 factor exists, 0.6751). At a 1% target the window in which the reading decides is:")
table([["Scope 2 share of target basis", "Window width (percentage points of real reduction)"],
       ["Seven disclosed company shares, 1.0% to 19.3%", "0.07 to 1.39"], ["10%", "0.72"], ["30% (illustration, upper end)", "2.19  (from 1.19% worse than baseline to 1.00% better)"], ["50% (illustration)", "3.70"]], [6, 11], align_center=False)
figure(ASSETS / "rq2_steps.png", 13.5, "Size of the year-on-year changes in CEA's grid emission factor.")
figure(ASSETS / "window_vs_share.png", 13.5, "Real reduction needed to meet a 1% target under the three readings, by Scope 2 share. Company-wide disclosures of seven firms (about 1% to 19%) are shown for scale; they are not the CCTS target basis.")
para("The 30% and 50% shares are illustrations at the upper end. The company-wide disclosures we collected show shares of about 1% to 19%, where the window runs from 0.07 to 1.39 points; these are company totals, not the CCTS target basis. "
     "No sector has yet been placed on the curve because no cited sector share on the target basis has been collected.")
h3("Forecasting the next factor")
para("Plants must plan before CEA publishes the factor for the year, so we tested whether it can be predicted. Each forecast uses only the versions that had been published before the target year appeared. The backtest covers 20 years.")
table([["Model", "Mean absolute error", "RMSE", "Worst error"],
       ["Last year's value (naive)", "1.99%", "2.41%", "-5.70%"], ["Average change so far (drift)", "2.04%", "2.55%", "-6.15%"],
       ["AR(1) on changes", "2.12%", "2.67%", "-6.54%"], ["Recent drift (last three changes)", "2.31%", "3.00%", "-7.15%"], ["Linear trend", "2.84%", "3.14%", "-5.38%"]], [6.6, 4.0, 3.2, 3.2], align_center=True)
para("No simple model beat the naive forecast. A band built from earlier errors behaved well (the 80% band contained 10 of 12 later values), although the FY2025-26 value of 0.6751 fell below even the 90% band, which marks it as an unusually large fall.")
h3("Reproducibility and database guarantees")
bullets([
    "10,000 generated sequences of edits, factor revisions and back-dated corrections, repeated several times: no failures. The test found a real race condition, which a migration fixed.",
    "Thirteen deliberate attempts to break the guarantee are recorded in docs/ADVERSARIAL_LOG.md, each fixed and noted.",
    "Continuous integration on PostgreSQL 16 passed on 16 December 2026 (384 passed, 23 skipped), including the work added for the final phase.",
])
table([["Property", "How it is verified", "Outcome"],
       ["Old reports rebuild identically", "Hypothesis: 10,000 random sequences of edits and revisions", "No failures"],
       ["A factor cannot be overwritten", "Database test against the guard trigger", "Rejected"],
       ["Audit log is append-only", "Database test against UPDATE and DELETE", "Rejected"],
       ["Tampering with history is visible", "Event altered directly, then the chain verified", "Detected"],
       ["Wrong units cannot produce a figure", "Unit tests on the type checker", "Refused before evaluation"],
       ["Credit rules hold", "All 21,845 words up to length 7 compared with the specification", "Exact match"],
       ["Published results are not hand-edited", "CI regenerates result documents and compares them", "No difference"]], [4.6, 8.4, 4.0])
h3("BEE worksheet test run (fictional targets)")
table([["Case", "Result"],
       ["Plant boundary not marked", "credits withheld"],
       ["Target set 2% below actual", "-221.109938 tCO2e shortfall"],
       ["Target set 2% above actual", "+221.110219 tCO2e surplus"],
       ["Earlier report, recomputed", "identical"]], [8, 9])
h3("Evidence pack")
para("A sample pack built from synthetic data passes the standalone checker, including the option that recomputes each line, and fails when any file is changed. "
     "The pack is deterministic, so building it twice from the same data gives the same bytes.")
h3("Reading bills")
table([["Test", "Result"],
       ["Digital PDF bills (one utility, customer held out)", "11 of 11 correct"],
       ["Scanned bills", "8 of 29 correct"],
       ["Combined", "19 of 40, optimistic because the last cue was added after the first failures"],
       ["Labelled synthetic set, 10 utilities, 50 bills", "Rule baseline 0 of 50, model 50 of 50 (one synthetic template; not real bills)"]], [8, 9])
h2("6.2 Discussion")
para("The work met its stated objectives for the registry, reproducibility, the database-layer audit trail, the unit-checked calculation and the evidence pack. It partly met the objective for bill reading. Key observations:")
bullets([
    "Provenance is the real difficulty. Once factors are kept as versions and every figure carries its source, the arithmetic is the easy part.",
    "The size of the problem depends on the Scope 2 share. For electricity-heavy plants, the choice of factor reading can exceed the target itself; for process-heavy plants it barely matters.",
    "A tool can show that a report was not altered and that its arithmetic repeats. It cannot show that the source documents are true. That remains a verifier's judgement.",
])
h3("Limitations")
bullets([
    "All plant data are synthetic and the real BEE targets and baselines are not loaded.",
    "Bill reading was measured on one utility. Accuracy and calibration on real bills from three utilities is not yet shown, and the review of the 40 redacted bills by a person is not done.",
    "The certain-verdict result assumes a uniform real reduction across fuel and electricity and a set of three readings, and uses reference targets of 1% and 3%.",
    "Sector Scope 2 shares on the target basis are not yet collected, so there is no per-sector curve.",
    "CEA has been asked for permission to republish its factors; the registry will be released with a DOI only after it replies.",
    "The software is a research prototype. It is not accredited and gives no assurance.",
])

# ---------------------------------------------------------------- 7 prototype
h1("7. Prototype (Software)")
h2("7.1 System Overview and Frontend")
para("The verifier's console is a single HTML file that loads nothing from the network. It lists every figure with its evidence, the saved reports, the BEE forms, the factor history, "
     "the materiality curve, next year's factor, spot checks and the change log. Each view states that the system is a research prototype and that all plant data are synthetic.")
figure(ASSETS / "c_matters.png", 11.3, "The console's 'How much it matters' view: the bar shows plant fails under every reading, the reading decides, or plant passes under every reading.")
figure(ASSETS / "c_figures.png", 11.3, "The console's 'Every figure' view, listing each reported figure with its source.")
para("A verifier normally works from the outside in. They open a saved report, pick a figure that matters, read the activity record and the source document behind it, check which factor version was applied, and finally look at the change log for that record. The console is laid out in that order.")
figure(ASSETS / "console_home.png", 11.3, "Home screen of the verifier's console.")
figure(ASSETS / "c_start.png", 11.3, "The console's plain-language starting page.")
h3("Public bills calculator")
para("The same method is published as a website, https://shreyaskale7.github.io/CarbonX/, which runs entirely in the browser and uploads nothing. "
     "It is organised in tabs: Bills, Emissions, Reduction, Reliability and Export. A bill is counted only after the user confirms its dates, unit and reading; "
     "apparent-energy (kVAh) or rupee figures, solar or net-metered readings and overlapping bills are refused. The result can be downloaded with the exact CEA factor used and a SHA-256 checksum. "
     "A worked example uses a real bill that a government college published in its energy audit.")
figure(ASSETS / "calc_home.png", 13, "Home page of the public bills calculator.")
figure(ASSETS / "calc_emissions.png", 13, "Emissions per financial year, with the CEA version and source cell of each factor (synthetic example data).")
figure(ASSETS / "calc_split.png", 13, "A reduction split into the part from the user's own energy use and the part from the grid factor (synthetic example data).")
figure(ASSETS / "calc_safe.png", 13, "How far the figure moves under a different factor version or reading.")
h2("7.2 Backend and Pipeline")
para("The database came first (schema, constraints, triggers), then the factor registry, the typed calculation language and the report engine. The compliance worksheets, evidence pack and console were built on top. "
     "Code that decides compliance outcomes was kept outside the files that define the engine version, so adding it did not change the fingerprint of the engine that old reports were produced with.")
figure(ASSETS / "c_history.png", 11.3, "The console's factor-history view.")
figure(ASSETS / "c_bee.png", 11.3, "The console's view of the drafted BEE forms.")
para("The backend is exposed as a REST API built with FastAPI. The main endpoints are listed below; the application connects to the database as a restricted role that does not own the tables.")
table([["Endpoint", "Purpose"],
       ["GET /api/factors, /api/policies", "Factor history and the available resolution policies"],
       ["POST /api/documents, /api/activities", "Upload evidence (hashed on arrival) and record fuel or electricity use"],
       ["POST /api/documents/{id}/extract", "Read values from a bill and place them in the review queue"],
       ["POST /api/reports, GET /api/reports/{id}/verify", "Generate a report and later rebuild it and compare hashes"],
       ["POST /api/reports/{id}/materiality", "Assess a change against the 5% threshold"],
       ["GET /api/reports/{id}/uncertainty", "Ranges from published factor and meter uncertainty"],
       ["POST /api/reports/{id}/sample", "Draw a statistical audit sample of report lines"],
       ["GET /api/reports/{id}/form-i, /form-a, /entitlement", "Draft BEE worksheets and the credit entitlement"],
       ["GET /api/audit-chain, /api/coverage", "Verify the hash chain; share of emissions traced to a document"]], [7, 10])
h2("7.3 Testing and Validation")
bullets([
    "Property-based tests (Hypothesis) for reproducibility, the certain-verdict formula and the evidence pack.",
    "Database tests on PostgreSQL 16 in continuous integration: overlapping-period rejection, trigger protection, hash-chain consistency, credit automaton.",
    "A console test runs the page's own JavaScript in Node and compares its results with the Python code.",
    "Linting with ruff, strict type checking with mypy on the units and factors packages, and a check that generated results in the documents are current.",
    "A paper-consistency test fails if a number in the paper disagrees with the data.",
])

# ---------------------------------------------------------------- 8 conclusion
h1("8. Conclusion")
h2("8.1 Summary")
para("CarbonX shows that evidence lineage and reproducibility under factor revision can be enforced where the data live, in the database, and that the effect of an ambiguous rule can be stated exactly. "
     "The contributions are: an open registry design for India's grid factor history; a tested guarantee that old reports rebuild identically after revision; a per-Scope-2-share account of when factor revision alone is material; "
     "and the certain-verdict window, which says when a pass or fail is the plant's own and when it is the reading's. Standard practice already requires base-year recalculation on factor updates, "
     "so we make no claim that the effect of a revision is unknown, only that it has not been published as a sensitivity curve for India's CCTS.")
h2("8.2 Personal Reflection")
para("The most useful lesson was that a result is only as good as the check behind it. Testing found a real concurrency race that careful reading had missed. Our own bill results looked better until we noticed that the last cue had been added after the first failures, so we reported them as optimistic. "
     "Writing the check, or the correction, in the open was what kept the project honest. "
     "We also learned to say plainly what the prototype does not do: it supports a verifier, it does not replace one.")

h2("8.3 Future Work")
bullets([
    "Load the notified intensity targets and baselines from the gazette and run the pass-or-fail analysis for real obligated sectors.",
    "Collect cited Scope 2 shares on the target basis and publish the sensitivity curve separately for each CCTS sector.",
    "Release the factor registry with a Zenodo DOI once CEA grants permission to republish its values.",
    "Improve bill reading on scanned bills and evaluate it on human-labelled bills from at least three utilities.",
    "Anchor the head of the audit chain with an independent party, so that even a complete rewrite of the chain is detectable.",
    "Pilot the console with one plant and one accredited verifier and revise the workflow from their feedback.",
])

# ---------------------------------------------------------------- references
h1("9. References")
refs = [
    "Central Electricity Authority, Ministry of Power, Government of India, \"CO2 baseline database for the Indian power sector,\" https://cea.nic.in/cdm-co2-baseline-database/ (files retrieved 26 September 2026).",
    "International Carbon Action Partnership, \"India notifies emission intensity targets for nine sectors under Carbon Credit Trading Scheme,\" 17 November 2025 (updated), https://icapcarbonaction.com/en/news/india-notifies-emission-intensity-targets-nine-sectors-under-carbon-credit-trading-scheme (accessed 12 November 2026).",
    "Bureau of Energy Efficiency, Ministry of Power, Government of India, \"Detailed procedure for compliance mechanism under CCTS,\" https://beeindia.gov.in/WriteReadData/L45218/7772386525993811.pdf (accessed 31 October 2026).",
    "World Resources Institute and World Business Council for Sustainable Development, The Greenhouse Gas Protocol: A Corporate Accounting and Reporting Standard, rev. ed., 2004.",
    "World Resources Institute, GHG Protocol Scope 2 Guidance: An Amendment to the GHG Protocol Corporate Standard, 2015.",
    "Science Based Targets initiative, \"SBTi Corporate Net-Zero Standard, Version 2.0, Chapter 2: Target base year assessment,\" criterion CNZS-C8, https://standards.sciencebasedtargets.org/chapter/2-target-base-year-assessment (accessed 12 November 2026).",
    "T. Imielinski and W. Lipski, \"Incomplete information in relational databases,\" Journal of the ACM, vol. 31, no. 4, pp. 761-791, 1984.",
    "R. J. Hyndman and G. Athanasopoulos, Forecasting: Principles and Practice, 3rd ed. Melbourne: OTexts, 2021.",
    "CarbonX repository, https://github.com/Shreyaskale7/CarbonX (accessed 16 December 2026).",
    "CarbonX Bills calculator, https://shreyaskale7.github.io/CarbonX/ (accessed 16 December 2026).",
]
for i, r in enumerate(refs, 1):
    f = para(f"[{i}]\t{r}", align=WD_ALIGN_PARAGRAPH.JUSTIFY).paragraph_format
    f.space_after, f.line_spacing, f.left_indent, f.first_line_indent = Pt(4), 1.07, Pt(23), Pt(-23)

h2("Appendix: Running the project")
para("The complete source code, data and tests are public at https://github.com/Shreyaskale7/CarbonX. The public calculator needs no installation. The full system, with PostgreSQL, runs with Docker using the steps below.")
bullets([
    "Clone the repository: git clone https://github.com/Shreyaskale7/CarbonX",
    "Copy .env.example to .env in the project folder.",
    "Start the database and the application: docker compose up --build",
    "Open http://localhost:8000 in a browser to use the verifier's console.",
    "To run the whole pipeline end to end on the sample data, including the reproducibility demonstration, run ./reproduce.sh",
    "To run the automated tests, install the development dependencies with pip install -e \".[dev]\" and run pytest.",
])

# ------------------------------- red topic header and college footer, as in the reference report
def run(p, text, bold=False, color=None):
    r = p.add_run(text)
    r.bold = bold
    r.font.name, r.font.size = FONT, Pt(11)
    if color:
        r.font.color.rgb = color
    return r


RED = RGBColor(0xFF, 0, 0)
hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
run(hp, "EL Topic: ", True, RED)
run(hp, "CarbonX \u2013 Traceable, Reproducible Carbon Accounting", False, RED)
fp = sec.footer.paragraphs[0]
for stop in list(fp.style.paragraph_format.tab_stops):
    fp.paragraph_format.tab_stops.add_tab_stop(stop.position, WD_TAB_ALIGNMENT.CLEAR)
fp.paragraph_format.tab_stops.add_tab_stop(Cm(9.25), WD_TAB_ALIGNMENT.CENTER)
fp.paragraph_format.tab_stops.add_tab_stop(Cm(18.45), WD_TAB_ALIGNMENT.RIGHT)
run(fp, "RV College of Engineering\t2026-27\tPage No. ")
for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    r = run(fp, "")
    if kind:
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), kind)
    else:
        e = OxmlElement("w:instrText")
        e.set(qn("xml:space"), "preserve")
        e.text = txt
    r._r.append(e)

OUT.mkdir(parents=True, exist_ok=True)
target = OUT / "CarbonX_EL_Final_Report.docx"
doc.save(target)
print("saved", target)
