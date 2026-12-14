"""Readily's search, measured on an outside benchmark: LegalBench-RAG-mini (retrieval only, no LLM).

LegalBench-RAG (Pipitone & Alami, 2024; github.com/zeroentropy-ai/legalbenchrag, MIT) asks questions
about 72 contracts (NDAs, licences, merger agreements, privacy policies) and marks the exact
characters that answer each one. A method returns its top k pieces of text; precision and recall
count overlapping characters. This script rebuilds the benchmark's "mini" set (194 questions from
each of its four datasets, chosen exactly as the official code does) and runs Readily's ranking on it.

Only the ranking is tested. The contracts are cut the way the paper's baseline cuts them (fixed
500-character pieces), because Readily's splitter is built for CalOptima P&Ps. What is compared:

  meaning        bge-large cosine only (the paper's setup, with our embedding model)
  keyword        BM25 only (bm25s, Readily's tokeniser)
  hybrid         meaning + 0.5 keyword, merged by RRF (K=60, depth 200), as search.py
  readily        hybrid + 0.5 document match (search.py's policy match: the document's
                 title and opening, by meaning and keyword)
  +expand        readily, plus glossary expansion: the question's closest definitions (by meaning)
                 add their defined terms to the keyword search, at half weight
  +deflayer      readily, plus a definition layer: pieces of a matched definition's contract that
                 use its term are ranked as a fourth RRF signal (weight 0.5)
  +both          both of the above
  +nbrs          readily, plus the pieces just before and after each top piece if they rank in the
                 top 50 (at most 4 added): search.py's default "neighbours" step. These come on top
                 of the k pieces, so precision shows what they cost
  +cap7          readily, with at most 7 pieces from any one contract (search.py max_per_policy)
  +defskw        readily, with each piece's keyword text extended by the definitions of the rare
                 terms it uses (build_index.py --defs, keyword side only: the meaning side would
                 need every piece embedded again)
  +rr20, +rr40   readily, then the top 20 / 40 re-ordered by the cross-encoder (bge-reranker-large),
                 blended with the readily rank (search.py rerank_blend=1.0)
  +rr40only      the same top 40 ordered by the cross-encoder alone (rerank_blend=0)
  +rr20+nbrs, +rr40+nbrs, +rr40only+nbrs
                 the re-ordered list, then +nbrs on it (search.py with rerank and neighbours on:
                 neighbours of the re-ordered top k, ranked by their place in the re-ordered list)
  +split         readily, with the question split into its parts by Reed (Haiku, the split stage:
                 billed, about $0.0001 a question): the whole question and each part are ranked
                 on their own and take turns (search.py parts=, parts_with_full=True)

Not testable here: the steps that rely on CalOptima P&P structure (prefer / program, link, whole,
follow, the "MCP" rewrite).

Definitions are read from each contract ("Term" means ..., (the "Term")). The settings for the two
glossary variants (3 definitions per question, terms used by at most 2% of a contract's pieces)
were fixed before the first run, not tuned on these questions.

Stages, so the slow part runs once and can resume (--share 0.33: a third of each dataset's contracts):
  python readily/legalbench_rag.py --zip LegalBench-RAG.zip --cache DIR embed    # ~3 h on CPU (all)
  python readily/legalbench_rag.py --zip LegalBench-RAG.zip --cache DIR rerank   # cross-encoder scores
  python readily/legalbench_rag.py --zip LegalBench-RAG.zip --cache DIR split    # Reed: billed, cents
  python readily/legalbench_rag.py --zip LegalBench-RAG.zip --cache DIR eval     # minutes

Another embedding model (--model BAAI/bge-base-en-v1.5): embed and eval with the same --model. Its
vectors go in their own folder (vectors_<model>), its results in results_<share>_<model>.json. The
+rr variants and the rerank stage are refused with another model: rerank.json holds cross-encoder
scores for bge-large's top 40 pieces, and another model ranks other pieces there.
"""
from __future__ import annotations

