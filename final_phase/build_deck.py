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


def card(s, x, y, w, h, head, body, size=14, head_size=16.5):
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


# ---- new slides: points with a line of context, readable while presenting ----------------------------------
def points(s, items, x=0.6, y=1.3, w=12.1, size=19, gap=12):
    """items: a string is a red sub-heading, a (lead, context) pair is a bullet."""
    tf = textbox(s, x, y, w, 5.3).text_frame
    for i, it in enumerate(items):
        p_ = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p_.space_after = Pt(gap)
        if isinstance(it, str):
            p_.space_before = Pt(0 if i == 0 else 6)
            p_.space_after = Pt(gap * 0.5)
            run(p_, it, size + 1, True, RED)
        else:
            pPr = p_._p.get_or_add_pPr()
            pPr.set("marL", "285750")
            pPr.set("indent", "-285750")
            pPr.append(pPr.makeelement(qn("a:buChar"), {"char": "•"}))
            run(p_, it[0] + " ", size, True, NAVY)
            run(p_, it[1], size, False, INK)


def bullet_slide(kicker, title, items, say, size=19, gap=12):
    s = new_slide(kicker, title)
    points(s, items, size=size, gap=gap)
    note(s, say)
    return s


def table_slide(s, grid, widths, size, hot):
    tb_ = s.shapes.add_table(len(grid), len(widths), Inches(0.45), Inches(1.35), Inches(12.45), Inches(5.0)).table
    for j, w_ in enumerate(widths):
        tb_.columns[j].width = Inches(w_)
    for i, row_ in enumerate(grid):
        for j, v in enumerate(row_):
            c = tb_.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = NAVY if i == 0 else RGBColor(255, 255, 255)
            c.text_frame.word_wrap = True
            run(c.text_frame.paragraphs[0], v, size, i == 0 or j == hot, RGBColor(255, 255, 255) if i == 0 else (RED if j == hot else NAVY))


textbox(old[0], 0.95, 6.55, 11.5, 0.4, "EL Final Phase  |  SUSTAIN-A-THON 2026  |  SDG 13: Climate Action", 13, True, RED)

now = bullet_slide("WHY NOW", "Carbon now has a price", [
    ("It used to be largely voluntary.", "Cutting carbon was something most companies reported or promised. Now a tonne saved can become a certificate and be sold."),
    ("This is a global shift.", "About 29% of world emissions are under a carbon price, through 87 policies, which raised $107 billion for governments in 2025."),
    ("India has joined it.", "Law amended in 2022, Carbon Credit Trading Scheme notified in June 2023, first emission targets in October 2025."),
    ("It is already at scale.", "By January 2026, about 490 industrial units have targets, and about 740 will once all nine sectors are in."),
    ("So accountability becomes critical.", "The moment carbon becomes money, a wrong number means the wrong company gets rewarded."),
    ("Sources:", "World Bank, State and Trends of Carbon Pricing 2026; PIB, Government of India (Jan 2026); ICAP."),
], "Open with: the moment carbon becomes money, the number has to be provable. Say 'largely' voluntary, because the PAT scheme already had compulsory energy-efficiency targets.", 17.5, 8)

india = bullet_slide("THE MARKET", "India's carbon market, in numbers", [
    ("Coverage today:", "about 490 industrial units emitting roughly 477 million tonnes of CO2e, growing to about 740 units and 700+ million tonnes."),
    ("Market size:", "India's carbon credit market is estimated at $5.9 billion in 2026 and projected to reach $66.8 billion by 2033."),
    ("Growth rate:", "about 41.4% a year (CAGR, 2026 to 2033). This estimate covers compliance and voluntary credits together."),
    ("Verification market:", "globally about $332 million in 2025 for credit validation, verification and certification, growing about 18.8% a year. No reliable India-only figure is published yet."),
    ("India is just starting:", "BEE granted its first carbon verifier accreditations in February 2026. Verification capacity is new, which is where our tool helps."),
    ("Sources:", "PIB (Jan 2026); Carboned (coverage); Coherent Market Insights (market, growth); Fortune Business Insights (verification); Credence Research (accreditation)."),
], "Say 'estimated' and 'projected' for the market numbers, they come from market research firms and other firms give different figures. If asked for India's verification market size: there is no reliable published number yet, because accreditation only began this year.", 16.5, 8)

