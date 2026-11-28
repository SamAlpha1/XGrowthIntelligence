import pytest

from xgrowth.settings import Settings


@pytest.mark.parametrize("value", ["", "two words", "../user", "user?x=1", "a" * 16, "@handle"])
def test_settings_reject_invalid_username(value: str) -> None:
    with pytest.raises(ValueError, match="X_USERNAME"):
        Settings(x_username=value, x_bearer_token="token")


@pytest.mark.parametrize("value", ["", "   ", None])
def test_settings_reject_missing_bearer_token(value: object) -> None:
    with pytest.raises(ValueError, match="X_BEARER_TOKEN"):
        Settings(x_username="samalpha_", x_bearer_token=value)  # type: ignore[arg-type]


@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf"), True, "5"])
def test_settings_reject_invalid_timeout(value: object) -> None:
    with pytest.raises(ValueError, match="request_timeout_seconds"):
        Settings(x_username="samalpha_", x_bearer_token="token", request_timeout_seconds=value)  # type: ignore[arg-type]


@pytest.mark.parametrize("value", [-1, 6, True, 1.5, "2"])
def test_settings_reject_invalid_retry_count(value: object) -> None:
    with pytest.raises(ValueError, match="max_retries"):
        Settings(x_username="samalpha_", x_bearer_token="token", max_retries=value)  # type: ignore[arg-type]


def test_settings_accept_boundary_retry_count_and_positive_timeout() -> None:
    settings = Settings(
        x_username="samalpha_",
        x_bearer_token="token",
        request_timeout_seconds=0.1,
        max_retries=5,
    )
    assert settings.request_timeout_seconds == 0.1
    assert settings.max_retries == 5
