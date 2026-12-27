import numpy as np
import pandas as pd

from detector.features import FEATURES, make_features


def fake_prices(n=60):
    rng = np.random.default_rng(0)
    close = 100 + rng.normal(0, 1, n).cumsum()
    return pd.DataFrame(
        {"Open": close, "High": close + 1, "Low": close - 1,
         "Close": close, "Volume": rng.uniform(1e6, 2e6, n)},
        index=pd.bdate_range("2024-01-01", periods=n),
    )


def test_features_do_not_use_future_data():
    original = fake_prices()
    changed = original.copy()
    changed.iloc[-1] = changed.iloc[-1] * 10

    before = make_features(original)
    after = make_features(changed)

    changed_day = original.index[-1]
    pd.testing.assert_frame_equal(
        before[FEATURES].drop(changed_day, errors="ignore"),
        after[FEATURES].drop(changed_day, errors="ignore"),
    )