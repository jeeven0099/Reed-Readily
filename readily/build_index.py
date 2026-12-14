"""Build the search indexes over the split policies. Runs locally, no API calls.

Reads  data/policies/{chunks,policies}.jsonl   (from split_policies.py)
Writes data/index/
    chunk_ids.json        row order shared by the two chunk indexes
    chunk_emb.npy         bge-large vectors of each chunk's context_text (n x 1024, unit length)
    chunk_bm25/           keyword index over the same chunks (normalised tokens, textnorm.py)
    policy_ids.json       row order of the policy-summary indexes
    policy_emb.npy        vectors of each policy's title + purpose + outline
    policy_bm25/          keyword index over the same summaries
    meta.json             model, sizes, and a hash of the inputs (search.py refuses a stale index)

Embedding is the slow part (CPU, about an hour for every clause), so:
  * a text whose vector the previous index already holds is not embedded again
    (chunk_hashes.json / policy_hashes.json record a hash of each embedded text);
  * new texts are embedded in blocks saved as they finish: an interrupted run resumes.

With --defs, each clause's search text also carries the definitions of the
defined terms it uses (its own P&P's, else the AA.1000 glossary's; defined_terms.py),
after the clause, so the clause itself is never cut by the model's 512-token limit.
Terms used in more than COMMON_SHARE of all clauses ("Member", "Provider") are
left out of the search text: they would make every clause look alike. Reed still
reads them (verdict_prompt.Definitions).

    python readily/build_index.py [--data data/policies] [--out data/index] [--defs]
"""
import argparse, hashlib, json, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from textnorm import tokens  # noqa: E402

MODEL = "BAAI/bge-large-en-v1.5"
# bge models embed passages as-is and prefix queries with this instruction
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
BLOCK = 256


