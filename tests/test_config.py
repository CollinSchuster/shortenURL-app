import socket

from fastapi.testclient import TestClient

from shortener import main


def test_runs_with_no_settings(monkeypatch):
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)
    client = TestClient(main.app_from_env())
    assert client.get("/readyz").status_code == 200
    body = client.post("/links", json={"url": "https://example.com"}).json()
    assert body["short_url"].startswith("http://testserver/")


def test_uses_the_configured_public_address(monkeypatch):
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://sho.rt/")
    body = (
        TestClient(main.app_from_env()).post("/links", json={"url": "https://example.com"}).json()
    )
    assert body["short_url"] == f"https://sho.rt/{body['code']}"


def test_uses_redis_when_configured(monkeypatch):
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))  # bound but not listening, so connections are refused
        monkeypatch.setenv("REDIS_URL", f"redis://127.0.0.1:{unused.getsockname()[1]}/0")
        assert TestClient(main.app_from_env()).get("/readyz").status_code == 503
