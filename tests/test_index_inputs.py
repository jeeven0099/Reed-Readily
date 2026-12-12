"""The search index must open on any machine the repo is checked out on.

search.Searcher refuses an index whose recorded input hashes differ from the policy files.
Git stores the files with LF line endings, a Windows checkout has CRLF, so the hash ignores
line endings; these tests pin that, and check the committed indexes against the committed
files (CI runs on Linux, so this is the check the deployed app depends on).
"""
import json
import re
from pathlib import Path

import pytest

from build_index import MODEL, sha

ROOT = Path(__file__).resolve().parent.parent
INDEXES = [("data/index", "data/policies"), ("data/app/library/index", "data/app/library/policies")]


def test_hash_ignores_line_endings(tmp_path):
    lf, crlf = tmp_path / "lf.jsonl", tmp_path / "crlf.jsonl"
    lf.write_bytes(b'{"a": 1}\n{"b": 2}\n')
    crlf.write_bytes(b'{"a": 1}\r\n{"b": 2}\r\n')
    assert sha(lf) == sha(crlf)


def test_hash_still_sees_content_changes(tmp_path):
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    a.write_bytes(b'{"a": 1}\n')
    b.write_bytes(b'{"a": 2}\n')
    assert sha(a) != sha(b)


@pytest.mark.parametrize("index_dir,data_dir", INDEXES)
def test_committed_index_matches_committed_policies(index_dir, data_dir):
    meta = json.loads((ROOT / index_dir / "meta.json").read_text(encoding="utf-8"))
    for name, recorded in meta["inputs"].items():
        assert sha(ROOT / data_dir / name) == recorded, f"{index_dir} is stale for {name}: rebuild it"


@pytest.mark.parametrize("index_dir,_", INDEXES)
def test_index_was_built_with_the_search_model(index_dir, _):
    meta = json.loads((ROOT / index_dir / "meta.json").read_text(encoding="utf-8"))
    assert meta["model"] == MODEL


def test_docker_image_bakes_in_the_search_model():
    """The image downloads the embedding model at build time; it must be the one the index uses."""
    baked = re.findall(r"SentenceTransformer\('([^']+)'", (ROOT / "Dockerfile").read_text(encoding="utf-8"))
    assert baked == [MODEL]