import argparse, hashlib, json, math, random, re, sys, time, zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from textnorm import tokens  # noqa: E402
from build_index import MODEL, QUERY_PREFIX  # noqa: E402
from search import (RRF_K, DEPTH, KEYWORD_WEIGHT, POLICY_WEIGHT, NEIGHBOUR_DEPTH,  # noqa: E402
                    NEIGHBOUR_MAX, RERANKER, RERANK_MAXLEN, round_robin)
from build_index import COMMON_SHARE  # noqa: E402

DATASETS = ("privacy_qa", "contractnli", "maud", "cuad")   # the official order and equal weights
PER_DATASET = 194
CHUNK = 500
KS = (1, 2, 4, 8, 16, 32, 64)
DOC_HEAD = 2000          # characters of a contract's opening used for the document match
DEF_N = 3                # definitions per question for the glossary variants
DEF_MAX_SHARE = 0.02     # ... only terms used by at most this share of their contract's pieces
DEF_WEIGHT = 0.5
SHARD = 256              # embeddings saved every this many texts
CAP = 7                  # +cap7: pieces per contract
RR_DEPTHS = (20, 40)     # cross-encoder depths; scores for the top 40 are computed once
SPLIT_MODEL, SPLIT_EFFORT = "haiku-5-5", "low"   # as split_query.py
EMBED_MODEL = MODEL      # --model: the embedding model; bge-large (the app's) unless set

# split_query.py's instructions with the P&P-specific framing taken out (these are contracts)
SPLIT_SYSTEM = """You turn a question about a legal document (a contract, agreement or privacy policy) into short search queries for finding the passages of that document that answer it.

Split the question into its separate requirements and write one query per requirement:
- One short, plain sentence (about 8 to 25 words) stating what the document would have to say.
- Keep the specific terms, names, numbers, time limits and named documents exactly.
- Keep the name of the document or party the question is about in every query.
- Drop framing that is not a requirement, such as "Consider the ...; " or "Does the document state (that)".
- Do not add anything the question does not ask, and do not merge two requirements into one query.
- A question with a single requirement gets a single query.

Return between 1 and 6 queries, in the order they appear in the question."""
SPLIT_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["parts"],
                "properties": {"parts": {"type": "array", "items": {"type": "string"}}}}

Q = '["“”�]'      # quote marks as the corpus has them (some are U+FFFD after bad decoding)
TERM = r"([A-Z][A-Za-z0-9&/.,'\- ]{1,60}?)"
MEANS = re.compile(Q + TERM + Q + r"\s*(?:shall\s+)?(?:means?|has the meaning|have the meaning|shall have the meaning|"
                   r"includes?|refers? to)\b[^;\n]{0,600}")
INLINE = re.compile(r"\((?:(?:the|a|an|each|collectively,? the|together,? the|hereinafter(?: referred to as)?(?: the)?)\s+)?"
                    + Q + TERM + Q + r"\)")


# ---------------------------------------------------------------- the benchmark
def parse_share(text: str) -> dict[str, float]:
    """'0.33' (every dataset) or 'privacy_qa=1,contractnli=0.67,cuad=0.67,maud=0.33'."""
    if "=" not in text:
        return {d: float(text) for d in DATASETS}
    out = {d: 1.0 for d in DATASETS}
    for part in text.split(","):
        d, _, v = part.partition("=")
        if d.strip() not in DATASETS:
            raise SystemExit(f"unknown dataset in --share: {d}")
        out[d.strip()] = float(v)
    return out


def load(zip_path: Path, share: dict | float = 1.0):
    """The mini set as benchmark.py builds it: per dataset, tests sorted by a random number seeded
    with their first snippet's file path, first 194 kept; the corpus is the files those tests use.
    share < 1: a smaller run. Per dataset, that share of its contracts (at least one: the first
    of the files shuffled with the dataset's name as seed), and only the questions answered within them."""
    z = zipfile.ZipFile(zip_path)
    shares = share if isinstance(share, dict) else {d: share for d in DATASETS}
    tests, used = [], set()
    for name in DATASETS:
        share = shares[name]
        ts = json.loads(z.read(f"benchmarks/{name}.json"))["tests"]
        if len(ts) > PER_DATASET:
            ts = sorted(ts, key=lambda t: (random.seed(t["snippets"][0]["file_path"]), random.random())[1])
            ts = ts[:PER_DATASET]
        if share < 1:
            files = sorted({s["file_path"] for t in ts for s in t["snippets"]})
            random.Random(name).shuffle(files)      # a larger share always holds a smaller one
            keep = set(files[:max(1, math.ceil(share * len(files)))])
            ts = [t for t in ts if all(s["file_path"] in keep for s in t["snippets"])]
        for t in ts:
            tests.append({"query": t["query"], "dataset": name,
                          "snippets": [(s["file_path"], tuple(s["span"])) for s in t["snippets"]]})
            used |= {s["file_path"] for s in t["snippets"]}
    docs = {p: z.read("corpus/" + p).decode("utf-8") for p in sorted(used)}
    return tests, docs