big = bullet_slide("THE PROBLEM", "How big is this problem?", [
    ("Calculating carbon is easy, proving it is hard.", "The formula is electricity used x emission factor. The auditor's question is: which bill, which factor, which version, and was it changed?"),
    ("The evidence is scattered.", "Bills, meter readings, Excel files and emails. A verifier rebuilds the chain by hand."),
    ("The government's own data moves.", "CEA has published 23 versions of the grid emission factor data since 2006, and it revises past years."),
    ("The rule can be read two ways.", "BEE says use the 'latest' factor. For FY2025-26, two honest readings of 'latest' differ by 4.87%."),
    ("And the stakes are real.", "700+ million tonnes of CO2 come under the scheme, and a plant that misses its target pays twice."),
    ("It will only grow.", "Targets tighten over time and more sectors are being added, so more plants will face the same question every year."),
], "Do not read the slide. Say the bold line, then one example.")

fac = bullet_slide("THE ROOT CAUSE", "Why does the emission factor change?", [
    ("What it is:", "total CO2 from India's power plants divided by the total electricity they produced."),
    ("Reason 1, a new year.", "The energy mix changes. More solar and wind pushes the factor down. A bad monsoon means less hydro and more coal, which pushes it up."),
    ("Reason 2, a revised year.", "Plant data arrives late or is corrected, or CEA changes its method. FY2023-24 was published as 0.7275 and later revised to 0.7272."),
    ("What it does to a factory:", "using 1,00,000 MWh, it shows 72,750 tonnes at 0.7275 and 67,510 tonnes at 0.6751."),
    ("The catch:", "that is 5,240 tonnes 'reduced' without the factory doing anything at all."),
    ("So the version must be recorded.", "Unless a report says which factor and which version it used, nobody can tell a real cut from a grid effect."),
], "If asked whether CEA is doing something wrong: no, revising is correct. The problem is software that overwrites the old value.")

sig = bullet_slide("SIGNIFICANCE", "Why is this problem significant?", [
    ("Because the number is now money.", "It decides whether a company earns credits it can sell, or has to buy credits and risk a double penalty."),
    ("A small error is a big amount.", "Just 1% of the 477 million tonnes covered today is 4.77 million tonnes. At an indicative $10 a tonne, that is about $48 million resting on a measurement error."),
    ("It can be unfair.", "Two identical factories can get opposite results, one rewarded and one penalised, only because a different emission factor was used."),
    ("It can reward no real effort.", "When the grid gets cleaner, a factory's number falls by itself. Without separating that out, credits can go to a company that did nothing."),
    ("And it can break the market.", "A credit is valuable only if buyers believe a tonne was really saved. Once that trust goes, the price goes with it."),
], "Say the 4.77 million tonne line slowly. The $10 price is an indicative estimate, say so if asked.", 18.5, 10)

wrong = bullet_slide("THE GAP", "What goes wrong in industry today?", [
    ("It is done in spreadsheets.", "A person copies units from bills and multiplies by a factor in a cell. One wrong cell changes the whole report."),
    ("The wrong number gets picked from the bill.", "A bill prints kWh, kVAh, kVA and rupees side by side. On one real bill, using kVAh instead of kWh overstates emissions by 1.89%."),
    ("The factor version is not recorded.", "The sheet says 0.71, but not which CEA release it came from, and CEA has published 23 versions."),
    ("Old reports get silently changed.", "Update the factor for this year and last year's filed figure changes with it."),
    ("Edits leave no trace.", "If someone lowers a reading before an audit, the file looks exactly as clean as before."),
    ("Evidence is rebuilt at the last minute.", "Before verification, teams spend their time hunting through emails for the bill behind each number."),
], "Each point here is one thing CarbonX fixes. You can point back to this slide during the demo.", 17, 7)

