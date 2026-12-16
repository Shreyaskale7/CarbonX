"""Light-theme screenshots of the verifier's console for the report.

    python final_phase/light_shots.py   ->  final_phase/assets/light/*.png

The console's whole palette is six CSS variables, so they are overridden in the page; the app itself is not changed.
"""
import pathlib

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "final_phase" / "assets" / "light"
LIGHT = """:root { color-scheme: light !important; --canvas: #F3F5F9 !important; --surface: #FFFFFF !important; --ink: #17202E !important;
  --accent: #1D63C6 !important; --ok: #137F4C !important; --bad: #C0392B !important; }
.view { animation: none !important; }"""
VIEWS = {"Change log": "c_log", "Every figure": "c_figures", "BEE forms": "c_bee", "Factor history": "c_history", "How much it matters": "c_matters"}

OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 780}, device_scale_factor=2)
    pg.goto((ROOT / "src/carbonx/api/static/console.html").as_uri())
    pg.add_style_tag(content=LIGHT)
    pg.wait_for_timeout(900)
    pg.screenshot(path=str(OUT / "console_home.png"))
    for label, name in VIEWS.items():
        pg.get_by_text(label, exact=False).first.click()
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(900)
        pg.screenshot(path=str(OUT / f"{name}.png"))
    b.close()
print("ok")