def chunk(docs: dict[str, str]) -> list[dict]:
    """The paper's naive strategy: consecutive 500-character pieces, no overlap."""
    return [{"doc": p, "span": (i, min(i + CHUNK, len(t))), "text": t[i:i + CHUNK]}
            for p, t in docs.items() for i in range(0, len(t), CHUNK)]


def doc_text(path: str, text: str) -> str:
    name = Path(path).stem.replace("_", " ")
    return f"{name}\n{text[:DOC_HEAD]}"


def definitions(docs: dict[str, str]) -> list[dict]:
    """Defined terms of each contract: '"Term" means ...' (the definition is the rest of the
    sentence) and '(the "Term")' (the definition is the sentence before it). One per term and
    contract, the longest wording kept."""
    out = {}
    for p, t in docs.items():
        found = [(m.group(1), m.group(0), m.start()) for m in MEANS.finditer(t)]
        for m in INLINE.finditer(t):
            start = max(t.rfind(". ", 0, m.start()) + 1, t.rfind("\n", 0, m.start()) + 1,
                        t.find(" ", max(0, m.start() - 400), m.start()) + 1)
            found.append((m.group(1), t[start:m.end()], start))
        for term, text, at in found:
            term = " ".join(term.split()).strip(" ,.")
            if len(term) < 2 or term.lower() in {"agreement", "company", "parties", "party"}:
                continue
            key = (p, term.lower())
            text = " ".join(text.split())[:600]
            if key not in out or len(text) > len(out[key]["text"]):
                out[key] = {"doc": p, "term": term, "text": text, "at": at}
    return sorted(out.values(), key=lambda d: (d["doc"], d["at"]))


# ---------------------------------------------------------------- embeddings, stored by text
def text_key(text: str, prefix: str = "") -> str:
    return hashlib.sha1(f"{EMBED_MODEL}\x00{prefix}\x00{text}".encode()).hexdigest()


def vector_store(cache: Path) -> Path:
    """The folder of EMBED_MODEL's vectors: 'vectors' for the app's model (as before), else its own."""
    return cache / ("vectors" if EMBED_MODEL == MODEL else "vectors_" + EMBED_MODEL.split("/")[-1])


def load_store(store: Path) -> dict[str, np.ndarray]:
    """Every vector saved so far: shards NAME.npy with their keys in NAME.json (a shard
    without its keys file was cut off while saving and is ignored)."""
    out = {}
    for f in sorted(store.glob("*.npy")):
        keys = f.with_suffix(".json")
        if keys.exists():
            out.update(zip(json.loads(keys.read_text()), np.load(f)))
    return out


def save_shard(store: Path, keys: list[str], vecs: np.ndarray) -> None:
    store.mkdir(parents=True, exist_ok=True)
    # named by its contents, so two stages saving at once never pick the same name
    name = hashlib.sha1("".join(keys).encode()).hexdigest()[:16]
    np.save(store / f"{name}.npy", vecs.astype(np.float32))
    (store / f"{name}.json").write_text(json.dumps(keys))   # written last: marks the shard complete


