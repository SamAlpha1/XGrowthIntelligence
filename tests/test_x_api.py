import httpx
import pytest

from xgrowth.settings import Settings
from xgrowth.x_api import XApiError, XReadOnlyClient


def test_user_lookup_is_get_only() -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, str(request.url)))
        return httpx.Response(
            200,
            json={"data": {"id": "1", "username": "samalpha_"}},
        )

    settings = Settings(x_username="samalpha_", x_bearer_token="test-token", max_retries=0)
    client = XReadOnlyClient(settings, transport=httpx.MockTransport(handler))
    try:
        payload = client.get_user_by_username("@samalpha_")
    finally:
        client.close()

    assert payload["data"]["username"] == "samalpha_"
    assert seen and seen[0][0] == "GET"
    assert "/users/by/username/samalpha_" in seen[0][1]


def test_follower_pagination_is_bounded_and_get_only() -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, str(request.url)))
        if len(seen) == 1:
            return httpx.Response(
                200,
                json={"data": [{"id": "2", "username": "first"}], "meta": {"next_token": "next"}},
            )
        return httpx.Response(200, json={"data": [{"id": "3", "username": "second"}], "meta": {}})

    settings = Settings(x_username="samalpha_", x_bearer_token="test-token", max_retries=0)
    client = XReadOnlyClient(settings, transport=httpx.MockTransport(handler))
    try:
        followers = client.get_followers_bounded("1", max_pages=2, page_size=100)
    finally:
        client.close()

    assert [item["username"] for item in followers] == ["first", "second"]
    assert len(seen) == 2
    assert all(method == "GET" for method, _ in seen)
    assert all("/users/1/followers" in url for _, url in seen)


def test_payment_required_fails_once_without_retry() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(402, json={"title": "Payment Required"})

    settings = Settings(x_username="samalpha_", x_bearer_token="test-token", max_retries=5)
    client = XReadOnlyClient(settings, transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(XApiError, match="credits are required"):
            client.get_user_by_username("samalpha_")
    finally:
        client.close()

    assert calls == 1



@pytest.mark.parametrize("username", ["../tweets", "user?x=1", "name/path", "a" * 16])
def test_username_path_injection_is_rejected(username: str) -> None:
    settings = Settings(x_username="samalpha_", x_bearer_token="test-token", max_retries=0)
    client = XReadOnlyClient(settings, transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})))
    try:
        with pytest.raises(XApiError, match="Invalid X username"):
            client.get_user_by_username(username)
    finally:
        client.close()


@pytest.mark.parametrize("user_id", ["1/../../tweets", "123?x=1", ""])
def test_user_id_path_injection_is_rejected(user_id: str) -> None:
    settings = Settings(x_username="samalpha_", x_bearer_token="test-token", max_retries=0)
    client = XReadOnlyClient(settings, transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})))
    try:
        with pytest.raises(XApiError, match="Invalid X user ID"):
            client.get_recent_tweets(user_id)
    finally:
        client.close()


@pytest.mark.parametrize("value", [True, 1.5, "10", None])
def test_recent_tweet_limit_requires_integer(value: object) -> None:
    settings = Settings(x_username="samalpha_", x_bearer_token="test-token", max_retries=0)
    client = XReadOnlyClient(settings, transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})))
    try:
        with pytest.raises(XApiError, match="max_results must be an integer"):
            client.get_recent_tweets("123", max_results=value)  # type: ignore[arg-type]
    finally:
        client.close()


@pytest.mark.parametrize("value", [True, 1.5, "10", None])
def test_follower_page_limit_requires_integer(value: object) -> None:
    settings = Settings(x_username="samalpha_", x_bearer_token="test-token", max_retries=0)
    client = XReadOnlyClient(settings, transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})))
    try:
        with pytest.raises(XApiError, match="max_results must be an integer"):
            client.get_followers_page("123", max_results=value)  # type: ignore[arg-type]
    finally:
        client.close()


@pytest.mark.parametrize("value", [True, 1.5, "2", None])
def test_follower_page_count_requires_integer(value: object) -> None:
    settings = Settings(x_username="samalpha_", x_bearer_token="test-token", max_retries=0)
    client = XReadOnlyClient(settings, transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})))
    try:
        with pytest.raises(XApiError, match="max_pages must be an integer"):
            client.get_followers_bounded("123", max_pages=value)  # type: ignore[arg-type]
    finally:
        client.close()


def test_invalid_pagination_token_is_rejected() -> None:
    settings = Settings(x_username="samalpha_", x_bearer_token="test-token", max_retries=0)
    client = XReadOnlyClient(settings, transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})))
    try:
        with pytest.raises(XApiError, match="Invalid X pagination token"):
            client.get_followers_page("123", pagination_token="../users")
    finally:
        client.close()


@pytest.mark.parametrize("retry_after", ["not-a-number", "NaN", "inf", "-inf", "99", "-3"])
def test_rate_limit_retry_after_is_sanitized(retry_after: str, monkeypatch: pytest.MonkeyPatch) -> None:
    sleeps: list[float] = []
    calls = 0

    def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(429, headers={"retry-after": retry_after})
        return httpx.Response(200, json={"data": {"id": "1"}})

    monkeypatch.setattr("xgrowth.x_api.time.sleep", fake_sleep)
    settings = Settings(x_username="samalpha_", x_bearer_token="test-token", max_retries=1)
    client = XReadOnlyClient(settings, transport=httpx.MockTransport(handler))
    try:
        assert client.get_user_by_username("samalpha_")["data"]["id"] == "1"
    finally:
        client.close()

    assert calls == 2
    expected = 1.0 if retry_after in {"not-a-number", "NaN", "inf", "-inf"} else (5.0 if retry_after == "99" else 0.0)
    assert sleeps == [expected]
