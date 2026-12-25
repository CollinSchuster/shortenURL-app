import fakeredis
import pytest
from fastapi.testclient import TestClient

from shortener.main import create_app
from shortener.store import MemoryStore, RedisStore


@pytest.fixture
def client():
    return TestClient(
        create_app(MemoryStore(), public_base_url="https://sho.rt"), follow_redirects=False
    )


@pytest.fixture
def client_with_redis_down():
    server = fakeredis.FakeServer()
    server.connected = False
    return TestClient(create_app(RedisStore(fakeredis.FakeRedis(server=server))))


def test_creating_a_link_returns_its_short_url(client):
    response = client.post("/links", json={"url": "https://example.com/a?b=c"})
    assert response.status_code == 201
    body = response.json()
    assert body["url"] == "https://example.com/a?b=c"
    assert body["short_url"] == f"https://sho.rt/{body['code']}"


def test_short_link_redirects_to_the_original_url(client):
    code = client.post("/links", json={"url": "https://example.com/a?b=c"}).json()["code"]
    response = client.get(f"/{code}")
    assert response.status_code == 307
    assert response.headers["location"] == "https://example.com/a?b=c"


def test_unknown_code_is_not_found(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert response.json() == {"detail": "Short link not found"}


@pytest.mark.parametrize(
    "url", ["not a url", "javascript:alert(1)", "ftp://example.com", "https://e.com/" + "a" * 2100]
)
def test_unsafe_or_invalid_urls_are_rejected(client, url):
    assert client.post("/links", json={"url": url}).status_code == 422


def test_a_code_collision_retries_with_a_new_code(monkeypatch):
    codes = iter(["taken", "taken", "fresh"])
    monkeypatch.setattr("shortener.main.new_code", lambda: next(codes), raising=False)
    client = TestClient(create_app(MemoryStore()))
    assert client.post("/links", json={"url": "https://one.example"}).json()["code"] == "taken"
    assert client.post("/links", json={"url": "https://two.example"}).json()["code"] == "fresh"


def test_liveness_stays_ok_when_redis_is_down(client_with_redis_down):
    assert client_with_redis_down.get("/healthz").status_code == 200


def test_readiness_ok_when_store_is_reachable(client):
    assert client.get("/readyz").status_code == 200


def test_readiness_fails_when_redis_is_down(client_with_redis_down):
    assert client_with_redis_down.get("/readyz").status_code == 503


def test_metrics_group_requests_by_route_not_by_code(client):
    code = client.post("/links", json={"url": "https://example.com"}).json()["code"]
    client.get(f"/{code}")
    text = client.get("/metrics").text
    assert 'http_requests_total{method="GET",route="/{code}",status="307"} 1.0' in text
    assert code not in text


def test_metrics_include_a_latency_bucket_at_the_slo_threshold(client):
    client.get("/healthz")
    assert 'http_request_duration_seconds_bucket{le="0.3",' in client.get("/metrics").text


def test_metrics_count_unhandled_errors_as_500():
    class BrokenStore(MemoryStore):
        def get(self, code):
            raise RuntimeError("boom")

    client = TestClient(create_app(BrokenStore()), raise_server_exceptions=False)
    assert client.get("/abc").status_code == 500
    assert 'route="/{code}",status="500"} 1.0' in client.get("/metrics").text


def test_redis_outage_is_reported_as_temporary(client_with_redis_down):
    for response in (
        client_with_redis_down.get("/abc"),
        client_with_redis_down.post("/links", json={"url": "https://example.com"}),
    ):
        assert response.status_code == 503
        assert response.headers["retry-after"] == "5"
