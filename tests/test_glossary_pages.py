"""A glossary table that runs over several pages repeats its header row on each page. The
header is not a term, and the rows continued after it belong to the term before the page break.
GG.1510's "Covered Services" runs from page 15 to page 17 under "Term | Definitions" headers;
before, the header became a term named "Term" that took the rest of the definition with it."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
from split_policies import glossary_header, split_policy  # noqa: E402

GG1510 = Path(__file__).resolve().parent / "fixtures" / "GG.1510_20250214.pdf"


@pytest.mark.parametrize("row, is_header", [
    (["Term", "Definition"], True),
    (["Term", "Definitions"], True),
    (["Term", "Definitions", "", ""], True),        # a page whose table has extra empty columns
    (["TERM", " Definitions "], True),
    (["Term", "Definitions authorizing the Medi-Cal managed care program"], False),
    (["", "authorizing the Medi-Cal managed care program"], False),
    (["Term Limit", "A limit on how long ..."], False),
])
def test_glossary_header(row, is_header):
    assert glossary_header(row) is is_header


@pytest.fixture(scope="module")
def glossary():
    _, chunks, _ = split_policy(GG1510)
    return [c for c in chunks if c["kind"] == "definition"]


def test_the_repeated_header_is_not_a_term(glossary):
    assert not [c for c in glossary if c["text"].split(":")[0].strip().lower() == "term"]


def test_a_definition_continues_across_pages(glossary):
    terms = [c["text"].split(":")[0] for c in glossary]
    cs = glossary[terms.index("Covered Services")]
    assert (cs["page_start"], cs["page_end"]) == (15, 17)
    assert "authorizing the Medi-Cal managed care program" in cs["text"]           # page 16
    assert "12. State Supported Services; 13. Targeted Case Management" in cs["text"]   # page 17
    assert cs["text"].rstrip().endswith("in accordance with DHCS APL 22-012.")
    # the next term starts after it, on page 17
    nxt = glossary[terms.index("Covered Services") + 1]
    assert nxt["text"].startswith("Designee:") and nxt["page_start"] == 17
    assert len(glossary) == 22
