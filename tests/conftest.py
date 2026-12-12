"""Shared helpers for the unit tests. The tests cover the free, deterministic parts
of the pipeline: nothing here calls the language model, loads the embedding model
or needs the network."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def clause(cid: str, text: str, **kw) -> dict:
    """A policy clause as search returns it, with the fields verdict.check reads."""
    policy = cid.split(":")[0]
    return {"id": cid, "text": text, "policy": policy, "title": f"{policy} title",
            "pages": [3, 3], **kw}


def element(text: str, status: str, clause_id: str = "", quote: str = "", **kw) -> dict:
    """One element of the model's answer, as the structured output gives it."""
    return {"element": text, "status": status, "clause_id": clause_id, "quote": quote,
            "note": "", "general": False, **kw}


def answer(elements: list[dict], verdict: str = "covered") -> dict:
    return {"verdict": verdict, "explanation": "test", "elements": elements}
