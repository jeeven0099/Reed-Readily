"""Hybrid search over the policy clauses. Local and free: no API calls.

For a query (a Guide obligation, or a questionnaire question) three rankings
are made and merged with reciprocal rank fusion (RRF):

  1. meaning   - bge-large vectors of each clause's context_text
  2. keywords  - BM25 over normalised tokens ("twelve (12)" == "12",
                 "authorization" == "authorize"), plus any alias terms given
  3. policy    - which *policies* the query is about (title + purpose +
                 outline), so every clause of a well-matching policy gets a
                 smaller boost. This never adds evidence of its own.

Optionally, `prefer` names the policies a rule is known to belong to, or
`program` names the program and they are picked by title (program="ECM": the
policies with ECM / Enhanced Care Management in the title). They get 3 of every 4
result slots; the 4th slot goes to the best clause from all other policies, so
an answer that lives elsewhere (e.g. a deadline set in a general UM policy)
can still reach Reed.

Two steps can then add clauses after the top k, each marked with the
clause that led to it (`via`) and how (`how`):
  neighbours - the clauses just before and after each top clause in the same
               policy section (a policy often states a rule in II.G and its
               process in II.H);
  follow     - one step along references: when a top clause (or an added
               neighbour) says "in accordance with GG.1508", GG.1508's best
               clauses for the same query.
Both only add clauses that already rank fairly well for the query (top 50 for
neighbours, top 100 via references), so they cannot pull in off-topic text.

Defaults, chosen on the hospice, ECM and paraphrase test sets
(readily/eval_search.py): neighbours ON (it found the right clause for hospice
Q25 and ECM A36 at ~3.5 extra clauses per query); follow OFF (it never reached a
right answer the other steps missed, and it adds near-answers such as other
authorization rules, which could tempt a false "covered").

    python readily/search.py "how many days to decide on an ECM authorization" [-k 8] [--alias presumptive] [--program ECM] [--no-neighbours] [--follow]
"""
import argparse, json, re, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from textnorm import tokens  # noqa: E402
from build_index import read_jsonl, sha  # noqa: E402
import embedder as E  # noqa: E402

RRF_K = 60          # standard RRF constant: damps the difference between rank 1 and rank 2
DEPTH = 200         # ranks below this contribute nothing
POLICY_WEIGHT = 0.5  # a policy-level match counts half as much as a clause-level one
KEYWORD_WEIGHT = 0.5  # keyword ranking counts half as much as meaning (chosen on the
                      # hospice + ECM test sets: results are flat from 0.75 to 0.25)
# program -> pattern matched against policy titles to pick its policies
PROGRAMS = {
    "ECM": r"\bECM\b|Enhanced Care Management",
}
# Not "hospice": favouring GG.1503 (the only hospice policy) pushed hospice Q6,
# whose answer is in another policy, from rank 6 to 12. With one policy there
# is nothing to choose between, so the questionnaire runs without a program.
PREFER_EVERY = 4     # with `prefer`: every 4th result slot comes from the other policies
NEIGHBOUR_DEPTH = 50   # with `neighbours`: a neighbour is added only if it ranks in the top 50
NEIGHBOUR_MAX = 4      # with `neighbours`: at most this many clauses added
MAX_PER_POLICY = None  # with a number: at most this many clauses read from any one policy; the
                       # places it frees go to the best clauses from other policies
READ_WHOLE_WORDS = 400  # read_whole: Reed reads the largest whole part of a found clause's
                        # lettered item (the item itself, a numbered sub-item, a table) that
                        # stays within this many words
FOLLOW_DEPTH = 100     # with `follow`: a referenced clause is added only if it ranks in the top 100
FOLLOW_PER_POLICY = 2  # with `follow`: best clauses taken from each cited policy
FOLLOW_MAX = 4         # with `follow`: at most this many clauses added
LINK_DEPTH = 100       # with `link`: a best-match clause from the other section (Policy <->
                       # Procedure) of the same policy is added only if it ranks in the top 100
