import pandas as pd
import pytest

from data.fetcher import validate_ohlcv


@pytest.fixture
def valid_ohlcv():
    dates = pd.date_range("2027-01-01", periods=3, freq="D")
    return pd.DataFrame(
        {
            "Open": [100.0, 101.0, 102.0],
            "High": [103.0, 104.0, 105.0],
            "Low": [99.0, 100.0, 101.0],
            "Close": [102.0, 103.0, 104.0],
            "Volume": [1000, 1100, 1200],
        },
        index=dates,
    )


def test_validate_ohlcv_sorts_and_returns_numeric_data(valid_ohlcv):
    reversed_data = valid_ohlcv.iloc[::-1]

    result = validate_ohlcv(reversed_data)

    assert result.index.is_monotonic_increasing
    assert list(result.columns) == ["Open", "High", "Low", "Close", "Volume"]


def test_validate_ohlcv_rejects_duplicate_dates(valid_ohlcv):
    duplicated = pd.concat([valid_ohlcv, valid_ohlcv.iloc[[0]]])

    with pytest.raises(ValueError, match="duplicate dates"):
        validate_ohlcv(duplicated)


def test_validate_ohlcv_rejects_missing_values(valid_ohlcv):
    valid_ohlcv.loc[valid_ohlcv.index[1], "Close"] = float("nan")

    with pytest.raises(ValueError, match="missing values"):
        validate_ohlcv(valid_ohlcv)


def test_validate_ohlcv_rejects_negative_volume(valid_ohlcv):
    valid_ohlcv.loc[valid_ohlcv.index[0], "Volume"] = -1

    with pytest.raises(ValueError, match="Volume cannot be negative"):
        validate_ohlcv(valid_ohlcv)


def test_validate_ohlcv_rejects_inconsistent_high(valid_ohlcv):
    valid_ohlcv.loc[valid_ohlcv.index[0], "High"] = 98.0

    with pytest.raises(ValueError, match="High price"):
        validate_ohlcv(valid_ohlcv)


def test_validate_ohlcv_rejects_missing_columns(valid_ohlcv):
    incomplete = valid_ohlcv.drop(columns=["Volume"])

    with pytest.raises(ValueError, match="Missing columns"):
        validate_ohlcv(incomplete)


def test_validate_ohlcv_rejects_stale_data(valid_ohlcv):
    as_of = valid_ohlcv.index.max() + pd.Timedelta(days=10)

    with pytest.raises(ValueError, match="OHLCV data is stale"):
        validate_ohlcv(valid_ohlcv, as_of=as_of, max_stale_days=5)
