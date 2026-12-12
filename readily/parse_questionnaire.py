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


def parse(pdf: Path) -> list[dict]:
    doc = pymupdf.open(pdf)
    text = "\n".join(page.get_text() for page in doc)
    starts = list(QUESTION.finditer(text))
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
    nums = [q["n"] for q in out]
    if nums != list(range(1, len(nums) + 1)):
        raise SystemExit(f"question numbers are not 1..N in order: {nums}")
    return out


def main():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    qs = parse(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(qs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(qs)} questions -> {dst}; {sum(1 for q in qs if not q['reference'])} without a reference")


if __name__ == "__main__":
    main()
