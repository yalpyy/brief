from __future__ import annotations

import pytest

from brief import llm, pipeline, reader, site, store
from brief.config import settings
from brief.i18n import tr_genitive
from brief.models import Candidate
from brief.sources import dedupe


@pytest.fixture(autouse=True)
def tmp_dirs(tmp_path, monkeypatch):
    object.__setattr__(settings, "data_dir", tmp_path / "data")
    object.__setattr__(settings, "public_dir", tmp_path / "public")
    yield


def cands(n=14):
    return [
        Candidate(id=f"hn-{i}", title=f"Story {i}", url=f"https://ex{i}.com/a", domain=f"ex{i}.com",
                  origin="hn", score=100 + i, hn_url=f"https://news.ycombinator.com/item?id={i}")
        for i in range(n)
    ]


def fake_draft(c, text, kind):
    return llm.StoryDraft(
        tag="AI", title_tr=f"TR {c.title}", title_en=f"EN {c.title}", short_tr="kısa", short_en="short",
        summary_tr="özet", summary_en="summary",
        why_tr="neden" if kind == "top" else None, why_en="why" if kind == "top" else None,
    )


def test_pipeline_builds_edition(monkeypatch):
    cs = cands()
    monkeypatch.setattr(llm, "select", lambda c, want: [x.id for x in c])
    # 2 ve 5 numaralı sayfalar okunamıyor -> "Ayrıca" listesine düşmeli
    monkeypatch.setattr(reader, "read_article", lambda url, client=None: None if url in {cs[2].url, cs[5].url} else "metin " * 200)
    monkeypatch.setattr(llm, "write_story", fake_draft)

    ed = pipeline.build_edition("2026-12-10", candidates=cs)
    assert ed.number == 1
    assert len(ed.top) == 6 and len(ed.briefs) == 4
    assert [l.url for l in ed.also] == [cs[2].url, cs[5].url]
    assert all(s.why_tr for s in ed.top)

    out = site.build()
    assert (out / "sayi/2026-12-10/index.html").exists()
    assert (out / "en/issue/2026-12-10/index.html").exists()
    assert "TR Story 0" in (out / "index.html").read_text()
    assert "<rss" in (out / "rss.xml").read_text()


def test_failed_top_story_promotes_brief(monkeypatch):
    cs = cands()
    monkeypatch.setattr(llm, "select", lambda c, want: [x.id for x in c])
    monkeypatch.setattr(reader, "read_article", lambda url, client=None: "metin " * 200)
    monkeypatch.setattr(llm, "write_story", lambda c, t, k: None if c.id == "hn-0" else fake_draft(c, t, k))
    ed = pipeline.build_edition("2026-12-11", candidates=cs)
    assert len(ed.top) == 6 and len(ed.briefs) == 3


def test_edition_number_increments(monkeypatch):
    monkeypatch.setattr(llm, "select", lambda c, want: [x.id for x in c])
    monkeypatch.setattr(reader, "read_article", lambda url, client=None: "metin " * 200)
    monkeypatch.setattr(llm, "write_story", fake_draft)
    a = pipeline.build_edition("2026-12-10", candidates=cands())
    b = pipeline.build_edition("2026-12-11", candidates=cands())
    again = pipeline.build_edition("2026-12-11", candidates=cands())
    assert (a.number, b.number, again.number) == (1, 2, 2)
    assert len(store.load_all()) == 2


def test_dedupe_prefers_hn():
    rss = Candidate(id="rss-x-0", title="X", url="https://www.ex.com/a/", domain="ex.com", origin="X")
    hn = Candidate(id="hn-1", title="X", url="https://ex.com/a", domain="ex.com", origin="hn")
    assert [c.id for c in dedupe([rss, hn])] == ["hn-1"]


@pytest.mark.parametrize("word,expected", [
    ("9 Aralık", "9 Aralık'ın"), ("1 Eylül", "1 Eylül'ün"), ("3 Ekim", "3 Ekim'in"),
    ("5 Temmuz", "5 Temmuz'un"), ("2 Mart", "2 Mart'ın"),
])
def test_tr_genitive(word, expected):
    assert tr_genitive(word) == expected


def test_llm_falls_back_to_next_provider(monkeypatch):
    object.__setattr__(settings, "llm_providers", ("gemini", "claude"))
    object.__setattr__(settings, "gemini_api_key", "g")
    object.__setattr__(settings, "anthropic_api_key", "a")

    def boom(*a, **k):
        raise RuntimeError("429 quota")

    monkeypatch.setattr(llm, "_gemini_parse", boom)
    monkeypatch.setattr(llm, "_claude_parse", lambda *a, **k: llm.Selection(picks=[llm.Pick(id="hn-1", reason="r")]))
    assert llm.select(cands(3), 2) == ["hn-1"]


def test_empty_edition_is_not_saved(monkeypatch):
    monkeypatch.setattr(llm, "select", lambda c, want: [x.id for x in c])
    monkeypatch.setattr(reader, "read_article", lambda url, client=None: "metin " * 200)
    monkeypatch.setattr(llm, "write_story", lambda c, t, k: None)
    with pytest.raises(RuntimeError):
        pipeline.build_edition("2026-12-12", candidates=cands())
    assert store.load_all() == []