def embed_cached(model, texts: list[str], store: Path, prefix: str = "", label: str = "") -> None:
    """Embed the texts not yet in the store, SHARD at a time, so a stopped run resumes and any
    sample (--share) reuses what an earlier one embedded."""
    have = set(load_store(store))
    todo = list({k: t for t in texts if (k := text_key(t, prefix)) not in have}.items())
    t0 = time.time()
    for s in range(0, len(todo), SHARD):
        batch = todo[s:s + SHARD]
        e = model.encode([prefix + t for _, t in batch], batch_size=32, normalize_embeddings=True)
        save_shard(store, [k for k, _ in batch], e)
        done = s + len(batch)
        rate = done / (time.time() - t0)
        print(f"  {label}: {done}/{len(todo)} new  ({rate:.1f}/s, ~{(len(todo) - done) / rate / 60:.0f} min left)",
              flush=True)
    print(f"  {label}: {len(texts) - len(todo)} already embedded, {len(todo)} new", flush=True)


def vectors(store: Path, texts: list[str], prefix: str = "", have: dict | None = None) -> np.ndarray:
    have = load_store(store) if have is None else have
    missing = sum(text_key(t, prefix) not in have for t in texts)
    if missing:
        raise SystemExit(f"{missing} of {len(texts)} texts not embedded; run the embed (or split) stage first")
    if not texts:
        return np.zeros((0, len(next(iter(have.values()), ()))), np.float32)
    return np.vstack([have[text_key(t, prefix)] for t in texts])


def corpus_parts(zip_path: Path, share: dict | float = 1.0):
    tests, docs = load(zip_path, share)
    chunks = chunk(docs)
    defs = definitions(docs)
    return tests, docs, chunks, defs


def embed_all(zip_path: Path, cache: Path, share: dict | float = 1.0) -> None:
    from build_index import load_model
    tests, docs, chunks, defs = corpus_parts(zip_path, share)
    print(f"{len(tests)} questions, {len(docs)} contracts, {sum(map(len, docs.values())):,} characters, "
          f"{len(chunks)} pieces, {len(defs)} definitions", flush=True)
    print(f"embedding model: {EMBED_MODEL}", flush=True)
    model, store = load_model(EMBED_MODEL), vector_store(cache)
    embed_cached(model, [q["query"] for q in tests], store, QUERY_PREFIX, "queries")
    embed_cached(model, [doc_text(p, t) for p, t in docs.items()], store, label="contracts")
    embed_cached(model, [def_text(d) for d in defs], store, label="definitions")
    # pieces last, the datasets with the fewest characters first
    size = {d: sum(len(t) for p, t in docs.items() if p.startswith(d + "/")) for d in DATASETS}
    order = sorted(chunks, key=lambda c: size[c["doc"].split("/")[0]])
    embed_cached(model, [c["text"] for c in order], store, label="pieces")


def def_text(d: dict) -> str:
    return f"{d['term']}: {d['text']}"


# ---------------------------------------------------------------- ranking (as search.py)
def rrf(scores: np.ndarray, depth: int = DEPTH) -> np.ndarray:
    out = np.zeros(len(scores))
    top = np.argsort(-scores, kind="stable")[:depth]
    top = top[scores[top] > 0]
    out[top] = 1.0 / (RRF_K + np.arange(1, len(top) + 1))
    return out


class Bm25:
    def __init__(self, texts: list[str]):
        import bm25s
        self.idx = bm25s.BM25()
        self.idx.index([tokens(t) for t in texts], show_progress=False)
        self.n = len(texts)

    def scores(self, toks: list[str]) -> np.ndarray:
        toks = [t for t in toks if t in self.idx.vocab_dict]
        return self.idx.get_scores(toks) if toks else np.zeros(self.n)