def read_jsonl(p: Path) -> list[dict]:
    with open(p, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def sha(p: Path) -> str:
    """Hash of a text input. Line endings are ignored, so a Windows checkout (CRLF) and a
    Linux one (LF, as git stores it) give the same hash and the index is not taken as stale."""
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def policy_summary(p: dict) -> str:
    """What a policy is about: used to pick likely policies, never as evidence."""
    outline = p.get("outline") or []
    parts = [f"{p['policy']} – {p.get('title') or ''}"]
    if p.get("purpose"):
        parts.append(f"Purpose: {p['purpose']}")
    if outline:
        parts.append("Sections: " + "; ".join(o.split(" ", 1)[-1] for o in outline))
    return "\n".join(parts)


def load_model(name: str = MODEL):
    try:  # this network intercepts TLS; verify against the Windows store, not certifi
        import truststore
        truststore.inject_into_ssl()
    except ImportError:
        pass
    from sentence_transformers import SentenceTransformer
    try:  # the copy already on disk (baked into the Docker image): no network call at start
        return SentenceTransformer(name, device="cpu", local_files_only=True)
    except Exception:  # first run on a new machine: download it once (~1.3 GB for bge-large)
        return SentenceTransformer(name, device="cpu")


def embed(model, texts: list[str], parts: Path, tag: str) -> np.ndarray:
    parts.mkdir(parents=True, exist_ok=True)
    blocks, t0 = [], time.time()
    n_blocks = (len(texts) + BLOCK - 1) // BLOCK
    for b in range(n_blocks):
        f = parts / f"{tag}_{b:04d}.npy"
        if not f.exists():
            v = model.encode(texts[b * BLOCK:(b + 1) * BLOCK], batch_size=16,
                             normalize_embeddings=True, convert_to_numpy=True)
            np.save(f, v.astype(np.float32))
        blocks.append(np.load(f))
        done = min((b + 1) * BLOCK, len(texts))
        rate = done / max(time.time() - t0, 1e-9)
        print(f"  {tag}: {done}/{len(texts)} embedded ({rate:.1f}/s)", file=sys.stderr, flush=True)
    return np.vstack(blocks)


def text_hash(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()[:20]


def previous_vectors(out: Path, kind: str) -> dict[str, np.ndarray]:
    """hash -> vector from the index being replaced (empty if none, or another model built it)."""
    hp, ep, mp = out / f"{kind}_hashes.json", out / f"{kind}_emb.npy", out / "meta.json"
    if not (hp.exists() and ep.exists() and mp.exists()):
        return {}
    if json.loads(mp.read_text()).get("model") != MODEL:
        return {}
    hashes, emb = json.loads(hp.read_text()), np.load(ep)
    if len(hashes) != len(emb):
        return {}
    return dict(zip(hashes, emb))


def embed_reusing(model, texts: list[str], out: Path, kind: str, parts: Path) -> np.ndarray:
    """Vectors for texts, reusing the previous index's vector wherever the text is unchanged."""
    old = previous_vectors(out, kind)
    hashes = [text_hash(t) for t in texts]
    todo = [i for i, h in enumerate(hashes) if h not in old]
    print(f"  {kind}: {len(texts) - len(todo)} reused, {len(todo)} to embed", file=sys.stderr, flush=True)
    new = embed(model, [texts[i] for i in todo], parts, f"{kind}_new") if todo else None
    got = dict(zip(todo, new)) if todo else {}
    vecs = np.vstack([got[i] if i in got else old[h] for i, h in enumerate(hashes)]).astype(np.float32)
    return vecs, hashes


def bm25_index(texts: list[str], out: Path):
    import bm25s
    idx = bm25s.BM25()  # Lucene-style BM25, k1=1.5, b=0.75
    idx.index([tokens(t) for t in texts], show_progress=False)
    idx.save(str(out))
    return idx


COMMON_SHARE = 0.10


def search_texts(chunks: list[dict], data: Path) -> tuple[list[str], list[str]]:
    """Each clause's context_text plus the definitions of the terms it uses,
    and the common terms left out."""
    from collections import Counter
    from defined_terms import DefinedTerms
    terms = DefinedTerms(data)
    found = [terms.find(c["policy"], c["text"]) for c in chunks]
    share = Counter(d["term"] for f in found for d in {x["term"]: x for x in f}.values())
    common = sorted(t for t, k in share.items() if k / max(len(chunks), 1) > COMMON_SHARE)
    texts = []
    for c, f in zip(chunks, found):
        lines = [f"{d['term']}: {' '.join(d['definition'].split())}" for d in f if d["term"] not in common]
        texts.append(c["context_text"] + ("\nDefined terms:\n" + "\n".join(lines) if lines else ""))
    return texts, common


def build(data: Path, out: Path, model=None, log=lambda m: print(m, file=sys.stderr, flush=True),
          defs: bool = False) -> dict:
    """Build (or update) the index in `out` from the split policies in `data`.
    Vectors of texts the index in `out` already holds are reused. Returns meta."""
    data, out = Path(data), Path(out)
    out.mkdir(parents=True, exist_ok=True)

    chunks = read_jsonl(data / "chunks.jsonl")
    policies = read_jsonl(data / "policies.jsonl")
    inputs = {"chunks.jsonl": sha(data / "chunks.jsonl"), "policies.jsonl": sha(data / "policies.jsonl")}
    if defs:
        inputs["definitions.jsonl"] = sha(data / "definitions.jsonl")

    # embedding blocks from an older split must not be reused
    parts = out / "parts"
    stamp = parts / "inputs.json"
    if stamp.exists() and json.loads(stamp.read_text()) != inputs:
        for f in parts.glob("*.npy"):
            f.unlink()
    parts.mkdir(parents=True, exist_ok=True)
    stamp.write_text(json.dumps(inputs))

    chunk_ids = [c["id"] for c in chunks]
    assert len(set(chunk_ids)) == len(chunk_ids), "duplicate chunk ids"
    common = []
    if defs:
        chunk_texts, common = search_texts(chunks, data)
        log(f"definitions added to search text; left out as too common: {', '.join(common)}")
    else:
        chunk_texts = [c["context_text"] for c in chunks]
    pol_ids = [p["policy"] for p in policies]
    pol_texts = [policy_summary(p) for p in policies]

    t0 = time.time()
    log(f"keyword indexes: {len(chunks)} chunks, {len(policies)} policies")
    bm25_index(chunk_texts, out / "chunk_bm25")
    bm25_index(pol_texts, out / "policy_bm25")

    if model is None:
        log(f"loading {MODEL}")
        model = load_model()
    pol_emb, pol_hashes = embed_reusing(model, pol_texts, out, "policy", parts)
    chunk_emb, chunk_hashes = embed_reusing(model, chunk_texts, out, "chunk", parts)

    np.save(out / "chunk_emb.npy", chunk_emb)
    np.save(out / "policy_emb.npy", pol_emb)
    (out / "chunk_hashes.json").write_text(json.dumps(chunk_hashes))
    (out / "policy_hashes.json").write_text(json.dumps(pol_hashes))
    (out / "chunk_ids.json").write_text(json.dumps(chunk_ids))
    (out / "policy_ids.json").write_text(json.dumps(pol_ids))

    tok_lens = [len(model.tokenizer(t, add_special_tokens=True)["input_ids"]) for t in chunk_texts]
    meta = {
        "model": MODEL, "dims": int(chunk_emb.shape[1]), "query_prefix": QUERY_PREFIX,
        "max_seq_length": model.max_seq_length,
        "chunks": len(chunk_ids), "policies": len(pol_ids), "inputs": inputs,
        "definitions_in_search": {"on": defs, "left_out": common},
        "chunk_tokens": {"median": int(np.median(tok_lens)), "max": int(max(tok_lens)),
                         "over_limit": int(sum(n > model.max_seq_length for n in tok_lens))},
        "built": time.strftime("%Y-%m-%d %H:%M:%S"), "seconds": round(time.time() - t0),
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    return meta


def definition_text(d: dict) -> str:
    return f"{d['term']}: {d['definition']}"


def build_definitions(data: Path, index: Path, model=None,
                      log=lambda m: print(m, file=sys.stderr, flush=True)) -> dict:
    """A small index of the definitions themselves (index/defs/), so a question can find a
    definition by what it says ("physical therapy" -> the Hospice Care definition), not only
    through a clause that uses the term. One unit per definition in definitions.jsonl (each P&P's
    own DEFINITIONS section and the AA.1000 glossary). Separate from the clause index, which it
    leaves untouched; unchanged definitions keep their vectors."""
    data, out = Path(data), Path(index) / "defs"
    out.mkdir(parents=True, exist_ok=True)
    defs = read_jsonl(data / "definitions.jsonl")
    inputs = {"definitions.jsonl": sha(data / "definitions.jsonl")}
    parts = out / "parts"
    stamp = parts / "inputs.json"
    if stamp.exists() and json.loads(stamp.read_text()) != inputs:
        for f in parts.glob("*.npy"):
            f.unlink()
    parts.mkdir(parents=True, exist_ok=True)
    stamp.write_text(json.dumps(inputs))

    ids = [d["id"] for d in defs]   # row order; one term can have several wordings (same id)
    texts = [definition_text(d) for d in defs]
    t0 = time.time()
    log(f"definitions index: {len(defs)} definitions")
    bm25_index(texts, out / "def_bm25")
    if model is None:
        log(f"loading {MODEL}")
        model = load_model()
    emb, hashes = embed_reusing(model, texts, out, "def", parts)
    np.save(out / "def_emb.npy", emb)
    (out / "def_hashes.json").write_text(json.dumps(hashes))
    (out / "def_ids.json").write_text(json.dumps(ids))
    meta = {"model": MODEL, "dims": int(emb.shape[1]), "definitions": len(ids), "inputs": inputs,
            "built": time.strftime("%Y-%m-%d %H:%M:%S"), "seconds": round(time.time() - t0)}
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/policies")
    ap.add_argument("--out", default="data/index")
    ap.add_argument("--defs", action="store_true", help="add defined terms' definitions to the search text")
    ap.add_argument("--definitions-only", action="store_true",
                    help="build only the searchable-definitions index (out/defs), not the clause index")
    a = ap.parse_args()
    if a.definitions_only:
        print(json.dumps(build_definitions(Path(a.data), Path(a.out)), indent=2))
        return
    print(json.dumps(build(Path(a.data), Path(a.out), defs=a.defs), indent=2))


if __name__ == "__main__":
    main()