already = bullet_slide("THE OBVIOUS QUESTION", "BEE and trading exist. So why us?", [
    ("BEE decides the rules and issues the certificate.", "But it issues it on the basis of a number the factory calculated and submitted."),
    ("The exchanges trade the certificate.", "They match a buyer and a seller. They do not check how the tonne behind it was calculated."),
    ("The verifier checks the report.", "But they work from whatever files the factory hands over, at one point in time."),
    ("So nobody in the chain owns the evidence.", "The link from a bill, to a factor version, to the filed number is still kept in Excel and email."),
    ("That is our layer.", "We don't issue, we don't trade, we don't verify. We make sure the number going into all three can be proved."),
    ("In one line:", "BEE decides who gets a credit, the exchange decides its price, CarbonX shows why the number is true."),
], "This is the most important answer in the deck. Analogy: the stock exchange trades shares, but companies still need accounting software and audited books.", 17, 7)

matter = new_slide("WHY IT MATTERS", "Same plant, three different answers")
picture(matter, "report/three_readings.png", 2.45, 1.2, w=8.4)
points(matter, [("Nothing changed at the plant.", "Same machines, same electricity. Only the factor that was picked is different."),
                ("So a lazy plant can look good and a hard-working one can look bad.", "(Percentages apply to the Scope 2, grid electricity, part.)")], y=5.5, size=15.5, gap=3)
note(matter, "This is the slide to slow down on.")

fit = new_slide("WHERE WE FIT", "The system today vs with CarbonX")
picture(fit, "deck/fit.png", 0.72, 1.17, h=5.55)
note(fit, "Say: We don't replace anyone. The factory, the verifier and BEE all stay. We come in as the evidence layer between the factory and the verifier. Then walk through the four blue points: before filing, during verification, at BEE, years later. We don't issue credits and we don't trade.")

diff = new_slide("WHAT IS DIFFERENT", "How we are different")
table_slide(diff, [["", "Excel and email", "Commercial carbon software", "CarbonX"],
    ["Calculates emissions", "Yes", "Yes", "Yes"],
    ["Links a number to its bill", "By hand", "Often yes", "Yes, with a fingerprint"],
    ["Built around India's CEA factor history", "No", "Not typically the focus", "Yes: 23 versions, cell by cell"],
    ["Rebuild an old report after a revision", "Usually not", "Varies, hard to check", "Yes, identical to the byte, tested"],
    ["Tells you when the rule decides pass or fail", "No", "Not that we found", "Yes, computed exactly"],
    ["Outsider can check it without the tool", "No", "Usually needs the platform", "Yes, one zip and one script"]], [3.55, 2.75, 3.0, 3.15], 15.5, 3)
note(diff, "If they say platforms already exist, agree. They tell you the number. We tell you where it came from, and whether another reading of the rule would change it.")

how = new_slide("OUR SOLUTION", "How CarbonX works, in six steps")
picture(how, "report/overview.png", 1.3, 1.3, w=10.75)
note(how, "30 seconds. Collect the bills, fingerprint them, choose the factor, calculate, lock the report, share it with the verifier.")

deep = new_slide("TECHNICAL DEPTH", "More than a calculator: same answer in 2030")
table_slide(deep, [["What could go wrong", "What we built", "Technique"],
    ["New factor overwrites the old one", "Keep both, with the date we learned each", "Bitemporal versioning"],
    ["An old report picks up the new factor", "Every calculation is locked to the factor row it used", "Factor pinning"],
    ["Someone edits an old reading", "Each log entry carries the previous one's fingerprint", "SHA-256 hash chain"],
    ["A scanned bill has no readable text", "The page image is converted into words and numbers", "OCR"],
    ["A bill has dozens of numbers", "A model scores each one and picks the units consumed", "Logistic-regression ranking model"],
    ["The model is unsure or wrong", "Low-confidence values go to a person before they count", "Confidence score + human review"],
    ["Works in the demo, fails in real life", "Random edits for the records; unseen customers for the model", "Property-based and held-out testing"]], [3.55, 5.15, 3.75], 14.5, 2)
note(deep, "Say: the calculation is one line. The hard question is whether you get the same answer five years later, after the government has changed its data.")

