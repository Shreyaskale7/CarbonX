"""OCR an image or PDF page to line-grouped text with rapidocr (bundled models, no network).

    python scripts/ocr_to_text.py IN.(png|jpg|pdf) OUT.txt [--page N]
The text is for local evaluation only; originals and outputs live in git-ignored data/bills/.
"""
import argparse
from pathlib import Path

import fitz
from rapidocr_onnxruntime import RapidOCR


def lines(boxes: list[tuple[float, float, float, str]]) -> str:
    """Group word boxes (x0, y0, y1, text) into reading-order lines: same line if y-centres are within half a box height."""
    out: list[list[tuple[float, float, str]]] = []
    for x0, y0, y1, t in sorted(boxes, key=lambda b: (b[1] + b[2]) / 2):
        c, h = (y0 + y1) / 2, y1 - y0
        if out and abs(out[-1][0][1] - c) <= h / 2:
            out[-1].append((x0, c, t))
        else:
            out.append([(x0, c, t)])
    return "\n".join("  ".join(t for _, _, t in sorted(r)) for r in out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--page", type=int, default=0)
    a = ap.parse_args()
    src = Path(a.src)
    if src.suffix.lower() == ".pdf":
        pix = fitz.open(src)[a.page].get_pixmap(dpi=200)
        img = Path(a.out).with_suffix(".png")
        pix.save(img)
    else:
        img = src
    res, _ = RapidOCR()(str(img))
    boxes = [(min(p[0] for p in b), min(p[1] for p in b), max(p[1] for p in b), t) for b, t, _ in (res or [])]
    Path(a.out).write_text(lines(boxes), encoding="utf-8")
    print(a.out, len(boxes), "boxes")


if __name__ == "__main__":
    main()