class Ranker:
    """Everything needed to rank pieces for a question, as search.py does."""

    def __init__(self, zip_path: Path, cache: Path, share: float = 1.0):
        tests, docs, chunks, defs = corpus_parts(zip_path, share)
        self.tests, self.docs, self.chunks, self.defs = tests, docs, chunks, defs
        self.store = vector_store(cache)
        have = self.have = load_store(self.store)
        self.ce = vectors(self.store, [c["text"] for c in chunks], have=have)
        self.qe = vectors(self.store, [t["query"] for t in tests], QUERY_PREFIX, have=have)
        doc_ids = list(docs)
        self.de = vectors(self.store, [doc_text(p, t) for p, t in docs.items()], have=have)
        self.fe = vectors(self.store, [def_text(d) for d in defs], have=have)
        self.chunk_doc = np.array([doc_ids.index(c["doc"]) for c in chunks])
        self.kw_chunks = Bm25([c["text"] for c in chunks])
        self.kw_docs = Bm25([doc_text(p, t) for p, t in docs.items()])
        self.kw_defs = Bm25([f"{d['term']} {d['text']}" for d in defs])
        lower = [c["text"].lower() for c in chunks]
        by_doc = defaultdict(list)
        for i, c in enumerate(chunks):
            by_doc[c["doc"]].append(i)
        # for each definition: the pieces of its contract that use the term
        used = [[i for i in by_doc[d["doc"]] if d["term"].lower() in lower[i]] for d in defs]
        # glossary variants: only terms used by at most DEF_MAX_SHARE of the contract's pieces
        self.uses = [h if len(h) <= max(1, DEF_MAX_SHARE * len(by_doc[d["doc"]])) else []
                     for d, h in zip(defs, used)]
        # +defskw: as build_index --defs, terms used by more than COMMON_SHARE of the contract's
        # pieces are left out of the search text
        extra = defaultdict(list)
        for d, h in zip(defs, used):
            if len(h) <= COMMON_SHARE * len(by_doc[d["doc"]]):
                for i in h:
                    extra[i].append(f"{d['term']}: {d['text']}")
        self.kw_defs_text = Bm25([c["text"] + ("\n" + "\n".join(extra[i]) if extra[i] else "")
                                  for i, c in enumerate(chunks)])
        self.prev = np.array([i - 1 if i > 0 and chunks[i - 1]["doc"] == c["doc"] else -1
                              for i, c in enumerate(chunks)])
        self.next = np.array([i + 1 if i + 1 < len(chunks) and chunks[i + 1]["doc"] == c["doc"] else -1
                              for i, c in enumerate(chunks)])

    def scores(self, qi: int) -> dict[str, np.ndarray]:
        """The fused score of every piece, per ranking method (before any re-ordering)."""
        return self.scores_for(self.tests[qi]["query"], self.qe[qi])

    def scores_for(self, query: str, q: np.ndarray) -> dict[str, np.ndarray]:
        toks = tokens(query)
        dense, kw = self.ce @ q, self.kw_chunks.scores(toks)
        doc_rank = rrf(self.de @ q) + rrf(self.kw_docs.scores(toks))
        doc_boost = POLICY_WEIGHT * rrf(doc_rank)[self.chunk_doc]
        base = rrf(dense) + KEYWORD_WEIGHT * rrf(kw)
        readily = base + doc_boost

        fscore = rrf(self.fe @ q) + KEYWORD_WEIGHT * rrf(self.kw_defs.scores(toks))
        top_defs = [j for j in np.argsort(-fscore, kind="stable")[:DEF_N] if fscore[j] > 0 and self.uses[j]]
        exp_toks = [x for j in top_defs for x in tokens(self.defs[j]["term"])]
        expanded = rrf(dense) + KEYWORD_WEIGHT * rrf(kw + 0.5 * self.kw_chunks.scores(exp_toks)) + doc_boost
        layer = np.zeros(len(self.chunks))
        for j in top_defs:
            layer[self.uses[j]] += fscore[j]
        defskw = rrf(dense) + KEYWORD_WEIGHT * rrf(self.kw_defs_text.scores(toks)) + doc_boost
        return {"meaning": dense, "keyword": kw, "hybrid": base, "readily": readily,
                "+expand": expanded, "+deflayer": readily + DEF_WEIGHT * rrf(layer),
                "+both": expanded + DEF_WEIGHT * rrf(layer), "+defskw": defskw}

    def neighbours(self, order: np.ndarray, k: int) -> list[int]:
        """search.py _neighbours: the top k, then the piece before and after each top piece
        if it ranks in the top NEIGHBOUR_DEPTH, at most NEIGHBOUR_MAX added."""
        pos = np.empty(len(order), dtype=int)
        pos[order] = np.arange(len(order))
        top = [int(i) for i in order[:k]]
        seen, extra = set(top), []
        for i in top:
            for j in (self.prev[i], self.next[i]):
                if j >= 0 and j not in seen and pos[j] < NEIGHBOUR_DEPTH:
                    seen.add(int(j))
                    extra.append(int(j))
                    if len(extra) >= NEIGHBOUR_MAX:
                        return top + extra
        return top + extra

    def capped(self, order: np.ndarray, n: int) -> list[int]:
        """At most CAP pieces per contract; freed places go to the next best pieces."""
        count, out = defaultdict(int), []
        for i in order:
            d = self.chunk_doc[i]
            if count[d] < CAP:
                count[d] += 1
                out.append(int(i))
                if len(out) == n:
                    break
        return out


