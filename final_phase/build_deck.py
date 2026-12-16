"""Final-phase deck: python final_phase/build_deck.py  ->  final_phase/out/CarbonX_EL_Final_Deck.pptx

Starts from docs/CarbonX_EL_Phase2_SDG_format.pptx (college look, logo, footer), keeps the slides that are still true,
and adds the new ones. Every figure on a new slide comes from the repository's own results.
"""
import copy
import pathlib
import re

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "final_phase" / "assets"
OUT = ROOT / "final_phase" / "out"
NAVY, RED, CARD, INK = RGBColor(31, 78, 121), RGBColor(192, 0, 0), RGBColor(0xE8, 0xEE, 0xF7), RGBColor(0x22, 0x2B, 0x38)
FONT = "Bookman Old Style"

prs = Presentation(ROOT / "docs/CarbonX_EL_Phase2_SDG_format.pptx")
old = list(prs.slides)
layout = old[2].slide_layout
numbox = next(sh for sh in old[2].shapes if sh.is_placeholder)._element


def run(p, text, size, bold=False, color=NAVY, italic=False):
    r = p.add_run()
    r.text = text
    f = r.font
    f.name, f.size, f.bold, f.italic = FONT, Pt(size), bold, italic
    f.color.rgb = color
    return r


def bullets(tf, items, size=15, color=NAVY, gap=6):
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", "285750")
        pPr.set("indent", "-285750")
        bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
        pPr.append(bu)
        if isinstance(it, tuple):
            run(p, it[0] + " ", size, True, color)
            run(p, it[1], size, False, color)
        else:
            run(p, it, size, False, color)


def textbox(s, x, y, w, h, text="", size=15, bold=False, color=NAVY, align=PP_ALIGN.LEFT, italic=False):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    if text:
        run(p, text, size, bold, color, italic)
    return box


def card(s, x, y, w, h, head, body, size=14, head_size=15):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = 0.06
    sh.fill.solid()
    sh.fill.fore_color.rgb = CARD
    sh.line.fill.background()
    sh.shadow.inherit = False
    tf = sh.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.18)
    tf.margin_top = tf.margin_bottom = Inches(0.1)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    run(p, head, head_size, True, RED)
    for line in ([body] if isinstance(body, str) else body):
        q = tf.add_paragraph()
        q.alignment = PP_ALIGN.LEFT
        q.space_before = Pt(3)
        run(q, line, size, False, NAVY)
    return sh


def stat(s, x, y, w, big, small, big_size=34):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(1.55))
    sh.adjustments[0] = 0.08
    sh.fill.solid()
    sh.fill.fore_color.rgb = CARD
    sh.line.fill.background()
    sh.shadow.inherit = False
    tf = sh.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run(p, big, big_size, True, RED)
    q = tf.add_paragraph()
    q.alignment = PP_ALIGN.CENTER
    run(q, small, 12.5, False, NAVY)


def new_slide(kicker, title):
    s = prs.slides.add_slide(layout)
    for sh in list(s.placeholders):
        sh._element.getparent().remove(sh._element)
    s.shapes._spTree.append(copy.deepcopy(numbox))
    textbox(s, 2.4, 0.06, 8.9, 0.34, kicker, 12, True, RED, PP_ALIGN.CENTER)
    textbox(s, 2.3, 0.38, 9.7, 0.8, title, 26, True, NAVY, PP_ALIGN.CENTER)
    return s


