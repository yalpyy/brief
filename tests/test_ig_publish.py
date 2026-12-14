from __future__ import annotations

import httpx
import pytest

from brief import ig_publish
from brief.config import settings
from brief.sample import sample_edition


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    object.__setattr__(settings, "data_dir", tmp_path / "data")
    monkeypatch.setenv("INSTAGRAM_ACCESS_TOKEN", "tok")
    monkeypatch.setattr(ig_publish.time, "sleep", lambda s: None)


def make_client(calls):
    counter = {"n": 0}

    def handler(req: httpx.Request):
        calls.append((req.method, req.url.path, req.content.decode() if req.content else str(req.url.params)))
        if req.url.path.endswith("refresh_access_token"):
            return httpx.Response(200, json={"access_token": "tok2"})
        if req.method == "GET":
            return httpx.Response(200, json={"status_code": "FINISHED"})
        if req.url.path.endswith("media_publish"):
            return httpx.Response(200, json={"id": "post1"})
        counter["n"] += 1
        return httpx.Response(200, json={"id": f"c{counter['n']}"})

    real = httpx.Client
    return lambda **kw: real(transport=httpx.MockTransport(handler), **kw)


def test_publish_carousel(monkeypatch):
    calls = []
    monkeypatch.setattr(ig_publish.httpx, "Client", make_client(calls))
    ed = sample_edition()
    assert ig_publish.enabled()
    assert ig_publish.publish(ed, 8, "caption") == "post1"
    posts = [c for c in calls if c[0] == "POST"]
    items = [c for c in posts if "is_carousel_item=true" in c[2]]
    assert len(items) == 8 and "01.jpg" in items[0][2]
    carousel = [c for c in posts if "media_type=CAROUSEL" in c[2]][0]
    assert "children=c1%2Cc2" in carousel[2]
    # yenilenen anahtar sonraki isteklerde kullanılır ve aynı gün ikinci kez paylaşılmaz
    assert "tok2" in posts[-1][2]
    calls.clear()
    assert ig_publish.publish(ed, 8, "caption") == "post1"
    assert calls == []


def test_disabled_without_token(monkeypatch):
    monkeypatch.delenv("INSTAGRAM_ACCESS_TOKEN")
    assert not ig_publish.enabled()


def test_item_creation_retries_on_media_timeout(monkeypatch):
    calls = []
    failed = {"n": 0}
    base = make_client(calls)

    def flaky(**kw):
        client = base(**kw)
        orig = client.post

        def post(url, *a, **k):
            if "is_carousel_item" in str(k.get("data", {})) and failed["n"] == 0:
                failed["n"] += 1
                return httpx.Response(400, json={"error": {"message": "Timeout", "error_subcode": 2207003}},
                                      request=httpx.Request("POST", url))
            return orig(url, *a, **k)

        client.post = post
        return client

    monkeypatch.setattr(ig_publish.httpx, "Client", flaky)
    assert ig_publish.publish(sample_edition(), 8, "caption") == "post1"
    assert failed["n"] == 1
