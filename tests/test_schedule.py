from __future__ import annotations

from datetime import datetime

import pytest

from brief import __main__ as cli
from brief import ig_publish, store
from brief.config import settings
from brief.sample import sample_edition


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    object.__setattr__(settings, "data_dir", tmp_path / "data")
    monkeypatch.setenv("INSTAGRAM_ACCESS_TOKEN", "tok")
    monkeypatch.setattr(cli.time, "sleep", lambda s: None)
    ed = sample_edition()
    store.save(ed)
    monkeypatch.setattr("brief.pipeline.today", lambda: ed.date)
    return ed


def _fake_publish(monkeypatch, fail_times):
    calls = {"n": 0}

    def publish(ed, n, caption):
        calls["n"] += 1
        if calls["n"] <= fail_times:
            raise RuntimeError("geçici hata")
        m = settings.data_dir / "instagram_published" / f"{ed.date}.json"
        m.parent.mkdir(parents=True, exist_ok=True)
        m.write_text('{"media_id": "x"}')
        return "x"

    monkeypatch.setattr(ig_publish, "publish", publish)
    return calls


def test_retry_until_published(monkeypatch, env):
    calls = _fake_publish(monkeypatch, fail_times=2)
    assert not cli._publish_instagram(env)
    cli._retry_instagram(env.date)
    assert ig_publish.is_published(env.date) and calls["n"] == 3


def test_retry_gives_up(monkeypatch, env):
    calls = _fake_publish(monkeypatch, fail_times=99)
    cli._retry_instagram(env.date)
    assert calls["n"] == cli.IG_RETRIES and not ig_publish.is_published(env.date)


def test_catch_up_publishes_missing_post(monkeypatch, env):
    calls = _fake_publish(monkeypatch, fail_times=0)
    cli._catch_up(datetime(2026, 12, 12, 13, 0))
    assert calls["n"] == 1 and ig_publish.is_published(env.date)
    cli._catch_up(datetime(2026, 12, 12, 13, 5))  # zaten paylaşıldıysa tekrar etmez
    assert calls["n"] == 1


def test_catch_up_waits_before_run_time(monkeypatch, env):
    calls = _fake_publish(monkeypatch, fail_times=0)
    cli._catch_up(datetime(2026, 12, 12, 5, 0))
    assert calls["n"] == 0
