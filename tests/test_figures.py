"""A picture or diagram in a P&P is named in a warning, since Reed reads only the text; the logo,
see-through watermarks, ruled tables, rules and tick boxes are not. Free and offline: PDFs made here."""
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
from split_policies import figure_warning, read_pdf  # noqa: E402


def make(tmp_path, *draw) -> Path:
    """One page per function; each draws on its page. Every page carries a line of text."""
    doc = pymupdf.open()
    for fn in draw:
        pg = doc.new_page()
        pg.insert_text((72, 400), "A. CalOptima Health shall notify the Member within five days.", fontsize=11)
        fn(pg)
    f = tmp_path / "policy.pdf"
    doc.save(f)
    return f


def figures(f: Path) -> dict:
    return read_pdf(f)[3]


def picture(pg, rect=pymupdf.Rect(100, 450, 300, 600)):
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 60, 40), False)
    pix.clear_with(90)
    pg.insert_image(rect, pixmap=pix)


def flowchart(pg):
    for y in (450, 540, 630):
        pg.draw_rect(pymupdf.Rect(200, y, 380, y + 50), color=(0, 0, 0))
        pg.insert_text((210, y + 30), "Step", fontsize=10)
    pg.draw_line((290, 500), (290, 540), color=(0, 0, 0))
    pg.draw_line((290, 590), (290, 630), color=(0, 0, 0))


def watermark(pg):
    pg.draw_rect(pymupdf.Rect(100, 200, 450, 550), color=None, fill=(0.75, 0.75, 0.75), fill_opacity=0.5)


def ruled_table(pg):
    for r in range(3):
        for c in range(3):
            x, y = 72 + c * 150, 450 + r * 26
            pg.draw_rect(pymupdf.Rect(x, y, x + 150, y + 26), color=(0, 0, 0))
            pg.insert_text((x + 4, y + 17), f"cell {r}{c}", fontsize=10)


def small_marks(pg):
    pg.draw_line((72, 420), (540, 420), color=(0, 0, 0))             # a rule under a heading
    pg.draw_rect(pymupdf.Rect(72, 440, 82, 450), color=(0, 0, 0))   # a tick box


def nothing(pg):
    pass


def test_a_picture_and_a_flowchart_are_found_on_their_pages(tmp_path):
    f = make(tmp_path, nothing, picture, flowchart)
    assert figures(f) == {2: ["picture"], 3: ["diagram"]}
    note = figure_warning(figures(f))
    assert "a picture on page 2 and a diagram on page 3" in note and "check those pages yourself" in note


def test_logo_watermark_table_and_small_marks_are_not_figures(tmp_path):
    logo = lambda pg: picture(pg, pymupdf.Rect(48, 50, 200, 100))  # noqa: E731
    f = make(tmp_path, logo, watermark, ruled_table, small_marks, nothing)
    assert figures(f) == {}
    assert figure_warning({}) is None


def test_pages_are_listed_in_plain_words():
    assert "a diagram on pages 2, 4 and 7." in figure_warning({2: ["diagram"], 4: ["diagram"], 7: ["diagram"]})
    assert "a picture on pages 1 and 3 and a diagram on page 3." in figure_warning(
        {1: ["picture"], 3: ["picture", "diagram"]})
