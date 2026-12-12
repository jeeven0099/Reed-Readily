"""Saving to a private dataset (readily/persist.py), checked offline with a fake Hugging Face."""
import sys
import types
from pathlib import Path

import pytest
from huggingface_hub.utils import filter_repo_objects

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
import persist  # noqa: E402


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(persist, "STATUS", {"state": "off", "last_save": None, "error": None})
    monkeypatch.setattr(persist, "_saver", None)
    monkeypatch.delenv("READILY_SYNC_REPO", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)


def fake_hub(monkeypatch, private=True, download_error=None):
    """Stand-in for huggingface_hub: records calls, never touches the network."""
    calls = {}

    class Api:
        def repo_info(self, repo, repo_type):
            calls["info"] = (repo, repo_type)
            return types.SimpleNamespace(private=private)

    def snapshot_download(repo, **kw):
        if download_error:
            raise download_error
        calls["download"] = (repo, kw)

    class CommitScheduler:
        def __init__(self, **kw):
            calls["saver"] = kw

    hub = types.SimpleNamespace(HfApi=Api, snapshot_download=snapshot_download, CommitScheduler=CommitScheduler)
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    monkeypatch.setenv("READILY_SYNC_REPO", "owner/saved")
    monkeypatch.setenv("HF_TOKEN", "x")
    return calls


def test_off_unless_configured(tmp_path):
    assert persist.start(tmp_path)["state"] == "off"


def test_needs_a_token(tmp_path, monkeypatch):
    monkeypatch.setenv("READILY_SYNC_REPO", "owner/saved")
    s = persist.start(tmp_path)
    assert s["state"] == "error" and "HF_TOKEN" in s["error"]


def test_restores_then_saves_the_same_folder(tmp_path, monkeypatch):
    calls = fake_hub(monkeypatch)
    assert persist.start(tmp_path)["state"] == "on"
    repo, kw = calls["download"]
    assert repo == "owner/saved" and kw["repo_type"] == "dataset" and kw["local_dir"] == tmp_path
    saver = calls["saver"]
    assert saver["repo_id"] == "owner/saved" and saver["repo_type"] == "dataset"
    assert saver["folder_path"] == tmp_path
    assert kw["allow_patterns"] == saver["allow_patterns"] and kw["ignore_patterns"] == saver["ignore_patterns"]


def test_public_dataset_is_refused(tmp_path, monkeypatch):
    calls = fake_hub(monkeypatch, private=False)
    assert persist.start(tmp_path)["state"] == "error"
    assert "download" not in calls and "saver" not in calls


def test_failed_restore_keeps_saving_off(tmp_path, monkeypatch):
    """Saving over the dataset with the image's starting files would lose Alex's work."""
    calls = fake_hub(monkeypatch, download_error=OSError("network down"))
    s = persist.start(tmp_path)
    assert s["state"] == "error" and "saver" not in calls
    assert "network down" not in s["error"]          # the public health check gets the short reason only


def test_what_is_saved():
    paths = [
        "app/journal.jsonl",
        "app/guides/ecm-2026-01/decisions.json",
        "app/questionnaires/dhcs-hospice-apl25-008/answers.json",
        "app/library/policies/chunks.jsonl",
        "app/library/index/chunk_emb.npy",
        "app/library/pdfs/GG/GG.1503.pdf",
        "app/library/changes.jsonl",
        "llm/ledger.jsonl",
        "llm/responses/verdict.0123456789abcdef0123.json",
    ]
    skipped = [
        "app/guides/ecm-2026-01/decisions.json.tmp",
        "app/library/staging/ab12/upload.pdf",
        "app/staging/q-new-form-1765580000000/form.pdf",
        "app/library/staging/build-1a2b3c4d/index/chunk_emb.npy",
        "app/library/seed-a1b2c3/policies/chunks.jsonl",
        "app/library/old-20261212-101500/index/meta.json",
        "app/library/work/index/parts/block_0.npy",
        ".cache/huggingface/download/app/journal.jsonl.metadata",
        "index/chunk_emb.npy",
        "eval/verdict_labels.json",
        "policies/chunks.jsonl",
    ]
    kept = list(filter_repo_objects(paths + skipped, allow_patterns=persist.ALLOW, ignore_patterns=persist.IGNORE))
    assert kept == paths


def test_saves_once_more_when_the_site_stops(monkeypatch):
    """A deploy restarts the site: what was done since the last 2-minute save is saved first."""
    from concurrent.futures import Future
    pushed = []

    class Saver:
        def trigger(self):
            pushed.append(1)
            f = Future()
            f.set_result(None)
            return f

    persist.flush()                       # saving off: nothing to do, no error
    monkeypatch.setattr(persist, "_saver", Saver())
    persist.flush()
    assert pushed == [1]
