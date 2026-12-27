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

    # TODO 1: multiply every column of the LAST row in `changed` by 10

    before = make_features(original)
    after = make_features(changed)

    # TODO 2: assert that FEATURES match for every row except the last