hist_fig = new_slide("KEY FINDING", "Who decides: the plant or the rule?")
picture(hist_fig, "window_vs_share.png", 0.3, 1.45, w=6.6)
points(hist_fig, [("The idea:", "check the plant against every reasonable reading of BEE's rule."),
    ("Passes under all of them?", "Then it has passed for sure."),
    ("Fails under all of them?", "Then it has failed for sure."),
    ("In between?", "Then the rule is deciding, not the plant. That is the blue band."),
    ("The band gets wider", "as the plant buys more of its energy from the grid: 0.72 points at a 10% share, for a 1% target.")], x=7.1, y=1.45, w=5.9, size=16.5)
note(hist_fig, "This is our main research result. Assumes the real reduction is uniform across fuel and electricity.")

live = new_slide("THE PRODUCT", "What the verifier sees")
picture(live, "light/c_matters.png", 0.35, 1.45, w=7.5)
points(live, [("Drag the plant's real reduction.", "The bar moves from fail, to 'depends on the rule', to pass."),
    ("See each reading's verdict", "side by side, instead of one number with no explanation."),
    ("Works offline.", "It is a single file, so we can show it live without wifi.")], x=8.05, y=1.55, w=4.95, size=16.5)
note(live, "Switch to the live app here. Demo: slider, Every figure, then Change log: Verify the chain, Rewrite it, Restore.")

calc = new_slide("FOR INDUSTRY", "Bring your bills: your reduction, split in two")
picture(calc, "calc_split.png", 0.35, 1.45, w=7.0)
points(calc, [("Enter your electricity bills.", "It runs in the browser and nothing is uploaded."),
    ("Get your emissions", "with the CEA version and file cell behind every factor."),
    ("See what was really you.", "In this example emissions fell 14.5%: 75% from using less energy, 25% only because the grid got cleaner."),
    ("Scope:", "electricity and on-site fuels. Decision support, not certification.")], x=7.6, y=1.55, w=5.4, size=16.5)

pack = bullet_slide("FOR THE VERIFIER", "An evidence pack anyone can check", [
    ("One zip file", "with the report, every calculation, the factor used and drafts of BEE's Form I and Form A."),
    ("Every file has a fingerprint,", "listed in a manifest inside the pack."),
    ("A small script re-checks it.", "It recomputes the fingerprints and the sums, and needs nothing from us to run."),
    ("Change one character and it fails,", "naming the file that was altered."),
    ("What it does not prove:", "that the original bill was genuine. That remains the verifier's job."),
    ("Why it matters:", "the verifier does not have to trust CarbonX or our team. They only have to run the check."),
], "Use this if they ask how a verifier can trust your tool. Answer: they don't have to.")

repro = bullet_slide("TESTING", "How we know it works", [
    ("384 automated tests,", "run on every change we push to GitHub."),
    ("The main promise is tested directly.", "We file a report, revise the factor, correct a reading with a back date, then rebuild the report: identical, character for character."),
    ("We try to break it at random.", "Property-based testing generates thousands of sequences of edits and revisions. It found a real timing bug, which we fixed."),
    ("Every factor can be checked by hand.", "Each value points to the cell it came from in CEA's own file."),
    ("We checked a real bill end to end.", "A college's published bill: 1,215 kWh, giving 0.87 tonnes of CO2."),
    ("We cross-check the two front ends.", "The calculations shown in the browser are tested against the same results from the Python code."),
], "This is the answer to: how do you know what you are doing is correct?")

bills = bullet_slide("BILL READING", "Reading bills: it suggests, a person confirms", [
    ("The task:", "a bill has dozens of numbers, such as kVA, charges and tax. Only one is the units consumed."),
    ("The method:", "OCR for scans, then a logistic-regression model ranks every number on the page. We test on customers it has never seen."),
    ("What works:", "11 of 11 digital PDF bills read correctly."),
    ("What doesn't yet:", "only 8 of 29 scanned bills read correctly."),
    ("How we handle that:", "the AI only proposes a value. Nothing is counted until a person has confirmed it."),
    ("Privacy:", "personal details are removed from a bill before it is stored, and no raw bills are kept in our public code."),
], "Say the weak number yourself before they find it.")

