"""Reads the DHCS Regulatory Questionnaire PDF into one record per question:
number, text, and the APL pages it references. Local and free.

    python -I readily/parse_questionnaire.py "../Regulatory Questionnaire.pdf" data/questionnaire/questions.json
"""
import json, re, sys
from pathlib import Path

import pymupdf

QUESTION = re.compile(r"^\s*(\d{1,3})\.\s+(Does|Do|Is|Are|Has|Have|Will|Can|Did)\b", re.M)
REFERENCE = re.compile(r"\(Reference:\s*([^)]*)\)", re.S)
FORM_NOISE = re.compile(r"^\s*(Yes|No|Citation:|Rev\. \d\d/\d{4}|Page \d+ of \d+)\s*$", re.M)


EXAMPLE = '"1. Does the P&P state …?"'


def parse(pdf: Path) -> list[dict]:
    """Raises ValueError with a message for Alex when the PDF cannot be read as a questionnaire."""
    doc = pymupdf.open(stream=Path(pdf).read_bytes(), filetype="pdf")  # read into memory: no open file left behind
    if doc.needs_pass:
        raise ValueError("The PDF is password-protected. Save a copy without the password and upload that.")
    text = "\n".join(page.get_text() for page in doc)
    if not text.strip():
        raise ValueError("The PDF has no text to read. It may be a scan (pictures of pages); "
                         "upload a PDF whose text can be selected.")
    starts = list(QUESTION.finditer(text))
    if not starts:
        raise ValueError(f"No numbered questions were found. Each question should start like {EXAMPLE}")
    out = []
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        block = text[m.start():end]
        ref = REFERENCE.search(block)
        body = block[:ref.start()] if ref else block
        body = FORM_NOISE.sub("", body)
        body = re.sub(r"^\s*\d{1,3}\.\s+", "", body)
        body = re.sub(r"\s+", " ", body).strip()
        out.append({
            "n": int(m.group(1)),
            "text": body,
            "reference": re.sub(r"\s+", " ", ref.group(1)).strip() if ref else "",
        })
    check_numbering(out, text[starts[-1].end():])
    return out


def check_numbering(qs: list[dict], after_last: str = "") -> None:
    """Questions must run 1..N. A question that starts with a word the parser does not know
    ("5. Please describe …") is not found, so it ends up inside the one before it: that shows
    as a gap, or, for the last question, as the next number in the text after the last question."""
    nums = [q["n"] for q in qs]
    expect = list(range(1, len(nums) + 1))
    hint = (f"Each question should start like {EXAMPLE}; one that starts with another word "
            "(\"Please describe …\") is not recognised.")
    if nums != expect:
        if nums == sorted(set(nums)) and nums[0] == 1:
            gap = next(a for a, b in zip(nums, nums[1:]) if b != a + 1)
            raise ValueError(f"Question {gap + 1} was not found (after {gap} comes "
                             f"{nums[nums.index(gap) + 1]}). {hint}")
        shown = ", ".join(map(str, nums[:12])) + (" …" if len(nums) > 12 else "")
        raise ValueError(f"The numbered lines do not run 1, 2, 3 … in order (found {shown}), so this "
                         f"does not look like a questionnaire. {hint}")
    last = qs[-1]
    extra = re.search(rf"(?<![\d.]){last['n'] + 1}\.\s+[A-Z]\w*", after_last)
    if extra:
        raise ValueError(f"Question {last['n']} seems to also hold question {last['n'] + 1} "
                         f"(\"{extra.group(0)} …\"). {hint}")


def main():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    qs = parse(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(qs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(qs)} questions -> {dst}; {sum(1 for q in qs if not q['reference'])} without a reference")


if __name__ == "__main__":
    main()
