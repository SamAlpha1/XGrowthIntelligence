import pytest

from xgrowth.cli import _bounded_env_int


def test_bounded_env_int_uses_default_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("X_SAMPLE_LIMIT", raising=False)
    assert _bounded_env_int("X_SAMPLE_LIMIT", 10, 0, 100) == 10


@pytest.mark.parametrize(("raw", "expected"), [("0", 0), ("1", 1), ("100", 100)])
def test_bounded_env_int_accepts_in_range_values(
    monkeypatch: pytest.MonkeyPatch, raw: str, expected: int
) -> None:
    monkeypatch.setenv("X_SAMPLE_LIMIT", raw)
    assert _bounded_env_int("X_SAMPLE_LIMIT", 10, 0, 100) == expected


@pytest.mark.parametrize("raw", ["abc", "1.5", "NaN", "inf", "-1", "101"])
def test_bounded_env_int_rejects_malformed_or_out_of_range_values(
    monkeypatch: pytest.MonkeyPatch, raw: str
) -> None:
    monkeypatch.setenv("X_SAMPLE_LIMIT", raw)
    with pytest.raises(ValueError, match="X_SAMPLE_LIMIT must be an integer between 0 and 100"):
        _bounded_env_int("X_SAMPLE_LIMIT", 10, 0, 100)

def test_json_output_helper_creates_output_directory_and_writes_snapshot(tmp_path):
    import json

    from xgrowth.cli import _write_json_output

    destination = tmp_path / "reports" / "daily"
    payload = {"safe": True, "count": 3}
    result = _write_json_output(destination, "snapshot.json", payload)

    assert result == destination / "snapshot.json"
    assert json.loads(result.read_text(encoding="utf-8")) == payload