def rr_key(query: str, chunk: dict) -> str:
    return f"{query}\x00{chunk['doc']}\x00{chunk['span'][0]}"


def rerank_all(zip_path: Path, cache: Path, share: dict | float = 1.0) -> None:
    """Cross-encoder scores for the top max(RR_DEPTHS) readily pieces of every question, saved
    in rerank.json so eval can re-order without the model. Resumes where it stopped."""
    from sentence_transformers import CrossEncoder
    rk = Ranker(zip_path, cache, share)
    path = cache / "rerank.json"
    saved = json.loads(path.read_text()) if path.exists() else {}
    model = CrossEncoder(RERANKER, device="cpu", max_length=RERANK_MAXLEN.get(RERANKER, 512))
    t0, done = time.time(), 0
    for qi, t in enumerate(rk.tests):
        top = np.argsort(-rk.scores(qi)["readily"], kind="stable")[:max(RR_DEPTHS)]
        todo = [int(i) for i in top if rr_key(t["query"], rk.chunks[i]) not in saved]
        if todo:
            got = model.predict([(t["query"], rk.chunks[i]["text"]) for i in todo],
                                batch_size=8, show_progress_bar=False)
            for i, v in zip(todo, got):
                saved[rr_key(t["query"], rk.chunks[i])] = float(v)
            done += 1
        if todo and (qi + 1) % 16 == 0 or qi + 1 == len(rk.tests):
            path.write_text(json.dumps(saved))
            rate = done / max(time.time() - t0, 1e-9)
            print(f"  rerank: {qi + 1}/{len(rk.tests)} questions ({rate * 60:.1f}/min, "
                  f"~{(len(rk.tests) - qi - 1) / max(rate, 1e-9) / 60:.0f} min left)", flush=True)
    path.write_text(json.dumps(saved))


