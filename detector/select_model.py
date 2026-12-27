"""Fit on the past, choose on validation, report the winner once on test."""
import argparse
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

from detector.features import FEATURES, ZScoreBaseline, make_features

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "best_model.joblib"
VAL_START, TEST_START = "2024-01-01", "2025-01-01"
RATE, TOP_K = 0.03, 20


def naive_days(index) -> pd.DatetimeIndex:
    idx = pd.DatetimeIndex(index)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    return idx.normalize()


def load_events(trading_days, ticker=None, csv=ROOT / "data" / "known_events.csv"):
    """Hand-listed events plus, if a ticker is given, its earnings reaction days."""
    dates = list(pd.to_datetime(pd.read_csv(csv)["date"]))
    if ticker:
        import yfinance as yf
        earnings = yf.Ticker(ticker).get_earnings_dates(limit=40)
        if earnings is None or earnings.empty:
            raise RuntimeError("No earnings dates returned; rerun later")
        for ts in earnings.index:
            day = pd.Timestamp(ts.date())
            if ts.hour >= 16:  # announced after close: market reacts next session
                day += pd.Timedelta(days=1)
            later = trading_days[trading_days >= day]
            if len(later):
                dates.append(later[0])
    return pd.DatetimeIndex(dates).unique().intersection(trading_days)


def candidates():
    return {
        "Z-score baseline": ZScoreBaseline(),
        "Isolation Forest": make_pipeline(StandardScaler(), IsolationForest(random_state=42)),
        "LOF": make_pipeline(StandardScaler(), LocalOutlierFactor(novelty=True)),
        "One-Class SVM": make_pipeline(StandardScaler(), OneClassSVM(nu=RATE)),
    }


def evaluate(scores: pd.Series, events: pd.DatetimeIndex) -> dict:
    top = scores.nsmallest(TOP_K).index
    hits = len(top.intersection(events))
    n_events = len(scores.index.intersection(events))
    return {"events": n_events, "hits_in_top20": hits,
            "precision_at_20": hits / len(top),
            "recall_at_20": hits / n_events if n_events else 0.0}


def run(raw: pd.DataFrame, events: pd.DatetimeIndex):
    f = make_features(raw)
    f.index = naive_days(f.index)
    train = f.loc[f.index < VAL_START, FEATURES]
    val = f.loc[(f.index >= VAL_START) & (f.index < TEST_START), FEATURES]
    test = f.loc[f.index >= TEST_START, FEATURES]
    if min(len(train), len(val), len(test)) < 50:
        raise ValueError("Not enough data in one of train / validation / test")

    fitted, rows = {}, []
    for name, model in candidates().items():
        fitted[name] = model.fit(train)
        scores = pd.Series(model.decision_function(val), index=val.index)
        rows.append({"model": name, **evaluate(scores, events)})
    table = pd.DataFrame(rows).sort_values("hits_in_top20", ascending=False, kind="stable")

    # ties go to the simpler model, which is listed first
    name = table.iloc[0]["model"]
    model = fitted[name]
    bundle = {"name": name, "model": model, "test_start": TEST_START,
              "threshold": float(pd.Series(model.decision_function(train)).quantile(RATE))}
    test_scores = pd.Series(model.decision_function(test), index=test.index)
    flags = test_scores <= bundle["threshold"]
    hits = len(flags[flags].index.intersection(events))
    report = {**evaluate(test_scores, events), "alerts": int(flags.sum()),
              "alert_hits": hits}
    tied = int((table["hits_in_top20"] == table.iloc[0]["hits_in_top20"]).sum())
    return f, table.reset_index(drop=True), bundle, report, tied


def main():
    from data.fetcher import fetch_historical_data

    p = argparse.ArgumentParser()
    p.add_argument("--ticker", default="AAPL")
    args = p.parse_args()
    raw = fetch_historical_data(args.ticker, period="10y")
    events = load_events(naive_days(raw.index), args.ticker)
    _, table, bundle, report, tied = run(raw, events)

    print("\nValidation (2024)\n", table.to_string(index=False))
    if tied > 1:
        print(f"{tied} models tie: the data does not separate them")
    print(f"\nChosen: {bundle['name']}\nTest (2025 onwards): {report}")
    bundle["ticker"] = args.ticker.upper()
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(bundle, MODEL_PATH)
    print("Saved", MODEL_PATH)


if __name__ == "__main__":
    main()
