"""Policies tab: a table is drawn as a grid only while its search pieces still read as they did
when the grid was saved; otherwise the plain clause text is shown. Free and offline."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
import policies_app as pa  # noqa: E402
from split_policies import text_sha  # noqa: E402

ROWS = [["Routine Home Care", "Notify within 30 days"], ["Respite Care", "Up to 5 days"]]
CHUNKS = [{"id": "GG.1503:II.F.3.¶1(table)#1", "text": "Routine Home Care | Notify within 30 days"},
          {"id": "GG.1503:II.F.3.¶1(table)#2", "text": "Respite Care | Up to 5 days"}]


def grid() -> dict:
    return {"label": "II.F.3.¶1(table)", "page": 3, "header": ["Level of Care", "Notification"],
            "rows": ROWS, "pieces": [{"id": c["id"], "rows": [i], "sha": text_sha(c["text"])}
                                     for i, c in enumerate(CHUNKS)]}


def test_grid_is_shown_while_the_text_matches(monkeypatch):
    monkeypatch.setattr(pa, "tables", lambda: {"GG.1503": [grid()]})
    [t] = pa._tables_of("GG.1503", CHUNKS)
    assert t["header"] == ["Level of Care", "Notification"] and t["rows"] == ROWS
    assert [x["rows"] for x in t["pieces"]] == [[0], [1]]
    assert all("sha" not in x for x in t["pieces"])      # the page needs ids and rows only


def test_grid_is_hidden_once_a_piece_changed_or_went(monkeypatch):
    monkeypatch.setattr(pa, "tables", lambda: {"GG.1503": [grid()]})
    reworded = [CHUNKS[0], {**CHUNKS[1], "text": "Respite Care | Up to 7 days"}]
    assert pa._tables_of("GG.1503", reworded) == []
    assert pa._tables_of("GG.1503", CHUNKS[:1]) == []
    assert pa._tables_of("GG.1354", CHUNKS) == []      # a policy with no tables