LINK_MAX = 4           # with `link`: at most this many clauses added
DEF_K = 3              # searchable definitions: at most this many found per question
DEF_MIN_MEANING = 0.0  # ... and only those at least this similar in meaning (set from the data)
# glossary (experiment, off by default): the question's closest definitions steer the search.
#   "expand": their terms are added to the keyword query (at half weight);
#   "layer":  clauses that use one of their terms get a fourth RRF ranking;
#   "both":   the two together. Measured in EXPERIMENTS.md 3.16.
GLOSSARY_N = 3            # definitions taken per question
GLOSSARY_MAX_SHARE = 0.02  # ... only terms used by at most this share of all clauses
GLOSSARY_WEIGHT = 0.5      # weight of the definition layer in RRF
GLOSSARY_EXPAND_WEIGHT = 0.5  # weight of the added term tokens inside the keyword score
# "Section III.F", "Section III. C-E", "Section II.B.2": a reference to a lettered item.
SECTION_REF = re.compile(r"Sections?\s+(III|II)\.\s?([A-Z])(?:\s?[-\u2013]\s?([A-Z]))?((?:\.\d+)*)")
# ... unless another policy is named right after it ("of CalOptima Health Policy GG.1500")
OTHER_POLICY_AFTER = re.compile(r"^[\s.,]*(?:above|below)?[\s,]*(?:of|in)\s+(?:CalOptima Health\s+)?Polic(?:y|ies)\s+[A-Z]{2}\.\d", re.I)
# with `rerank`: a cross-encoder reads the query and each of the top RERANK_DEPTH
# clauses together and re-orders them. Everything below that keeps its place.
RERANKER = "BAAI/bge-reranker-large"
RERANK_MAXLEN = {"BAAI/bge-reranker-large": 512, "BAAI/bge-reranker-v2-m3": 1024}
RERANK_DEPTH = 40
RERANK_BLEND = 0.0     # 0 = order by the reranker alone; >0 also counts the hybrid rank (RRF)

# DHCS writes "the MCP" (managed care plan); the plan's own policies write their
# name. Left as is, "MCP" makes the few clauses that use it (about moving
# members between plans) look relevant to every DHCS question. So a query's
# "the MCP"/"MCPs" becomes the plan's name, unless the words before it say it
# is a different plan ("the previous MCP", "the Member's respective MCP").
PLAN_NAME = "CalOptima Health"
OTHER_PLAN = {"previous", "prior", "former", "new", "respective", "other", "another",
              "receiving", "sending", "transitioning", "enrolling", "different"}
_MCP = re.compile(r"\b(?:(?:[Tt]he|[Aa]n?)\s+)?MCPs?\b")


def plan_terms(text: str, plan: str = PLAN_NAME) -> str:
    def sub(m):
        before = text[:m.start()].split()[-1:]
        if before and before[0].lower().strip(",;:()") in OTHER_PLAN:
            return m.group(0)
        return plan
    return _MCP.sub(sub, text)


def interleave(preferred: list[int], others: list[int], every: int = PREFER_EVERY) -> list[int]:
    """Preferred rows, with the best remaining other row in every `every`-th slot.
    When one list runs out the other continues."""
    out, p, o = [], iter(preferred), iter(others)
    while True:
        src = o if len(out) % every == every - 1 else p
        nxt = next(src, None)
        if nxt is None:
            src = p if src is o else o
            nxt = next(src, None)
            if nxt is None:
                return out
        out.append(nxt)


def rrf(scores: np.ndarray, depth: int = DEPTH) -> np.ndarray:
    """1/(k+rank) for the top `depth` rows, 0 elsewhere; rows with score <= 0 get 0."""
    out = np.zeros(len(scores))
    top = np.argsort(-scores)[:depth]
    top = top[scores[top] > 0]
    out[top] = 1.0 / (RRF_K + np.arange(1, len(top) + 1))
    return out


def round_robin(lists, fill, depth=200):
    """Merge rankings by taking turns: 1st of each list, then 2nd of each, ...
    (skipping repeats), then the rest of `fill` in its own order."""
    seen, out = set(), []
    for r in range(depth):
        for lst in lists:
            if r < len(lst) and int(lst[r]) not in seen:
                seen.add(int(lst[r]))
                out.append(int(lst[r]))
    return np.array(out + [int(i) for i in fill if int(i) not in seen])


