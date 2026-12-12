"""Text normalisation shared by the keyword index and keyword queries.

The policies and the Guide write the same thing in different ways:
"twelve (12) months", "12 months", "twelve months"; "72-hour", "72 hours";
"Authorizations", "authorized". Keyword search only works if both sides
are reduced to the same tokens, so the index and every query go through
`tokens()` here.
"""
import re

import snowballstemmer

_NUM = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
_NUM.update({"thirty": 30, "forty": 40, "forty-five": 45, "fifty": 50, "sixty": 60,
             "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
             "twenty-one": 21, "twenty-four": 24, "twenty-eight": 28, "thirty-one": 31})
_NUMWORD = "|".join(sorted(map(re.escape, _NUM), key=len, reverse=True))

# "twelve (12)" -> "12"; then any remaining number word -> digits
_WORD_PAREN = re.compile(rf"\b(?:{_NUMWORD})\s*\((\d+)\)", re.I)
_WORD = re.compile(rf"\b({_NUMWORD})\b", re.I)

# policy ids (gg.1503, aa.1207a), APL-style numbers (25-008), plain numbers, words
_TOKEN = re.compile(r"[a-z]{2}\.\d{3,4}[a-z]?|\d+(?:-\d+)+|\d+(?:\.\d+)?|[a-z]+")

STOP = set("""a an and are as at be been being but by for from has have if in into is it its
of on or such that the their them then there these they this to was were which who whom
will with within any all each other than upon under""".split())


def numbers(text: str) -> str:
    text = _WORD_PAREN.sub(r"\1", text)
    return _WORD.sub(lambda m: str(_NUM[m.group(1).lower()]), text)


_STEMMER = snowballstemmer.stemmer("english")


def stem(w: str) -> str:
    """Snowball (Porter2) stemming, so authorize / authorized / authorization
    all become "author". Ids and numbers are left alone."""
    return _STEMMER.stemWord(w) if w.isalpha() else w


def tokens(text: str) -> list[str]:
    text = numbers(text.replace("’", "'").replace("–", "-").replace("—", "-")).lower()
    return [stem(t) for t in _TOKEN.findall(text) if t not in STOP]
