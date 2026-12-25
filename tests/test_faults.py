import pytest
from fastapi.testclient import TestClient

from shortener import main
from shortener.faults import Faults
from shortener.store import MemoryStore


def client_with(**faults):
    app = main.create_app(MemoryStore(), faults=Faults(**faults))
    return TestClient(app, follow_redirects=False)


def test_full_error_rate_fails_every_user_request():
    client = client_with(error_rate=1)
    assert client.post("/links", json={"url": "https://example.com"}).status_code == 500
    assert client.get("/abc").status_code == 500


def test_faults_do_not_touch_health_checks():
    client = client_with(error_rate=1, latency_ms=60_000)
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200


def test_latency_is_added_to_user_requests(monkeypatch):
    slept = []
    monkeypatch.setattr("shortener.faults.time.sleep", slept.append)
    client_with(latency_ms=400).get("/abc")
    assert slept == [0.4]


@pytest.mark.parametrize("bad", [{"error_rate": 1.5}, {"error_rate": -0.1}, {"latency_ms": -1}])
def test_impossible_settings_are_refused(bad):
    with pytest.raises(ValueError):
        Faults(**bad)


def test_faults_are_read_from_the_environment(monkeypatch):
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.setenv("FAULT_ERROR_RATE", "1")
    assert TestClient(main.app_from_env()).get("/abc").status_code == 500


def test_no_faults_by_default(monkeypatch):
    for name in ("REDIS_URL", "FAULT_ERROR_RATE", "FAULT_LATENCY_MS"):
        monkeypatch.delenv(name, raising=False)
    assert TestClient(main.app_from_env()).get("/abc").status_code == 404