class Searcher:
    def __init__(self, index_dir="data/index", data_dir="data/policies", model=None, embedder=None):
        """embedder: how queries become vectors (embedder.from_env() by default: the model in
        this process). model: an already loaded SentenceTransformer for it to use."""
        import bm25s
        idx, data = Path(index_dir), Path(data_dir)
        self.meta = json.loads((idx / "meta.json").read_text())
        for name, h in self.meta["inputs"].items():
            if sha(data / name) != h:
                raise SystemExit(f"index is stale: {name} changed since build_index.py ran")
        self.chunks = read_jsonl(data / "chunks.jsonl")
        self.policies = {p["policy"]: p for p in read_jsonl(data / "policies.jsonl")}
        ids = json.loads((idx / "chunk_ids.json").read_text())
        assert ids == [c["id"] for c in self.chunks]
        self.pol_ids = json.loads((idx / "policy_ids.json").read_text())
        self.chunk_emb = np.load(idx / "chunk_emb.npy")
        self.pol_emb = np.load(idx / "policy_emb.npy")
        self.chunk_bm25 = bm25s.BM25.load(str(idx / "chunk_bm25"))
        self.pol_bm25 = bm25s.BM25.load(str(idx / "policy_bm25"))
        self._shape()
        self.embedder = embedder or E.from_env(st_model=model)
        for key, want in (("model", self.embedder.model), ("dims", self.embedder.dim),
                          ("query_prefix", self.embedder.query_prefix)):
            if self.meta.get(key) != want:
                raise E.EmbedMismatch(f"the index was built with {key} {self.meta.get(key)!r}, "
                                      f"but queries would be embedded with {want!r}")
        self.embedder.check()   # loads the model and checks its dimensions
        self.reranker, self._rr_cache, self.reranker_name = None, {}, RERANKER
        self.index_dir, self.data_dir, self._defs, self._uses = idx, data, None, None

    def _shape(self):
        """What the steps after ranking need from self.chunks (in document order) and
        self.pol_ids: each clause's policy row, each policy's clauses, and each clause's
        neighbours: the adjacent clauses of the same policy section (-1 = none)."""
        pol_row = {p: i for i, p in enumerate(self.pol_ids)}
        self.chunk_pol = np.array([pol_row[c["policy"]] for c in self.chunks], dtype=int)
        self.pol_rows = {p: np.flatnonzero(self.chunk_pol == r) for p, r in pol_row.items()}
        same = lambda a, b: (self.chunks[a]["policy"], self.chunks[a]["section"]) == \
                            (self.chunks[b]["policy"], self.chunks[b]["section"])
        n = len(self.chunks)
        self.prev = np.array([i - 1 if i > 0 and same(i, i - 1) else -1 for i in range(n)], dtype=int)
        self.next = np.array([i + 1 if i < n - 1 and same(i, i + 1) else -1 for i in range(n)], dtype=int)
        self._idx_of, self._unit_cache = None, {}

    def _hit_ranks(self, dense, kw):
        """Each clause's meaning rank and keyword rank (None: no keyword in common), from the
        meaning and keyword scores _order returned."""
        d = np.argsort(np.argsort(-dense)) + 1
        k = np.argsort(np.argsort(-kw)) + 1
        return (lambda i: int(d[i])), (lambda i: int(k[i]) if kw[i] > 0 else None)

    def _def_index(self):
        """The searchable-definitions index (build_index.py --definitions-only), loaded on first use."""
        if self._defs is None:
            import bm25s
            d = self.index_dir / "defs"
            if not (d / "meta.json").exists():
                raise SystemExit("no definitions index: run build_index.py --definitions-only")
            meta = json.loads((d / "meta.json").read_text())
            for name, h in meta["inputs"].items():
                if sha(self.data_dir / name) != h:
                    raise SystemExit(f"definitions index is stale: {name} changed")
            rows = read_jsonl(self.data_dir / "definitions.jsonl")
            assert json.loads((d / "def_ids.json").read_text()) == [r["id"] for r in rows]
            self._defs = {"rows": rows, "emb": np.load(d / "def_emb.npy"),
                          "bm25": bm25s.BM25.load(str(d / "def_bm25"))}
        return self._defs

    def _glossary_uses(self) -> list[np.ndarray]:
        """For each row of the definitions index: the clauses that use its term (as
        defined_terms.py links them: own P&P first, then the glossary). Empty when
        the term is used by more than GLOSSARY_MAX_SHARE of all clauses."""
        if self._uses is None:
            from defined_terms import DefinedTerms
            D, dt = self._def_index(), DefinedTerms(self.data_dir)
            row = {r["id"]: j for j, r in enumerate(D["rows"])}
            hits = [[] for _ in D["rows"]]
            for i, c in enumerate(self.chunks):
                for d in dt.find(c["policy"], c["text"]):
                    if d["def_id"] in row:
                        hits[row[d["def_id"]]].append(i)
            cap = max(1, GLOSSARY_MAX_SHARE * len(self.chunks))
            self._uses = [np.array(h if len(h) <= cap else [], dtype=int) for h in hits]
        return self._uses

    def _glossary(self, q, toks):
        """The question's closest definitions (meaning + keyword over the definitions
        index), keeping only those whose term is rare enough: (rows, scores)."""
        D, uses = self._def_index(), self._glossary_uses()
        fscore = rrf(D["emb"] @ q) + KEYWORD_WEIGHT * rrf(self._bm25(D["bm25"], toks))
        top = [j for j in np.argsort(-fscore, kind="stable")[:GLOSSARY_N] if fscore[j] > 0 and len(uses[j])]
        return top, fscore

    def definitions(self, query: str, k: int = DEF_K, min_meaning: float = DEF_MIN_MEANING,
                    aliases=(), rewrite=True) -> list[dict]:
        """Definitions whose text answers the query, found by what they say rather than
        through a clause that uses the term. Ranked like clauses (meaning + keyword, RRF);
        a definition is kept only if its meaning similarity reaches min_meaning, so a
        question no definition speaks to gets none. Each result: the definitions.jsonl
        row plus meaning (cosine), rank."""
        D = self._def_index()
        if rewrite:
            query = plan_terms(query)
        q = self.embedder.query(query)
        dense = D["emb"] @ q
        kw = self._bm25(D["bm25"], tokens(" ".join([query, *aliases])))
        score = rrf(dense) + KEYWORD_WEIGHT * rrf(kw)
        out = []
        for r, i in enumerate(np.argsort(-score)[:k], 1):
            if dense[i] >= min_meaning:
                out.append({**D["rows"][i], "meaning": round(float(dense[i]), 3), "rank": r})
        return out

    def program_policies(self, program: str) -> list[str]:
        """The policies whose title matches the program's pattern."""
        pat = re.compile(PROGRAMS[program], re.I)
        return sorted(p for p, r in self.policies.items() if pat.search(r.get("title") or ""))

    def chunk_pol_ids_in(self, pols) -> np.ndarray:
        """Boolean per clause: does it belong to one of `pols`?"""
        unknown = set(pols) - set(self.policies)
        if unknown:
            raise ValueError(f"unknown policies: {sorted(unknown)}")
        return np.isin([c["policy"] for c in self.chunks], list(pols))

    def _bm25(self, index, toks: list[str]) -> np.ndarray:
        toks = [t for t in toks if t in index.vocab_dict]
        return index.get_scores(toks) if toks else np.zeros(index.scores["num_docs"])

    def search(self, query: str, k: int = 8, aliases=(), policies=None, prefer=None,
               program=None, mode="hybrid", rewrite=True, kw_weight=None,
               neighbours=True, follow=False, link=False, rerank=False, rerank_depth=None,
               rerank_blend=None, parts=None, parts_with_full=True,
               max_per_policy=MAX_PER_POLICY, glossary=None) -> list[dict]:
        """mode: hybrid (default), or meaning / keyword / no-policy to measure the parts.
        policies: search only these. prefer: favour these; program: favour the
        program's policies (see module docstring).
        rewrite: replace "the MCP" with the plan's name (see plan_terms).
        neighbours / follow: after the top k, add nearby clauses and clauses
        reached through references (see module docstring).
        max_per_policy: no policy fills more than this many of the clauses read
        (top k plus neighbours); freed places go to other policies' best clauses.
        glossary: None (default), "expand", "layer" or "both" (see GLOSSARY_N)."""
        if program and not prefer:
            prefer = self.program_policies(program)
        if rewrite:
            query = plan_terms(query)
            parts = [plan_terms(p) for p in parts or []]
        rr_opts = ((rerank_depth or RERANK_DEPTH, RERANK_BLEND if rerank_blend is None else rerank_blend)
                   if rerank else None)
        order, score, dense, kw, rr = self._order(query, aliases, policies, mode, kw_weight, rr_opts,
                                                  glossary)
        if parts:  # one ranking per part; take turns so every part gets slots
            lists = [self._order(p, aliases, policies, mode, kw_weight, rr_opts, glossary)[0]
                     for p in parts]
            order = round_robin(([order] if parts_with_full else []) + lists, fill=order)
        if prefer:
            pref = self.chunk_pol_ids_in(prefer)
            order = interleave([i for i in order if pref[i]], [i for i in order if not pref[i]])

        meaning_rank, keyword_rank = self._hit_ranks(dense, kw)

        def hit(i, via=None, how=None):
            c = self.chunks[i]
            return {
                "id": c["id"], "policy": c["policy"],
                "title": self.policies[c["policy"]].get("title"),
                "pages": [c["page_start"], c["page_end"]], "text": c["text"],
                "score": round(float(score[i]), 5),
                "meaning_rank": meaning_rank(i),
                "keyword_rank": keyword_rank(i),
                "via": via, "how": how,
                "rerank_score": rr.get(i),
                "members": c.get("members"),   # windows index: the clauses a unit is made of
            }

        pos = np.empty(len(order), dtype=int)       # each clause's place in the ranking
        pos[np.asarray(order)] = np.arange(len(order))
        if not max_per_policy:
            top = list(order[:k])
            seen = set(top)
            added = self._neighbours(top, pos, seen) if neighbours else []
        else:
            top, added, seen = self._capped(order, pos, k, neighbours, max_per_policy)
        if follow:
            added += self._follow(top + [j for j, _, _ in added], pos, seen)
        if link:
            added += self._link(top + [j for j, _, _ in added], pos, seen)
        return [hit(i) for i in top] + [hit(i, via, how) for i, via, how in added]

    def _order(self, query, aliases, policies, mode, kw_weight, rr_opts, glossary=None):
        """Rank every clause for one query: (order, score, dense, kw, rerank scores)."""
        q = self.embedder.query(query)
        toks = tokens(" ".join([query, *aliases]))

        pol_rank = rrf(self.pol_emb @ q) + rrf(self._bm25(self.pol_bm25, toks))
        dense = self.chunk_emb @ q
        kw = self._bm25(self.chunk_bm25, toks)
        w = KEYWORD_WEIGHT if kw_weight is None else kw_weight
        layer = None
        if glossary:
            if glossary not in ("expand", "layer", "both"):
                raise ValueError(f"unknown glossary option: {glossary}")
            top_defs, fscore = self._glossary(q, toks)
            if glossary in ("expand", "both"):
                rows = self._def_index()["rows"]
                extra = [t for j in top_defs for t in tokens(rows[j]["term"])]
                kw = kw + GLOSSARY_EXPAND_WEIGHT * self._bm25(self.chunk_bm25, extra)
            if glossary in ("layer", "both"):
                layer = np.zeros(len(self.chunks))
                uses = self._glossary_uses()
                for j in top_defs:
                    layer[uses[j]] += fscore[j]
        score = {"meaning": dense, "keyword": kw,
                 "no-policy": rrf(dense) + w * rrf(kw),
                 "hybrid": rrf(dense) + w * rrf(kw) + POLICY_WEIGHT * rrf(pol_rank)[self.chunk_pol]}[mode]
        if layer is not None:
            score = score + GLOSSARY_WEIGHT * rrf(layer)

        if policies:  # restrict to a set of policy ids
            score = np.where(self.chunk_pol_ids_in(policies), score, 0)

        order = np.argsort(-score)
        rr = {}
        if rr_opts:
            order, rr = self._rerank(query, order, score, *rr_opts)
        return order, score, dense, kw, rr

    def _rerank(self, query, order, score, depth, blend):
        """Re-order the top `depth` clauses by a cross-encoder's score for
        (query, clause search text). Scores are cached per (query, clause)."""
        if self.reranker is None:
            from sentence_transformers import CrossEncoder
            self.reranker = CrossEncoder(self.reranker_name, device="cpu",
                                         max_length=RERANK_MAXLEN.get(self.reranker_name, 512))
        cand = [int(i) for i in order[:depth] if score[i] > 0]
        todo = [i for i in cand if (self.reranker_name, query, i) not in self._rr_cache]
        if todo:
            got = self.reranker.predict([(query, self.chunks[i]["context_text"]) for i in todo],
                                        batch_size=8, show_progress_bar=False)
            for i, v in zip(todo, got):
                self._rr_cache[(self.reranker_name, query, i)] = float(v)
        rr = {i: self._rr_cache[(self.reranker_name, query, i)] for i in cand}
        by_rr = sorted(cand, key=lambda i: -rr[i])
        if blend:
            r_rank = {i: n for n, i in enumerate(by_rr, 1)}
            h_rank = {i: n for n, i in enumerate(cand, 1)}
            by_rr = sorted(cand, key=lambda i: -(1 / (RRF_K + r_rank[i]) + blend / (RRF_K + h_rank[i])))
        head = set(cand)
        return np.array(by_rr + [i for i in order if i not in head]), rr

    def _capped(self, order, pos, k, neighbours, cap):
        """Top k and neighbours as usual, but no policy gets more than `cap` of them;
        the places this frees (up to k + NEIGHBOUR_MAX in all, the most the uncapped
        list can hold) go to the next best clauses from other policies."""
        count = {}
        def room(i):
            return count.get(self.chunks[i]["policy"], 0) < cap
        def take(i):
            p = self.chunks[i]["policy"]
            count[p] = count.get(p, 0) + 1
        top = []
        for i in order:
            if len(top) >= k:
                break
            if room(i):
                top.append(int(i)); take(i)
        seen = set(top)
        added = []
        if neighbours:
            for i, via, how in self._neighbours(top, pos, set(seen), limit=10 * NEIGHBOUR_MAX):
                if len(added) >= NEIGHBOUR_MAX:
                    break
                if room(i):
                    seen.add(i); take(i); added.append((i, via, how))
            budget = k + NEIGHBOUR_MAX
            uncapped = k + len(self._neighbours(list(order[:k]), pos, set(order[:k])))
            for i in order:
                if len(top) + len(added) >= min(budget, max(uncapped, k)):
                    break
                if i not in seen and room(i):
                    seen.add(int(i)); take(i); added.append((int(i), None, "other_policy"))
        return top, added, seen

    def _neighbours(self, top, pos, seen, limit=NEIGHBOUR_MAX):
        """The clause before and after each top clause, in the same policy
        section, if it ranks in the top NEIGHBOUR_DEPTH."""
        extra = []
        for i in top:
            for j in (self.prev[i], self.next[i]):
                if j >= 0 and j not in seen and pos[j] < NEIGHBOUR_DEPTH:
                    seen.add(j)
                    extra.append((j, self.chunks[i]["id"], "neighbour"))
                    if len(extra) >= limit:
                        return extra
        return extra

    def _follow(self, sources, pos, seen):
        """One step along references: for each source clause that cites another
        (indexed) policy, that policy's best clauses for the same query, if they
        rank in the top FOLLOW_DEPTH. A policy is followed once, from the
        highest-ranked clause that cites it."""
        done, extra = set(), []
        for i in sources:
            c = self.chunks[i]
            for p in c["policies_cited"]:
                if p == c["policy"] or p in done or p not in self.pol_rows:
                    continue
                done.add(p)
                rows = self.pol_rows[p]
                best = [j for j in rows[np.argsort(pos[rows])]
                        if j not in seen and pos[j] < FOLLOW_DEPTH][:FOLLOW_PER_POLICY]
                for j in best[:FOLLOW_MAX - len(extra)]:
                    seen.add(j)
                    extra.append((j, c["id"], "reference"))
                if len(extra) >= FOLLOW_MAX:
                    return extra
        return extra


    @staticmethod
    def _item(label: str):
        """("II", "II.F") for a clause label inside a lettered item, else (None, None)."""
        m = re.match(r"(III|II)\.([A-Z])(?=$|[.#'])", label)
        return (m.group(1), m.group(0)) if m else (None, None)

    def _item_rows(self, policy: str, item: str) -> list[int]:
        return [j for j in self.pol_rows.get(policy, [])
                if self.chunks[j]["label"] == item
                or self.chunks[j]["label"].startswith((item + ".", item + "#", item + "'"))]

    def _link(self, sources, pos, seen):
        """Join Policy (Section II) and Procedure (Section III) of the same policy.
        For each source clause, in rank order:
          1. reference: each item of the same policy it points to ("Section III.F
             of this policy", or a bare "Section III.F"): that item's best-ranked
             clause, whatever its rank (the policy itself says to read it);
          2. match: the other section's best-ranked clause for this query, if it
             ranks in the top LINK_DEPTH (once per policy and section).
        read_whole then widens each added clause to its whole item."""
        extra, matched = [], set()
        def add(j, src, how):
            seen.add(j)
            extra.append((j, src, how))
            return len(extra) >= LINK_MAX
        for i in sources:
            c = self.chunks[i]
            pol = c["policy"]
            sec, item = self._item(c["label"])
            for m in SECTION_REF.finditer(c["text"]):
                if OTHER_POLICY_AFTER.match(c["text"][m.end():m.end() + 70]):
                    continue
                last = m.group(3) or m.group(2)
                for letter in map(chr, range(ord(m.group(2)), ord(last) + 1)):
                    target = f"{m.group(1)}.{letter}"
                    if target == item:
                        continue
                    sub = target + (m.group(4) or "")
                    rows = self._item_rows(pol, sub) or self._item_rows(pol, target)
                    if rows and not any(j in seen for j in rows):
                        if add(min(rows, key=lambda j: pos[j]), c["id"], "section reference"):
                            return extra
            if sec and (pol, sec) not in matched:
                matched.add((pol, sec))
                other = "III" if sec == "II" else "II"
                rows = [j for j in self.pol_rows.get(pol, [])
                        if self._item(self.chunks[j]["label"])[0] == other]
                best = min(rows, key=lambda j: pos[j], default=None)
                if best is not None and best not in seen and pos[best] < LINK_DEPTH:
                    shown = {self._item(self.chunks[j]["label"])[1] for j in seen
                             if self.chunks[j]["policy"] == pol}
                    if self._item(self.chunks[best]["label"])[1] not in shown:
                        if add(best, c["id"], "policy-procedure match"):
                            return extra
        return extra


    # ---- search small, read whole -------------------------------------------------
    def _members(self, policy: str, unit: str) -> list[int]:
        """The clauses, in document order, that make up `unit` (a label such as
        II.F.3): the unit's own text and everything under it."""
        key = (policy, unit)
        if key not in self._unit_cache:
            rows = self.pol_rows.get(policy, [])
            self._unit_cache[key] = [int(j) for j in rows
                                     if self.chunks[j]["label"] == unit
                                     or self.chunks[j]["label"].startswith((unit + ".", unit + "#"))]
        return self._unit_cache[key]

    @staticmethod
    def _units_of(label: str) -> list[str]:
        """The parts a clause sits in, largest first, from its lettered item down to
        itself: II.F.3.¶1(table)#3 -> II.F, II.F.3, II.F.3.¶1(table)#3 (the table
        heading node is skipped: it is not a part a reader would quote)."""
        base = label.split("#")[0]
        comps = base.split(".")
        out = [".".join(comps[:n]) for n in range(2, len(comps) + 1)]
        out = [u for u in out if not u.endswith("(table)")]
        if label not in out:
            out.append(label)
        return out

    def _heading(self, i: int, unit: str) -> str:
        """The headings above a unit, from the clause's search text: the lead-in
        lines of the parts that contain the unit, e.g. "II.F Notification and
        Validation Requirements"."""
        c = self.chunks[i]
        ctx = c["context_text"]
        ctx = ctx[: len(ctx) - len(c["text"])] if ctx.endswith(c["text"]) else ctx
        lines = [l for l in ctx.split("\n")[2:] if l.strip()]
        roman = unit.split(".")[0]
        keep = []
        for l in lines:
            tail = l.split(" ", 1)[0]
            full = f"{roman}.{tail}"
            if unit.startswith(full + ".") and full != unit:
                keep.append(f"{full} {l.split(' ', 1)[1] if ' ' in l else ''}".strip())
        return " / ".join(keep)

    def read_whole(self, hits: list[dict], max_words: int = READ_WHOLE_WORDS) -> list[dict]:
        """Turn found clauses into the parts Reed reads. For each found clause, the
        largest part of its lettered item that stays within `max_words`: the whole
        item when it fits (most do), else the numbered sub-item or table it sits in,
        else the clause alone. Found clauses inside the same part are merged; a part
        inside another shown part is dropped. Order follows the best-ranked find.
        Each part keeps its member clauses (id, pages, text) so a quote can be
        traced to the exact sub-item and page."""
        idx = self._idx_of
        if idx is None:
            idx = self._idx_of = {c["id"]: n for n, c in enumerate(self.chunks)}
        chosen = []   # [policy, unit, member idx list, [hits]]
        for h in hits:
            i = idx[h["id"]]
            c = self.chunks[i]
            pol, pick = c["policy"], None
            for u in self._units_of(c["label"]):
                mem = self._members(pol, u)
                if mem and sum(self.chunks[j]["words"] for j in mem) <= max_words:
                    pick = (u, mem)
                    break
            if pick is None:
                pick = (c["label"], [i])
            u, mem = pick
            # already shown: the clause is one of a chosen part's clauses (compare
            # clauses, not labels: a part that is a lead-in alone does not hold its children)
            inside = next((x for x in chosen if x[0] == pol and i in x[2]), None)
            if inside:
                inside[3].append(h)
                continue
            # this part may contain parts already chosen: absorb them
            absorbed = [x for x in chosen if x[0] == pol and set(x[2]) <= set(mem)]
            if absorbed:
                first = min(chosen.index(x) for x in absorbed)
                merged_hits = [hh for x in absorbed for hh in x[3]] + [h]
                for x in absorbed:
                    chosen.remove(x)
                chosen.insert(first, [pol, u, mem, merged_hits])
            else:
                chosen.append([pol, u, mem, [h]])
        out = []
        for pol, u, mem, found in chosen:
            first = found[0]
            pages = [min(self.chunks[j]["page_start"] for j in mem),
                     max(self.chunks[j]["page_end"] for j in mem)]
            out.append({
                **{k: first.get(k) for k in ("score", "meaning_rank", "keyword_rank", "via", "how",
                                              "rerank_score")},
                "id": f"{pol}:{u}", "policy": pol, "title": first["title"], "pages": pages,
                "text": "\n".join(self.chunks[j]["text"].strip() for j in mem),
                "heading": self._heading(mem[0], u),
                "words": sum(self.chunks[j]["words"] for j in mem),
                "found": [hh["id"] for hh in found],
                "members": [{"id": self.chunks[j]["id"], "text": self.chunks[j]["text"],
                             "pages": [self.chunks[j]["page_start"], self.chunks[j]["page_end"]]}
                            for j in mem],
            })
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("-k", type=int, default=8)
    ap.add_argument("--alias", action="append", default=[])
    ap.add_argument("--prefer", action="append", default=[])
    ap.add_argument("--program", choices=sorted(PROGRAMS))
    ap.add_argument("--no-neighbours", action="store_true", help="do not add adjacent clauses")
    ap.add_argument("--follow", action="store_true", help="follow references one step")
    ap.add_argument("--rerank", action="store_true", help="re-order the top 40 with the cross-encoder")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    for r in Searcher().search(a.query, a.k, a.alias, prefer=a.prefer or None,
                                    program=a.program, neighbours=not a.no_neighbours,
                                    follow=a.follow, rerank=a.rerank):
        via = f"  [{r['how']} of {r['via']}]" if r["via"] else ""
        print(f"{r['score']:.4f}  {r['id']}  p{r['pages'][0]}  "
              f"(meaning #{r['meaning_rank']}, keyword #{r['keyword_rank']})  {r['title']}{via}")
        print("    " + r["text"][:220].replace("\n", " "))


if __name__ == "__main__":
    main()