bee = bullet_slide("FOR THE REGULATOR", "How this can help BEE", [
    ("Close the gap in the rule.", "Naming the CEA version to use for each compliance year would give every plant the same treatment."),
    ("Test a rule before notifying it.", "Run a proposed wording against real CEA history and see how much it moves outcomes."),
    ("Standardise what plants submit.", "One evidence pack format, with the factor version stated."),
    ("Make verification faster and more consistent.", "Agencies check the same way and spend their time on the risky numbers."),
    ("Settle disputes years later.", "If a credit is questioned in 2030, rebuild exactly what was filed."),
    ("Build trust in the market.", "Buyers will pay for Indian credits only if they believe the tonne behind each certificate was really saved."),
], "These are ways BEE could use it. We are not working with BEE and we are not accredited.")

roll = bullet_slide("ROLLOUT", "How we take this into industry", [
    ("Now:", "working prototype and a free bills calculator online."),
    ("0 to 6 months:", "pilot with one plant and one verifier, running beside their spreadsheet. Measure hours saved and errors caught."),
    ("6 to 18 months:", "one sector cluster of 10 to 20 plants, with notified targets loaded."),
    ("After 18 months:", "offer it to verification agencies, and propose the evidence pack to BEE as a format."),
    ("Who pays:", "free for colleges and small units, subscription for plants, licence for agencies."),
    ("Why a plant says yes:", "a missed target costs twice, and preparing evidence through the year is cheaper than rebuilding it at the end."),
], "Call it a plan. No pilot has been signed yet.", 17.5, 8)

impact = bullet_slide("IMPACT", "Who benefits, and the SDG 13 link", [
    ("The factory", "sees a penalty coming months early, while there is still time to act."),
    ("The verifier", "traces a number in a few clicks instead of days of searching."),
    ("The government", "gets the same result for the same plant, and evidence when there is a dispute."),
    ("The climate:", "a credit goes to someone who actually reduced emissions, not someone who got lucky because the grid got cleaner."),
    ("Smaller organisations", "like colleges, hospitals and MSMEs get a free, sourced estimate of their electricity emissions."),
    ("SDG 13, Target 13.2:", "integrating climate measures into national policy. The trading scheme is that measure, and it depends on numbers that can be trusted."),
], "End on the climate line. That is the impact in one sentence.")

limits = bullet_slide("LIMITATIONS", "What we do not claim", [
    ("We are not a verifier.", "This is a research prototype for decision support. It is not accredited and issues no certificate."),
    ("The demo factory is synthetic.", "We have not run it on a real company's full report yet."),
    ("Real targets are not loaded.", "Credit examples use fictional targets."),
    ("The factor effect is on Scope 2 only.", "In cement or steel, fuel and process emissions dominate, so the effect on their total is smaller."),
    ("Tamper-evident, not tamper-proof.", "It shows that something was changed. It is not a blockchain."),
    ("Scanned bills are still a weak spot.", "That is why a human confirms every value, and why improving it is one of our next steps."),
], "The rubric gives marks for acknowledging limitations. Say these confidently.")

nxt = bullet_slide("NEXT STEPS", "What we do next, including the paper", [
    ("Pilot", "with one plant and one accredited verifier, and change whatever they find unclear."),
    ("More real bills,", "with consent, to improve and properly measure reading of scanned bills."),
    ("Official targets:", "load the notified targets and baselines, sector by sector."),
    ("Open dataset:", "publish the factor registry with a DOI once CEA replies to our permission request."),
    ("Paper:", "IEEE-format draft is ready. Targeting IEEE TENSYMP 2027, deadline 7 January. A Q1 journal version follows the pilot."),
    ("How we will measure the pilot:", "hours to prepare a report, share of numbers with evidence attached, and errors caught before submission."),
], "This also answers the rubric's paper and publication criterion.")

# ---- order -------------------------------------------------------------------------------------------------
# old indexes: 0 title 1 outline 2 problem 3 timeline 4 system 5 pipeline 6 stack 7 db 8 verification 9 data/AI
# 10 history 11 repro 12 bills 13 thanks
by_title = {sh.text_frame.text: s for s in old for sh in s.shapes if sh.has_text_frame}
final = [old[0], now, india, big, sig, wrong, fac, matter, already, fit, diff, how, deep, hist_fig,
         live, calc, pack, repro, bills, bee, impact, old[13]]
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
