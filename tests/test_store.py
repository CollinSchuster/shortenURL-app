import fakeredis
import pytest

from shortener.store import MemoryStore, RedisStore


@pytest.fixture(params=["memory", "redis"])
def store(request):
    if request.param == "memory":
        return MemoryStore()
    return RedisStore(fakeredis.FakeRedis(decode_responses=True))


def test_returns_the_url_saved_under_a_code(store):
    store.add("abc", "https://example.com")
    assert store.get("abc") == "https://example.com"


def test_unknown_code_returns_none(store):
    assert store.get("missing") is None


def test_add_refuses_to_overwrite_an_existing_code(store):
    assert store.add("abc", "https://first.example") is True
    assert store.add("abc", "https://second.example") is False
    assert store.get("abc") == "https://first.example"


def test_reports_healthy_when_reachable(store):
    assert store.is_healthy() is True


def test_redis_store_reports_unhealthy_when_redis_is_down():
    server = fakeredis.FakeServer()
    server.connected = False
    assert RedisStore(fakeredis.FakeRedis(server=server)).is_healthy() is False


def test_redis_links_are_shared_between_app_copies():
    server = fakeredis.FakeServer()
    first = RedisStore(fakeredis.FakeRedis(server=server, decode_responses=True))
    second = RedisStore(fakeredis.FakeRedis(server=server, decode_responses=True))
    first.add("abc", "https://example.com")
    assert second.get("abc") == "https://example.com"