def split_all(zip_path: Path, cache: Path, share: dict | float = 1.0) -> None:
    """Reed splits each question into parts (cached; billed only once), then the parts are embedded."""
    import llm
    from build_index import load_model
    llm.CACHE = cache / "llm"        # keep the benchmark's responses out of the project's data/
    tests, *_ = corpus_parts(zip_path, share)
    path = cache / "parts.json"
    store = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    todo = [q for q in dict.fromkeys(t["query"] for t in tests) if q not in store]
    reed = llm.Reed(SPLIT_MODEL, SPLIT_EFFORT)
    for n, q in enumerate(todo, 1):
        store[q] = reed.call("legalbench.split", SPLIT_SYSTEM, q, SPLIT_SCHEMA)["parsed"]["parts"]
        if n % 25 == 0 or n == len(todo):
            path.write_text(json.dumps(store, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"  split: {n}/{len(todo)}  spent ${reed.spent:.4f}", flush=True)
    sizes = [len(store[t["query"]]) for t in tests]
    print(f"parts per question: {np.bincount(sizes).tolist()} (index = number of parts); "
          f"spent ${reed.spent:.4f}")
    embed_cached(load_model(EMBED_MODEL), part_texts(tests, store), vector_store(cache), QUERY_PREFIX, "parts")


def part_texts(tests: list[dict], store: dict) -> list[str]:
    """Every part of every question that has more than one, in question order."""
    return [p for t in tests if len(store[t["query"]]) > 1 for p in store[t["query"]]]


def reranked(order: np.ndarray, rr: dict[int, float], depth: int, blend: float) -> np.ndarray:
    """search.py _rerank: the top `depth` re-ordered by the cross-encoder; with blend, by
    1/(K + cross-encoder rank) + blend/(K + previous rank)."""
    cand = [int(i) for i in order[:depth]]
    by_rr = sorted(cand, key=lambda i: -rr[i])
    if blend:
        r_rank = {i: n for n, i in enumerate(by_rr, 1)}
        h_rank = {i: n for n, i in enumerate(cand, 1)}
        by_rr = sorted(cand, key=lambda i: -(1 / (RRF_K + r_rank[i]) + blend / (RRF_K + h_rank[i])))
    return np.concatenate([np.array(by_rr, dtype=int), order[depth:]])


def run(zip_path: Path, cache: Path, variants: list[str], share: dict | float = 1.0) -> dict:
    rk = Ranker(zip_path, cache, share)
    rr_all = json.loads((cache / "rerank.json").read_text()) if (cache / "rerank.json").exists() else None
    if any(v.startswith("+rr") for v in variants) and rr_all is None:
        raise SystemExit("no rerank.json: run the rerank stage first, or leave out the +rr variants")
    n = max(KS)
    parts = pe = None
    if "+split" in variants:
        if not (cache / "parts.json").exists():
            raise SystemExit("no parts.json: run the split stage first, or leave out +split")
        parts = json.loads((cache / "parts.json").read_text(encoding="utf-8"))
        texts = part_texts(rk.tests, parts)
        pe = dict(enumerate(vectors(rk.store, texts, QUERY_PREFIX, have=rk.have)))
        next_part = 0
    results = {v: [] for v in variants}
    for qi, t in enumerate(rk.tests):
        sc = rk.scores(qi)
        base = np.argsort(-sc["readily"], kind="stable")
        rr = ({int(i): rr_all[rr_key(t["query"], rk.chunks[i])] for i in base[:max(RR_DEPTHS)]}
              if rr_all is not None and any(v.startswith("+rr") for v in variants) else None)
        for v in variants:
            if v in sc:
                got = np.argsort(-sc[v], kind="stable")[:n]
            elif v == "+nbrs":          # a different list for each k: neighbours of the top k
                got = {k: rk.neighbours(base, k) for k in KS}
            elif v == "+split":   # the whole question first, then each part, taking turns
                ps = parts[t["query"]]
                if len(ps) > 1:
                    lists = [base] + [np.argsort(-rk.scores_for(p, pe[next_part + j])["readily"], kind="stable")
                                      for j, p in enumerate(ps)]
                    next_part += len(ps)
                    got = round_robin(lists, fill=base)[:n]
                else:
                    got = base[:n]
            elif v == "+cap7":
                got = rk.capped(base, n)
            elif v in ("+rr20", "+rr40", "+rr40only"):
                depth = int(v[3:5])
                got = reranked(base, rr, depth, 0.0 if v.endswith("only") else 1.0)[:n]
            elif v in ("+rr20+nbrs", "+rr40+nbrs", "+rr40only+nbrs"):
                depth = int(v[3:5])
                order = reranked(base, rr, depth, 0.0 if "only" in v else 1.0)
                got = {k: rk.neighbours(order, k) for k in KS}
            else:
                raise SystemExit(f"unknown variant: {v}")
            spans = lambda ids: [(rk.chunks[i]["doc"], rk.chunks[i]["span"]) for i in ids]
            results[v].append({k: spans(ids) for k, ids in got.items()} if isinstance(got, dict)
                              else spans(got))
    return {"tests": rk.tests, "results": results, "defs": len(rk.defs), "chunks": len(rk.chunks)}


# ---------------------------------------------------------------- the official metric
def overlap(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def precision_recall(retrieved, truth) -> tuple[float, float]:
    """run_benchmark.py's QAResult.precision / .recall: characters of the retrieved pieces that
    fall inside the answer spans, over all retrieved characters / over all answer characters."""
    got = sum(overlap(s, g) for f, s in retrieved for gf, g in truth if f == gf)
    total_r = sum(s[1] - s[0] for _, s in retrieved)
    total_t = sum(g[1] - g[0] for _, g in truth)
    return (got / total_r if total_r else 0.0), (got / total_t if total_t else 0.0)


def score(run_out: dict) -> dict:
    """Per variant, k and dataset: mean precision and recall (in %); 'ALL' weighs the four
    datasets equally, as benchmark.py does."""
    tests = run_out["tests"]
    table = {}
    for v, per_q in run_out["results"].items():
        table[v] = {}
        for k in KS:
            by = defaultdict(lambda: ([], []))
            for t, ret in zip(tests, per_q):
                p, r = precision_recall(ret[k] if isinstance(ret, dict) else ret[:k], t["snippets"])
                by[t["dataset"]][0].append(p)
                by[t["dataset"]][1].append(r)
            row = {d: (100 * np.mean(by[d][0]), 100 * np.mean(by[d][1])) for d in DATASETS}
            row["ALL"] = tuple(float(np.mean([row[d][i] for d in DATASETS])) for i in (0, 1))
            table[v][k] = row
    return table


def print_table(table: dict) -> None:
    for d in ("ALL",) + DATASETS:
        print(f"\n{d}: recall@k (precision@k), %")
        print("variant     " + "".join(f"{'k=' + str(k):>15}" for k in KS))
        for v, rows in table.items():
            print(f"{v:<12}" + "".join(f"{rows[k][d][1]:>7.1f} ({rows[k][d][0]:>4.1f})" for k in KS))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["count", "embed", "rerank", "split", "eval"])
    ap.add_argument("--zip", type=Path, required=True, help="LegalBench-RAG.zip from the benchmark's README")
    ap.add_argument("--cache", type=Path, required=True, help="folder for embeddings and results")
    ap.add_argument("--variants", default="meaning,keyword,hybrid,readily,+nbrs,+cap7,+defskw,"
                    "+rr20,+rr40,+rr40only,+split,+expand,+deflayer,+both")
    ap.add_argument("--share", default="1",
                    help="share of each dataset's contracts: 0.33, or per dataset "
                         "privacy_qa=1,contractnli=1,cuad=0.67,maud=0.33")
    ap.add_argument("--model", default=MODEL,
                    help=f"embedding model (default: {MODEL}, the app's), e.g. BAAI/bge-base-en-v1.5")
    a = ap.parse_args()
    a.share = parse_share(a.share)
    global EMBED_MODEL
    EMBED_MODEL = a.model
    if a.model != MODEL and (a.stage == "rerank" or (a.stage == "eval" and "+rr" in a.variants)):
        raise SystemExit("rerank.json was made from bge-large's ranking: leave out the rerank stage "
                         "and the +rr variants with another --model")
    if a.stage == "count":
        tests, docs, chunks, defs = corpus_parts(a.zip, a.share)
        print(f"{len(tests)} questions, {len(docs)} contracts, {sum(map(len, docs.values())):,} characters, "
              f"{len(chunks)} pieces, {len(defs)} definitions")
        for name in DATASETS:
            nd = sum(1 for p in docs if p.startswith(name + "/"))
            nq = sum(1 for t in tests if t["dataset"] == name)
            nc = sum(1 for c in chunks if c["doc"].startswith(name + "/"))
            print(f"  {name}: {nq} questions, {nd} contracts, {nc} pieces")
        for d in random.Random(0).sample(defs, 8):
            print(f"  [{d['doc'][:40]}] {d['term']}: {d['text'][:150]}")
    elif a.stage == "embed":
        embed_all(a.zip, a.cache, a.share)
    elif a.stage == "rerank":
        rerank_all(a.zip, a.cache, a.share)
    elif a.stage == "split":
        split_all(a.zip, a.cache, a.share)
    else:
        out = run(a.zip, a.cache, a.variants.split(","), a.share)
        table = score(out)
        print_table(table)
        tag = "_".join(f"{d}{a.share[d]:g}" for d in DATASETS)
        if a.model != MODEL:
            tag += "_" + a.model.split("/")[-1]
        (a.cache / f"results_{tag}.json").write_text(json.dumps(
            {"share": a.share, "model": a.model, "questions": len(out["tests"]), "chunks": out["chunks"],
             "definitions": out["defs"], "table": table}, indent=1))


if __name__ == "__main__":
    main()
