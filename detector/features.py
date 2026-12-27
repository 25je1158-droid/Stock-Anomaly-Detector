"""Scale-free features and the z-score baseline, shared by selection, streaming and notebook."""
import numpy as np
import pandas as pd

FEATURES = ["spread_pct", "return_pct", "z_score", "volume_ratio"]
WINDOW = 20


def make_features(ohlcv: pd.DataFrame) -> pd.DataFrame:
    """Each row uses only that day and earlier days."""
    f = ohlcv.copy()
    f["spread_pct"] = (f["High"] - f["Low"]) / f["Close"]
    f["return_pct"] = f["Close"].pct_change(fill_method=None)
    roll = f["Close"].rolling(WINDOW)
    f["z_score"] = (f["Close"] - roll.mean()) / roll.std()
    # compare with the previous 20 days, so a spike does not dilute itself
    f["volume_ratio"] = f["Volume"] / f["Volume"].shift(1).rolling(WINDOW).mean()
    return f.replace([np.inf, -np.inf], np.nan).dropna(subset=FEATURES)


class ZScoreBaseline:
    """Unusual if return or volume is far from its training average. Lower score = more unusual."""

    def fit(self, X: pd.DataFrame):
        cols = X[["return_pct", "volume_ratio"]]
        self.mean, self.std = cols.mean(), cols.std()
        return self

    def decision_function(self, X: pd.DataFrame):
        z = (X[["return_pct", "volume_ratio"]] - self.mean) / self.std
        return -np.maximum(z["return_pct"].abs(), z["volume_ratio"]).to_numpy()