def picture(s, name, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return s.shapes.add_picture(str(ASSETS / name), Inches(x), Inches(y), **kw)


def note(s, text):
    s.notes_slide.notes_text_frame.text = text


# ---- new slides -------------------------------------------------------------------------------------------
tail = textbox  # alias for readability below

s_title_extra = old[0]
textbox(s_title_extra, 0.95, 6.55, 11.5, 0.4, "EL Final Phase  |  SUSTAIN-A-THON 2026  |  SDG 13: Climate Action", 13, True, RED)

why = new_slide("CONTEXT AND SDG LINK", "Why carbon numbers need proof")
textbox(why, 0.45, 1.3, 6.2, 0.4, "Where this sits", 17, True, RED)
tb = textbox(why, 0.45, 1.75, 6.2, 3.3)
bullets(tb.text_frame, [
    ("SDG 13, Climate Action:", "India's Carbon Credit Trading Scheme turns a plant's emission cut into a credit that can be traded."),
    ("A credit is only as good as the number behind it.", "A claimed cut must be real, traceable and judged by a clear rule."),
    ("The scheme covers 9 sectors,", "about 740 entities and over 700 Mt CO2e. A non-compliant plant pays twice."),
], 15)
card(why, 0.45, 5.1, 6.2, 1.55, "What CarbonX is",
     "An open research prototype that helps a verifier see where every reported figure came from. It is not accredited and gives no assurance opinion.", 13.5)
textbox(why, 7.1, 1.3, 5.8, 0.4, "What goes wrong today", 17, True, RED)
card(why, 7.1, 1.8, 5.75, 1.45, "Figures live in many places", "Meter readings, bills, factor tables and emails sit in separate files. A verifier rebuilds the chain by hand.", 13.5)
card(why, 7.1, 3.4, 5.75, 1.45, "The factor changes under you", "CEA revises the grid factor and corrects past years. Overwriting tools cannot rebuild a filed report.", 13.5)
card(why, 7.1, 5.0, 5.75, 1.65, "The rule is open to readings", "BEE says 'latest' factor, not 'latest as of when'. Two honest readings can pass and fail the same plant.", 13.5)
note(why, "CarbonX does not cut emissions itself. It protects the credibility of a claimed cut: traceable, reproducible, judged by a stated rule.")

hist_fig = new_slide("KEY FINDING", "Who decides: the plant or the reading?")
picture(hist_fig, "window_vs_share.png", 0.4, 1.35, w=7.4)
card(hist_fig, 8.1, 1.4, 4.8, 1.75, "The idea",
     "Treat each reading of BEE's rule as a possible world. If a plant passes in every world, the pass is certain. Same for a fail.", 13)
card(hist_fig, 8.1, 3.3, 4.8, 1.55, "Only two readings matter",
     "The needed reduction rises with the factor change, so the smallest and largest change give the whole window.", 13)
card(hist_fig, 8.1, 5.0, 4.8, 1.6, "How wide is it?",
     "At a 1% target the window is 0.72 points at a 10% Scope 2 share. At the seven disclosed company shares (1% to 19%) it runs from 0.07 to 1.39 points.", 13)
textbox(hist_fig, 0.45, 5.55, 7.3, 1.1,
        "Three readings used: same factor as the baseline year (0.00%), 'latest' when reports were due (-2.45%), 'latest' once the FY2025-26 factor exists (-7.20%). "
        "30% (2.19 points) is an upper-end illustration; disclosures are company-wide, not the CCTS target basis.", 11.5, False, INK, italic=True)
note(hist_fig, "Imielinski and Lipski (1984) call this a certain answer. We make no claim of novelty beyond applying it here. Assumes the real reduction is uniform across fuel and electricity.")

live = new_slide("THE PRODUCT", "A verifier sees it in one screen")
picture(live, "light/c_matters.png", 0.45, 1.3, w=8.1)
card(live, 8.85, 1.35, 4.05, 1.5, "Slide the plant's real cut", "The bar shows fail-for-sure, the reading decides, pass-for-sure. The table shows each reading's verdict.", 12.5)
card(live, 8.85, 3.0, 4.05, 1.5, "Every percentage is qualified", "The banner says each figure applies to the Scope 2 share of the target basis, never the total.", 12.5)
card(live, 8.85, 4.65, 4.05, 1.95, "Offline and exact", "One HTML file, no network. The page's arithmetic is checked against the Python code in a test.", 12.5)

calc = new_slide("NEW: A PRODUCT FOR INDUSTRY", "Bring your bills: your reduction, split in two")
picture(calc, "calc_split.png", 0.75, 1.35, w=7.1)
textbox(calc, 0.45, 5.75, 7.7, 1.0, "Example with invented bills. A plant's emissions fell 14.5%; 75% of that came from using less energy and 25% only because the grid factor fell. Without the split, the plant would take credit for all of it.", 12.5, False, INK, italic=True)
card(calc, 8.4, 1.35, 4.5, 1.7, "What it does", "Paste or load monthly electricity bills and fuel use. Get emissions per month, the split between your own use and the grid, and a sheet to download.", 12.5)
card(calc, 8.4, 3.2, 4.5, 1.7, "Why it is different", "Every factor shown with its CEA version and file cell. If CEA restates a year, the old figure can still be rebuilt. Runs in the browser; bills never leave the machine.", 12.5)
card(calc, 8.4, 5.05, 4.5, 1.6, "What it is not", "Electricity and on-site fuels only (Scope 1 and 2). Takes your figures as entered. Decision support, not verification or assurance.", 12.5)

pack = new_slide("NEW IN THE FINAL BUILD", "An evidence pack anyone can check")
textbox(pack, 0.45, 1.3, 6.2, 0.4, "What the pack contains", 17, True, RED)
rows = [("report.json + report.sha256", "the saved report and its fingerprint"),
        ("calculations.json", "one card per line: inputs, units, factor row, result"),
        ("form_i / form_a / entitlement", "BEE worksheets drafted from the same data"),
        ("targets, baselines, boundary tags", "every assumption written down"),
        ("MANIFEST.json", "SHA-256 of every file above"),
        ("verify_pack.py", "standard library only, runs anywhere")]
y = 1.8
for a, b in rows:
    card(pack, 0.45, y, 6.2, 0.78, a, b, 12, 13)
    y += 0.86
textbox(pack, 7.1, 1.3, 5.8, 0.4, "What the checker does", 17, True, RED)
tb = textbox(pack, 7.1, 1.8, 5.8, 3.0)
bullets(tb.text_frame, [
    "Recomputes every file's SHA-256 and compares it with the manifest",
    "With --recompute, rebuilds each line's result from its stated inputs",
    "Changing one character of any file makes it fail",
    "The zip is deterministic: same data, same bytes",
], 14.5)
card(pack, 7.1, 4.95, 5.75, 1.7, "Honest scope",
     "This proves the pack was not altered after it was written and that the arithmetic repeats. It does not prove the source documents are true. That remains the verifier's job.", 12.5)

bills = new_slide("AI / ML", "Reading bills: it suggests, a person confirms")
stat(bills, 0.45, 1.4, 3.0, "11 of 11", "digital PDF bills read correctly")
stat(bills, 3.65, 1.4, 3.0, "8 of 29", "scanned bills read correctly")
stat(bills, 6.85, 1.4, 3.0, "40", "redacted real bills, one utility")
stat(bills, 10.05, 1.4, 2.85, "50", "synthetic bills, 10 utilities, labelled test set")
textbox(bills, 0.45, 3.15, 6.2, 0.4, "What we did", 17, True, RED)
tb = textbox(bills, 0.45, 3.6, 6.2, 3.2)
bullets(tb.text_frame, [
    "Rule baseline, then a logistic-regression model that ranks candidate numbers",
    "Held out one customer at a time; personal data removed before storage",
    "Built a labelled set of 50 bills from 10 utilities so the next test is on layouts the model never saw",
], 14)
card(bills, 7.1, 3.2, 5.75, 3.45, "What we cannot claim yet",
     ["The scanned result is weak: 8 of 29.",
      "The last cue was added after the first failures, so 19 of 40 is optimistic.",
      "The 50-bill set is synthetic and one template: rule baseline 0%, model 100% in the GitHub run. Not accuracy on real bills.",
      "No calibrated confidence on real bills yet. Uncertainty is never invented."], 13)

wrong = new_slide("AI / ML", "What the reader still gets wrong")
stat(wrong, 0.45, 1.4, 3.0, "1 of 6", "public sample bills right, model trained on invented bills only")
stat(wrong, 3.65, 1.4, 3.0, "4 of 6", "right when also trained on our 40 real bills")
stat(wrong, 6.85, 1.4, 3.0, "0", "rule baseline, on every real or sample bill")
stat(wrong, 10.05, 1.4, 2.85, "0%", "top choice on the frozen unseen layouts, all sent to review")
textbox(wrong, 0.45, 3.15, 6.2, 0.4, "What we changed", 17, True, RED)
tb = textbox(wrong, 0.45, 3.6, 6.2, 3.2)
bullets(tb.text_frame, [
    "Each number carries its own unit, so a kVAh or an amount no longer beats a kWh figure",
    "Doubled text layers are cleaned up; OCR words are laid out as rows",
    "Unsure answers (close top two, low confidence, two plausible kWh figures) are capped at 50% and sent to a person",
    "The right number was among the candidates on all 6 sample bills",
], 13.5)
card(wrong, 7.1, 3.2, 5.75, 3.45, "Read this before quoting a number",
     ["Six bills from three utilities (MSEDCL, APS, Con Edison), labels read by hand: a failure analysis, not an accuracy.",
      "Scores moved between runs when the training set changed.",
      "Both MSEDCL HT bills are still read wrongly, and one is not flagged.",
      "The reader proposes; a person confirms. That is the design."], 13)

limits = new_slide("HONESTY", "What CarbonX does not claim")
card(limits, 0.45, 1.35, 6.15, 1.55, "Not verification",
     "A decision-support prototype for accredited verifiers. It is not accredited and issues no assurance opinion.", 13)
card(limits, 0.45, 3.05, 6.15, 1.55, "Synthetic plants",
     "All plant data in the console and the sample pack are invented. No real company's report is shown.", 13)
card(limits, 0.45, 4.75, 6.15, 1.9, "No gazette targets loaded",
     "Credit examples use fictional targets. Real targets and baselines need the official notification, read directly.", 13)
card(limits, 6.85, 1.35, 6.0, 1.55, "Assumptions in the new result",
     "Uniform real reduction across fuel and electricity; three readings; a reference 1% or 3% target.", 13)
card(limits, 6.85, 3.05, 6.0, 1.55, "Scope 2 qualifier",
     "Every factor-change percentage applies to the Scope 2 share of the target basis. In cement, steel and refining it is small.", 13)
card(limits, 6.85, 4.75, 6.0, 1.9, "Tamper-evident, not tamper-proof",
     "The audit log is hash-chained so changes show. It is not a blockchain and does not stop a determined writer with database control.", 13)

impact = new_slide("IMPACT", "Who benefits, and the SDG 13 link")
card(impact, 0.45, 1.35, 4.05, 2.35, "Accredited verifiers", "Trace any figure to its bill, factor row and fingerprint, and re-open an old report exactly as it was filed.", 13)
card(impact, 4.65, 1.35, 4.05, 2.35, "Plants and consultants", "See early whether the factor rule or the plant's own performance decides the outcome, before the deadline.", 13)
card(impact, 8.85, 1.35, 4.05, 2.35, "Researchers and regulators", "An open, machine-readable history of India's grid factor: 23 CEA versions, 2,071 values, each with its source cell.", 13)
card(impact, 0.45, 3.9, 12.45, 1.2, "The honest impact line",
     "CarbonX does not cut emissions itself. It helps make sure a claimed cut is real, traceable and judged by a clear rule, which is what a carbon market depends on.", 14)
card(impact, 0.45, 5.25, 12.45, 1.4, "Open and reusable",
     "Code and registry are public on GitHub (no licence file yet). Registry release with a DOI waits for CEA's reply to our permission request. Nothing is published as a dataset until then.", 13.5)

nxt = new_slide("NEXT STEPS", "What would make this real")
tb = textbox(nxt, 0.45, 1.4, 6.2, 5.0)
bullets(tb.text_frame, [
    ("Real bills:", "at least 5 each from 3 utilities, with consent and redaction, to measure reading accuracy honestly."),
    ("Sector shares:", "cited Scope 2 shares on the CCTS target basis, so the curve can be drawn per sector."),
    ("Official targets:", "read the gazette notification and load real targets and baselines."),
], 15)
tb2 = textbox(nxt, 6.9, 1.4, 6.0, 5.0)
bullets(tb2.text_frame, [
    ("CEA reply:", "then publish the factor registry with a DOI."),
    ("Verifier feedback:", "show the console and evidence pack to an accredited verifier and change what they find unclear."),
    ("Paper:", "submit once the supervisor approves the venue."),
], 15)

card(nxt, 0.45, 5.0, 12.45, 1.6, "What we will show live",
     "1. The offline console: slide the plant's real cut and watch the verdict change.  2. Run verify_pack.py on the sample evidence pack, then change one byte and run it again.  3. Open an old saved report and rebuild it identically after a factor revision.", 13.5)

# ---- the pitch: size, importance, difference, BEE, rollout
big = new_slide("THE PROBLEM", "How big is this problem?")
stat(big, 0.45, 1.4, 4.0, "~490", "industrial units with targets today; ~740 once all 9 sectors are in")
stat(big, 4.67, 1.4, 4.0, "700+ Mt", "CO2e covered by the scheme")
stat(big, 8.89, 1.4, 4.0, "9 sectors", "cement, steel, aluminium, refining, fertiliser and more")
stat(big, 0.45, 3.15, 4.0, "2x", "penalty for a plant that misses its target")
stat(big, 4.67, 3.15, 4.0, "23 versions", "of India's official grid emission factor data since 2006")
stat(big, 8.89, 3.15, 4.0, "4.87%", "gap between two honest readings of the word 'latest'")
card(big, 0.45, 4.95, 12.45, 1.7, "Why this is important now",
     "India is turning carbon into money. Every one of these plants has to report a number, a verifier has to sign off on it, and credits or penalties follow from it. If that number cannot be proved, or changes when a spreadsheet is updated, both the payout and the trust in the market are at risk.", 14.5)
note(big, "Open with scale. This is not an academic problem: every notified plant has to produce this number, and money moves on it.")

matter = new_slide("WHY IT MATTERS", "Same plant, three different answers")
picture(matter, "report/three_readings.png", 1.55, 1.25, w=10.2)
textbox(matter, 0.6, 5.8, 12.1, 0.9, "A plant that did nothing can look like it cut its electricity emissions by 7%. A plant that worked hard can look like it did nothing. Today the choice can be made silently, inside a spreadsheet. (Percentages apply to the Scope 2, grid electricity, part.)", 14.5, True, INK, PP_ALIGN.CENTER)
note(matter, "This is the slide to slow down on. Same plant, same electricity. Only the factor the verifier picks has changed.")

diff = new_slide("WHAT IS DIFFERENT", "What exists today, and what we do differently")
grid = [["", "Spreadsheets and email", "Commercial carbon software", "CarbonX"],
        ["Calculates emissions", "Yes", "Yes", "Yes"],
        ["Links a figure to its bill", "By hand", "Often yes", "Yes, with a fingerprint"],
        ["Built around India's CEA factor history", "No", "Not typically the focus", "Yes: 23 versions, cell by cell"],
        ["Rebuild an old report after CEA revises", "Usually not", "Varies, hard to check", "Yes, identical to the byte, tested"],
        ["Shows when the rule decides pass or fail", "No", "Not that we found", "Yes, computed exactly"],
        ["Outsider can check without the tool", "No", "Usually needs the platform", "Yes, one zip and one script"],
        ["Cost and openness", "Cheap, unreliable", "Paid, closed", "Free prototype, public code"]]
tbl = diff.shapes.add_table(len(grid), 4, Inches(0.45), Inches(1.35), Inches(12.45), Inches(4.6)).table
for j, w_ in enumerate([3.55, 2.75, 3.0, 3.15]):
    tbl.columns[j].width = Inches(w_)
for i, row_ in enumerate(grid):
    for j, v in enumerate(row_):
        c = tbl.cell(i, j)
        c.fill.solid()
        c.fill.fore_color.rgb = NAVY if i == 0 else (CARD if j == 3 else RGBColor(255, 255, 255))
        p_ = c.text_frame.paragraphs[0]
        c.text_frame.word_wrap = True
        run(p_, v, 13, i == 0 or j in (0, 3), RGBColor(255, 255, 255) if i == 0 else (RED if j == 3 else NAVY))
textbox(diff, 0.45, 6.1, 12.45, 0.6, "We do not claim carbon software is new. Our difference is India-specific factor history, proven reproducibility, and making the rule's ambiguity visible.", 13, False, INK, PP_ALIGN.CENTER, italic=True)
note(diff, "If asked 'platforms already exist': agree. Then give the three differences in the bottom line.")

how = new_slide("OUR SOLUTION", "How CarbonX works, in six steps")
picture(how, "report/overview.png", 1.3, 1.3, w=10.75)
note(how, "Keep this to 30 seconds. Collect, fingerprint, choose the factor, calculate, lock, share.")

bee = new_slide("FOR THE REGULATOR", "How this can help BEE")
card(bee, 0.45, 1.35, 6.15, 1.6, "1. Close the gap in the rule", "Show BEE, with numbers, what 'latest' leaves open. One added line naming the factor version would give every plant the same treatment.", 13.5)
card(bee, 6.75, 1.35, 6.15, 1.6, "2. Test a rule before notifying it", "Run a proposed wording against CEA's real history and see how many percentage points it moves outcomes, before industry is bound by it.", 13.5)
card(bee, 0.45, 3.1, 6.15, 1.6, "3. One standard submission format", "Plants submit an evidence pack: report, Form I and Form A drafts, factor versions and fingerprints, all in one checkable file.", 13.5)
card(bee, 6.75, 3.1, 6.15, 1.6, "4. Faster, more consistent verification", "Accredited agencies check integrity in seconds and spend their time on the risky lines, using the same method across agencies.", 13.5)
card(bee, 0.45, 4.85, 6.15, 1.8, "5. Settle disputes years later", "If a credit is questioned in 2029, the 2026 report can be rebuilt exactly as filed, with the factor that was in force then.", 13.5)
card(bee, 6.75, 4.85, 6.15, 1.8, "6. Protect trust in the credits", "Buyers on the exchanges pay for a tonne that someone claims was saved. Traceable numbers make that claim harder to fake or quietly revise.", 13.5)
note(bee, "These are proposals for how BEE could use it. We are not affiliated with BEE and the tool is not accredited. Say so if asked.")

roll = new_slide("REAL-WORLD ROLLOUT", "How we take this into industry")
phases = [("Phase 1", "Now", ["Working prototype", "Free public bills calculator, live", "Show it to verifiers and mentors"]),
          ("Phase 2", "0 to 6 months", ["Pilot with 1 plant and 1 accredited verifier", "Run it beside their spreadsheet", "Measure hours saved and errors caught"]),
          ("Phase 3", "6 to 18 months", ["One sector cluster, 10 to 20 plants", "Load notified targets", "Connect to plant ERP and meter exports"]),
          ("Phase 4", "18 months +", ["Offer to verification agencies as their workbench", "Propose the evidence pack to BEE as a submission format", "Extend to more sectors"])]
for k, (a, b, lines) in enumerate(phases):
    card(roll, 0.45 + k * 3.14, 1.35, 3.02, 3.55, f"{a}  |  {b}", lines, 13, 14)
card(roll, 0.45, 5.05, 6.15, 1.6, "Who pays", "Free calculator for colleges and small units. Subscription for obligated plants. Per-seat licence for verification agencies.", 13)
card(roll, 6.75, 5.05, 6.15, 1.6, "Why a plant would say yes", "A missed target costs twice. Preparing evidence through the year is far cheaper than rebuilding it in the last month before filing.", 13)
note(roll, "This is our plan. Phase 1 is done; phases 2 to 4 are proposed and no pilot has been signed yet.")

# ---- panel points: why now, why the factor moves, where we fit, technical depth
now = new_slide("WHY NOW", "Carbon now has a price")
stat(now, 0.45, 1.35, 4.0, "~29%", "of global emissions are under a carbon price")
stat(now, 4.67, 1.35, 4.0, "87", "carbon pricing policies worldwide")
stat(now, 8.89, 1.35, 4.0, "$107 bn", "government revenue from carbon pricing in 2025")
steps_ = [("Late 2022", "Energy Conservation Act amended: legal basis"), ("June 2023", "Carbon Credit Trading Scheme notified"),
          ("Oct 2025", "Emission targets for the first sectors"), ("Jan 2026", "208 more industries: ~490 units in total")]
for k, (a_, b_) in enumerate(steps_):
    card(now, 0.45 + k * 3.14, 3.1, 3.02, 1.65, a_, b_, 13, 16)
card(now, 0.45, 4.9, 12.45, 1.4, "The shift", "Cutting carbon used to be largely voluntary. Now a tonne saved can become a certificate that is sold. The moment carbon becomes money, accountability becomes critical: measure it wrongly and the wrong company gets rewarded.", 14)
textbox(now, 0.45, 6.33, 12.45, 0.35, "Sources: World Bank, State and Trends of Carbon Pricing 2026; PIB, Government of India (January 2026); ICAP.", 10.5, False, INK, PP_ALIGN.CENTER, italic=True)
note(now, "Say: Until recently, cutting carbon was largely a voluntary effort. Now India has its own carbon credit trading scheme, and a tonne saved can be sold. The moment carbon becomes money, the number has to be provable. (Say 'largely' voluntary: the PAT scheme already had compulsory energy-efficiency targets.)")

fac = new_slide("THE ROOT CAUSE", "Why does the emission factor change at all?")
card(fac, 0.45, 1.35, 12.45, 1.15, "Emission factor  =  total CO2 from India's power plants  ÷  total electricity they produced", "If either number changes, the factor changes.", 14, 17)
card(fac, 0.45, 2.7, 6.15, 2.45, "1. A new year: the energy mix changes", ["More solar and wind  →  factor goes down", "Bad monsoon, less hydro, more coal  →  factor goes up", "CEA calculates a new factor every year"], 14.5, 16)
card(fac, 6.75, 2.7, 6.15, 2.45, "2. A past year: CEA revises it", ["Plant data arrives late or is corrected", "CEA changes its method", "Real example: FY2023-24 was published as 0.7275, later revised to 0.7272"], 14.5, 16)
card(fac, 0.45, 5.35, 12.45, 1.3, "What that does to a factory using 1,00,000 MWh, with no change at all", "At 0.7275: 72,750 tonnes of CO2.   At 0.6751 (FY2025-26): 67,510 tonnes.   5,240 tonnes 'reduced' without the factory doing anything.", 14.5, 15)
note(fac, "Say: The factor changes for two reasons. The energy mix changes every year, and CEA revises past years. Neither has anything to do with the factory, but both change the factory's carbon number. If asked whether CEA is wrong: no, revising is correct. The problem is software that overwrites the old value.")

fit = new_slide("WHERE WE FIT", "Where CarbonX fits in the system")
chain_ = ["Factory measures and reports", "Accredited verifier checks it", "BEE reviews, can order a re-check", "Credit certificate is issued", "Certificate is traded"]
help_ = ["Calculate, attach the bill, lock the factor version", "Trace every number, catch any edit", "Rebuild the report exactly as filed, even years later", "We do not issue credits", "We do not trade"]
for k, (a_, b_) in enumerate(zip(chain_, help_)):
    sh_ = card(fit, 0.45 + k * 2.52, 1.45, 2.4, 1.75, f"{k + 1}", a_, 13.5, 20)
    card(fit, 0.45 + k * 2.52, 3.4, 2.4, 1.85, "CarbonX" if k < 3 else "Not us", b_, 12.5, 14)
card(fit, 0.45, 5.45, 12.45, 1.2, "In one line", "We don't replace anyone. CarbonX is the evidence layer between the factory and the verifier, like the books and receipts behind an income tax audit.", 15)
note(fit, "Say: Three points of contact. Before filing, the factory uses us to calculate and attach proof. During verification, the verifier uses us to trace and check. After certification, if a credit is questioned, BEE can rebuild what was filed.")

deep = new_slide("TECHNICAL DEPTH", "More than a calculator: same answer in 2030")
grid_ = [["What could go wrong", "What we built", "Technique", "Subject"],
         ["New factor overwrites the old one", "Keep both, with the date we learned each", "Bitemporal database", "DBMS"],
         ["An old report picks up the new factor", "Every calculation is locked to the factor row it used", "Factor pinning, exact arithmetic", "DBMS"],
         ["Someone edits an old reading", "Each log entry carries the previous one's fingerprint", "SHA-256 hash chain", "DBMS"],
         ["kWh multiplied by a per-litre factor", "Refused before any number is produced", "Dimensional type checker", "ToC"],
         ["One credit used twice", "A used credit has no path back", "Finite automaton", "ToC"],
         ["Units typed wrongly from a bill", "Model suggests the value, a person confirms", "OCR + ranking model, held-out testing", "AI/ML"],
         ["Works in the demo, fails in an odd case", "Random edits and revisions, then compare byte for byte", "Property-based testing, 384 tests", "All"]]
tb_ = deep.shapes.add_table(len(grid_), 4, Inches(0.45), Inches(1.35), Inches(12.45), Inches(5.25)).table
for j, w_ in enumerate([3.45, 4.35, 3.45, 1.2]):
    tb_.columns[j].width = Inches(w_)
for i, row_ in enumerate(grid_):
    for j, v in enumerate(row_):
        c = tb_.cell(i, j)
        c.fill.solid()
        c.fill.fore_color.rgb = NAVY if i == 0 else (CARD if j == 2 else RGBColor(255, 255, 255))
        c.text_frame.word_wrap = True
        run(c.text_frame.paragraphs[0], v, 12.5, i == 0 or j == 2, RGBColor(255, 255, 255) if i == 0 else (RED if j == 2 else NAVY))
note(deep, "Say: The calculation is one line. The hard question is whether you get the same answer five years later, after the government has changed its data. A calculator tells you the answer today. We guarantee the same answer in 2030. Decide beforehand who answers DBMS, AI and ToC questions.")

# ---- order -------------------------------------------------------------------------------------------------
# old indexes: 0 title 1 outline 2 problem 3 timeline 4 system 5 pipeline 6 stack 7 db 8 verification 9 data/AI
# 10 history 11 repro 12 bills 13 thanks
by_title = {sh.text_frame.text: s for s in old for sh in s.shapes if sh.has_text_frame}
final = [old[0], now, big, fac, matter, fit, diff, how, deep, hist_fig,
         live, calc, pack, old[11], bills, bee, roll, impact, limits, nxt, old[13]]
for s in old[11].shapes:
    if s.has_text_frame:
        for p in s.text_frame.paragraphs:
            for r in p.runs:
                if r.text.strip() == "319":
                    r.text = "384"
                elif r.text.startswith("automated tests, CI green"):
                    r.text = "tests passed in CI on PostgreSQL 16 (run of 16 Dec)"
for s in old[13].shapes:
    if s.has_text_frame and s.text_frame.text.strip() == "Thank you":
        tf = s.text_frame
        p = tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        pPr = p._p.get_or_add_pPr(); pPr.append(pPr.makeelement(qn("a:buNone"), {}))
        run(p, "github.com/Shreyaskale7/CarbonX", 16, False, NAVY)

lst = prs.slides._sldIdLst
ids = {s.slide_id: el for s, el in zip(prs.slides, list(lst))}
keep = [s.slide_id for s in final]
for el in list(lst):
    lst.remove(el)
for sid in keep:
    lst.append(ids[sid])
for s in final:
    for sh in s.shapes:
        if sh.has_text_frame and re.fullmatch(r"[A-Z ]+\s+\d of \d", sh.text_frame.text):
            r0 = sh.text_frame.paragraphs[0].runs
            txt = re.sub(r"\s+\d of \d$", "", sh.text_frame.text)
            txt = {"PROJECT EXECUTION": "PROBLEM AND DESIGN", "PARTIAL RESULTS": "RESULTS"}.get(txt, txt)
            for r in r0[1:]:
                r.text = ""
            r0[0].text = txt
# drop the slides we did not keep (their parts stay in the package otherwise)
for s_id, el in ids.items():
    if s_id not in keep:
        prs.part.drop_rel(el.get(qn("r:id")))

OUT.mkdir(parents=True, exist_ok=True)
target = OUT / "CarbonX_EL_Final_Deck.pptx"
prs.save(target)
print("saved", target, len(prs.slides), "slides")
