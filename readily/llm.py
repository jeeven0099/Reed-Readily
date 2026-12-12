"""The only place that calls the language model behind Reed. Every call:
  * asks for JSON matching a schema (structured outputs),
  * caches the fixed instructions (system prompt) so repeated calls pay less for them,
  * is saved on disk by a hash of the request, so re-running the same request is free,
  * is appended to a cost ledger (data/llm/ledger.jsonl) with its token counts and price.

The key: API_KEY (or ANTHROPIC_API_KEY) from readily-module-2/.env, or else from
the earlier readily-module/.env. It is never printed.

Model tiers are named without the provider prefix everywhere else (sonnet-5-5,
haiku-5-5, opus-5-5); api_model() adds it only when a request is sent.
"""
from __future__ import annotations

import hashlib, json, os, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "llm" / "responses"
LEDGER = ROOT / "data" / "llm" / "ledger.jsonl"
MAX_TOKENS = 16000

# USD per million tokens (Anthropic's published API prices). Cache writes
# (5-minute) cost 1.25x the input price.
PRICES = {
    "opus-5-5": {"in": 4.00, "out": 20.00, "cache_read": 0.20},
    "sonnet-5-5": {"in": 2.00, "out": 10.00, "cache_read": 0.10},
    "haiku-5-5": {"in": 0.10, "out": 0.50, "cache_read": 0.01},
}


def cost(model: str, u: dict) -> float:
    p = PRICES[model]
    return ((u.get("input_tokens") or 0) * p["in"]
            + (u.get("cache_creation_input_tokens") or 0) * p["in"] * 1.25
            + (u.get("cache_read_input_tokens") or 0) * p["cache_read"]
            + (u.get("output_tokens") or 0) * p["out"]) / 1e6


def _load_key():
    if os.environ.get("ANTHROPIC_API_KEY"):
        return
    for env in (ROOT / ".env", ROOT.parent / "readily-module" / ".env"):
        if not env.exists():
            continue
        for line in env.read_text(encoding="utf-8").splitlines():
            k, _, v = line.partition("=")
            if k.strip() in ("API_KEY", "ANTHROPIC_API_KEY") and v.strip().strip("'\""):
                os.environ["ANTHROPIC_API_KEY"] = v.strip().strip("'\"")
                return
    raise SystemExit("No key: put API_KEY=... in readily-module-2/.env")


API_PREFIX = "claude-"   # the API's model ids are this prefix + the tier name


def api_model(tier: str) -> str:
    return API_PREFIX + tier


class Reed:
    """Reed Readily's model client: one tier (see PRICES) at one effort level."""

    def __init__(self, model: str = "opus-5-5", effort: str = "medium"):
        if model not in PRICES:
            raise SystemExit(f"unknown price for {model}")
        self.model, self.effort = model, effort
        self._client = None
        self.spent = 0.0

    def call(self, step: str, system: str, user: str, schema: dict) -> dict:
        """One request; returns {"parsed", "usage", "cost_usd", "cached"}."""
        # the API id goes into the hash, so responses cached before the rename still match
        request = {"model": api_model(self.model), "effort": self.effort, "system": system,
                   "user": user, "schema": schema}
        key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()[:20]
        path = CACHE / f"{step}.{key}.json"
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            return {**saved, "cached": True}

        if self._client is None:
            import anthropic
            _load_key()
            self._client = anthropic.Anthropic(max_retries=4)
        msg = self._client.messages.create(
            model=api_model(self.model),
            max_tokens=MAX_TOKENS,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
            output_config={"effort": self.effort,
                           "format": {"type": "json_schema", "schema": schema}},
        )
        if msg.stop_reason == "refusal":
            raise RuntimeError(f"{step}: refused")
        if msg.stop_reason == "max_tokens":
            raise RuntimeError(f"{step}: ran out of output tokens ({MAX_TOKENS})")
        text = next(b.text for b in msg.content if b.type == "text")
        u = msg.usage
        usage = {k: getattr(u, k, None) for k in ("input_tokens", "output_tokens",
                 "cache_creation_input_tokens", "cache_read_input_tokens")}
        out = {"parsed": json.loads(text), "usage": usage, "model": self.model,
               "cost_usd": round(cost(self.model, usage), 5)}
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        with LEDGER.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "step": step,
                                "model": self.model, "effort": self.effort, **usage,
                                "cost_usd": out["cost_usd"]}) + "\n")
        self.spent += out["cost_usd"]
        return {**out, "cached": False}
