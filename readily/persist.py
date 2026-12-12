"""Keep Alex's saved work when the live site restarts.

The Space's disk is wiped whenever it restarts or is redeployed. To keep saved work, two settings
are needed: READILY_SYNC_REPO, a *private* Hugging Face dataset (e.g. "owner/reed-readily-data"),
and HF_TOKEN, a token that can write to that dataset. With both set:

  1. On start, the saved copy is downloaded over data/app and data/llm. The saved copy wins over
     the files that came with the code.
  2. After that, changed files are uploaded every few minutes as one commit, and once more on
     shutdown. Each upload is a commit, so the dataset's history doubles as a backup.

Rules:
  - If the download fails, saving stays off. Otherwise the image's starting files would be
    uploaded over the saved ones.
  - A dataset that is not private is refused.
  - Nothing is ever deleted on the dataset. The app does not delete saved files; it only replaces
    them. Upload staging folders, the library's temporary folders, build caches and *.tmp files are
    not saved.

With READILY_SYNC_REPO unset (a laptop, CI, the smoke test), this module does nothing.
"""
from __future__ import annotations

import os, time
from pathlib import Path

ALLOW = ["app/*", "llm/*"]                     # paths inside data/
IGNORE = ["*.tmp", "*/parts/*", ".cache/*",              # half-written files, build caches, download notes
          "app/staging/*", "app/library/staging/*", "app/library/seed-*", "app/library/old-*"]   # work folders
EVERY_MIN = 2                                  # at most ~2 minutes of work lost on a hard crash
STATUS: dict = {"state": "off", "last_save": None, "error": None}
_saver = None


def _log(msg: str) -> None:
    print(f"[saving] {msg}", flush=True)


def _fail(public: str, err: Exception | None = None) -> dict:
    """Saving is off. /api/health shows the short reason; the log also gets the error text."""
    STATUS.update(state="error", error=public)
    _log(f"OFF: {public}" + (f" - {type(err).__name__}: {err}" if err else ""))
    return STATUS


def start(data: Path) -> dict:
    """Restore saved work into `data`, then start saving it. Call once, before anything reads data/."""
    global _saver
    repo = os.environ.get("READILY_SYNC_REPO", "").strip()
    if not repo or _saver is not None:
        return STATUS
    if not os.environ.get("HF_TOKEN"):
        return _fail("HF_TOKEN is not set")
    from huggingface_hub import CommitScheduler, HfApi, snapshot_download

    api = HfApi()
    try:
        if not api.repo_info(repo, repo_type="dataset").private:
            return _fail("the dataset is public; saved work must go to a private dataset")
        t0 = time.time()
        snapshot_download(repo, repo_type="dataset", local_dir=data,
                          allow_patterns=ALLOW, ignore_patterns=IGNORE)
        _log(f"restored saved work in {time.time() - t0:.0f}s")
    except Exception as e:
        return _fail(f"could not restore saved work ({type(e).__name__}), so saving is off", e)

    class Saver(CommitScheduler):
        def push_to_hub(self):
            try:
                info = super().push_to_hub()
            except Exception as e:
                STATUS["error"] = f"last save failed ({type(e).__name__}); will retry"
                raise
            STATUS["error"] = None
            if info is not None:
                STATUS["last_save"] = time.strftime("%Y-%m-%d %H:%M:%S")
            return info

    try:
        _saver = Saver(repo_id=repo, repo_type="dataset", folder_path=data, every=EVERY_MIN,
                       allow_patterns=ALLOW, ignore_patterns=IGNORE, hf_api=api)
    except Exception as e:
        return _fail(f"could not start saving ({type(e).__name__})", e)
    STATUS.update(state="on", error=None)
    _log(f"saving changes every {EVERY_MIN} min")
    return STATUS


def flush(timeout: float = 20) -> None:
    """Save now, because the site is stopping (a deploy or restart): work finished since the last
    save is then not lost. The answer being worked on at that moment is, so a run is resumed by
    answering again; finished answers are skipped."""
    if _saver is None:
        return
    try:
        _saver.trigger().result(timeout=timeout)
        _log("saved before stopping")
    except Exception as e:
        _log(f"could not save before stopping - {type(e).__name__}: {e}")
