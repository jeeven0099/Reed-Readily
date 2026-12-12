"""Text normalisation shared by the keyword index and keyword queries.

The policies and the Guide write the same thing in different ways:
"twelve (12) months", "12 months", "twelve months"; "72-hour", "72 hours";
"Authorizations", "authorized". Keyword search only works if both sides
are reduced to the same tokens, so the index and every query go through
`tokens()` here.
"""
import re

import snowballstemmer

_UNITS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
          "fourteen fifteen sixteen seventeen eighteen nineteen").split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_VALUE = {w: i for i, w in enumerate(_UNITS)} | {w: 20 + 10 * i for i, w in enumerate(_TENS)}


def _alt(words):
    return "|".join(sorted(words, key=len, reverse=True))


# one number written in words: "seventy-two", "one hundred twenty", "three hundred and
# sixty-five", "one hundred fifty thousand", or a bare "hundred". Tens and units join
# only with a hyphen ("twenty-four"); "twenty four" stays two numbers.
_END = r"(?![a-z])"
_SMALL = rf"(?:(?:{_alt(_TENS)})\s*-\s*(?:{_alt(_UNITS[1:10])}){_END}|(?:{_alt(_TENS)}){_END}|(?:{_alt(_UNITS)}){_END})"
_HUNDREDS = rf"{_SMALL}\s+hundred{_END}(?:(?:\s+and\s+|\s*-\s*|\s+){_SMALL})?"
_UPTO999 = rf"(?:{_HUNDREDS}|{_SMALL})"
_PHRASE = rf"\b(?:{_UPTO999}(?:\s+thousand{_END}(?:(?:\s+and\s+|\s+){_UPTO999})?)?|hundred{_END})"

# "seventy-two (72)" -> "72" (the digits win); then any other number in words -> digits
_WORD_PAREN = re.compile(rf"{_PHRASE}\s*\((\d[\d,]*)\)", re.I)
_WORD = re.compile(_PHRASE, re.I)


def _value(phrase: str) -> int:
    total = current = 0
    for w in re.findall(r"[a-z]+", phrase.lower()):
        if w == "hundred":
            current = (current or 1) * 100
        elif w == "thousand":
            total, current = total + (current or 1) * 1000, 0
        elif w != "and":
            current += _VALUE[w]
    return total + current


# policy ids (gg.1503, aa.1207a), APL-style numbers (25-008), plain numbers, words
_TOKEN = re.compile(r"[a-z]{2}\.\d{3,4}[a-z]?|\d+(?:-\d+)+|\d+(?:\.\d+)?|[a-z]+")

STOP = set("""a an and are as at be been being but by for from has have if in into is it its
of on or such that the their them then there these they this to was were which who whom
will with within any all each other than upon under""".split())


def numbers(text: str) -> str:
    text = _WORD_PAREN.sub(lambda m: m.group(1).replace(",", ""), text)
    return _WORD.sub(lambda m: str(_value(m.group(0))), text)


_STEMMER = snowballstemmer.stemmer("english")


def stem(w: str) -> str:
    """Snowball (Porter2) stemming, so authorize / authorized / authorization
    all become "author". Ids and numbers are left alone."""
    return _STEMMER.stemWord(w) if w.isalpha() else w


def tokens(text: str) -> list[str]:
    text = numbers(text.replace("’", "'").replace("–", "-").replace("—", "-")).lower()
    return [stem(t) for t in _TOKEN.findall(text) if t not in STOP]
