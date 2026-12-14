"""The only place that calls the language model behind Reed. Every call:
  * asks for JSON matching a schema (structured outputs),
  * caches the fixed instructions (system prompt) so repeated calls pay less for them,
  * is saved by a hash of the request, so re-running the same request is free,
  * is recorded with its token counts and price.
Where those go is the store (use_store): the main database's llm_responses and llm_calls
(PgStore: the app, and the tools given --dsn), or else files (FileStore: data/llm/responses
and the ledger data/llm/ledger.jsonl). The key is the same in both, so an answer saved in one
is found in the other once imported.
With spend off (use_store(..., spend=False)) a request that is not saved stops with NotSaved
instead of calling the API: evals and replays cannot cost anything by accident.

The key: API_KEY (or ANTHROPIC_API_KEY) from readily-module-2/.env, or else from
the earlier readily-module/.env. It is never printed.

Model tiers are named without the provider prefix everywhere else (sonnet-5-5,
haiku-5-5, opus-5-5); api_model() adds it only when a request is sent.
"""
from __future__ import annotations

import hashlib, json, os, threading, time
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


class NotSaved(RuntimeError):
    """Spend is off and this request has no saved answer."""


class FileStore:
    """Saved answers as files (CACHE/{step}.{key}.json) and the spend ledger as JSON lines (LEDGER).
    Reads the module's CACHE and LEDGER when used, so a caller can point them elsewhere."""

    def get(self, step: str, key: str) -> dict | None:
        path = CACHE / f"{step}.{key}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def put(self, step: str, key: str, out: dict, call: dict) -> None:
        CACHE.mkdir(parents=True, exist_ok=True)
        (CACHE / f"{step}.{key}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        with LEDGER.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "step": step, **call}) + "\n")


class PgStore:
    """Saved answers in llm_responses and every paid call in llm_calls (main database, db/main/0003).
    conn: a connection (or db.Shared) whose search_path is the main schema, in autocommit mode.
    The answer and its call row are written in one transaction, so the spend record and the saved
    answers agree. Two processes asking the same new request at once both pay and both are
    recorded; the first answer saved is the one kept."""

    def __init__(self, conn):
        self.conn = conn
        self._lock = threading.Lock()   # one transaction at a time on the shared connection

    def get(self, step: str, key: str) -> dict | None:
        with self._lock:
            row = self.conn.execute("SELECT response FROM llm_responses WHERE step = %s AND cache_key = %s",
                                    [step, key]).fetchone()
        return row[0] if row else None

    def put(self, step: str, key: str, out: dict, call: dict) -> None:
        with self._lock, self.conn.transaction():
            self.conn.execute("""INSERT INTO llm_responses (step, cache_key, model, response)
                                 VALUES (%s, %s, %s, %s) ON CONFLICT (step, cache_key) DO NOTHING""",
                              [step, key, out["model"], json.dumps(out, ensure_ascii=False)])
            self.conn.execute(
                """INSERT INTO llm_calls (step, model, effort, input_tokens, output_tokens,
                                          cache_creation_input_tokens, cache_read_input_tokens, cost_usd, cache_key)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                [step, call["model"], call["effort"], call.get("input_tokens") or 0, call.get("output_tokens") or 0,
                 call.get("cache_creation_input_tokens") or 0, call.get("cache_read_input_tokens") or 0,
                 call["cost_usd"], key])


_STORE = FileStore()
_SPEND = True


def use_store(store=None, spend: bool = True) -> None:
    """Where every Reed made without its own store saves answers and spend (None: files), and
    whether a request with no saved answer may call the API."""
    global _STORE, _SPEND
    _STORE, _SPEND = store or FileStore(), spend


def request_key(request: dict) -> str:
    """The saved answer's key: a hash of the full request (model id, effort, prompts, schema)."""
    return hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()[:20]


class Reed:
    """Reed Readily's model client: one tier (see PRICES) at one effort level. store and spend:
    as use_store; None takes what use_store set when the call is made."""

    def __init__(self, model: str = "opus-5-5", effort: str = "medium", store=None, spend: bool | None = None):
        if model not in PRICES:
            raise SystemExit(f"unknown price for {model}")
        self.model, self.effort = model, effort
        self.store, self.spend = store, spend
        self._client = None
        self.spent = 0.0

    def call(self, step: str, system: str, user: str, schema: dict) -> dict:
        """One request; returns {"parsed", "usage", "cost_usd", "cached"}."""
        # the API id goes into the hash, so responses cached before the rename still match
        request = {"model": api_model(self.model), "effort": self.effort, "system": system,
                   "user": user, "schema": schema}
        key = request_key(request)
        store = self.store or _STORE
        saved = store.get(step, key)
        if saved is not None:
            return {**saved, "cached": True}
        if not (_SPEND if self.spend is None else self.spend):
            raise NotSaved(f"{step}: no saved answer for this request (key {key}) and spend is off")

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
        store.put(step, key, out, {"model": self.model, "effort": self.effort, **usage,
                                    "cost_usd": out["cost_usd"]})
        self.spent += out["cost_usd"]
        return {**out, "cached": False}
