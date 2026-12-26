"""Compare unsupervised anomaly detectors against known event dates."""
import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

FEATURE_COLUMNS = ["daily_spread", "z_score", "Volume", "price_change_pct"]
DEFAULT_SPLIT_DATE = "2025-01-01"


def load_known_events(csv_path: Path) -> pd.DatetimeIndex:
    """Load unique event dates as timezone-naive calendar dates."""
    events = pd.read_csv(csv_path, parse_dates=["date"])
    dates = pd.DatetimeIndex(events["date"])
    if dates.tz is not None:
        dates = dates.tz_localize(None)
    return dates.normalize().unique()


def _naive_index(index: pd.Index) -> pd.DatetimeIndex:
    dates = pd.DatetimeIndex(pd.to_datetime(index))
    if dates.tz is not None:
        dates = dates.tz_localize(None)
    return dates


def _candidate_models(train_size: int, contamination: float) -> dict:
    return {
        "Isolation Forest": make_pipeline(
            StandardScaler(),
            IsolationForest(
                contamination=contamination,
                random_state=42,
                n_estimators=100,
            ),
        ),
        "Local Outlier Factor": make_pipeline(
            StandardScaler(),
            LocalOutlierFactor(
                n_neighbors=min(20, train_size - 1),
                contamination=contamination,
                novelty=True,
            ),
        ),
        "One-Class SVM": make_pipeline(
            StandardScaler(),
            OneClassSVM(nu=contamination, kernel="rbf", gamma="scale"),
        ),
    }


def _metrics(flags: pd.Series, known_dates: pd.DatetimeIndex) -> dict:
    """Calculate day-level metrics, treating unlisted dates as normal."""
    dates = _naive_index(flags.index).normalize()
    event_dates = pd.DatetimeIndex(known_dates).normalize().unique()
    actual = pd.Series(dates.isin(event_dates), index=flags.index)

    true_positives = int((flags & actual).sum())
    false_positives = int((flags & ~actual).sum())
    false_negatives = int((~flags & actual).sum())
    precision = true_positives / (true_positives + false_positives) if true_positives + false_positives else 0.0
    recall = true_positives / (true_positives + false_negatives) if true_positives + false_negatives else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    return {
        "known_events": int(actual.sum()),
        "detected_events": true_positives,
        "false_positives": false_positives,
        "missed_events": false_negatives,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "flagged_days": int(flags.sum()),
    }


def compare_models(
    features: pd.DataFrame,
    known_dates: pd.DatetimeIndex,
    split_date: str = DEFAULT_SPLIT_DATE,
    contamination: float = 0.03,
) -> pd.DataFrame:
    """Fit on dates before split_date and compare predictions after it."""
    if not 0 < contamination <= 0.5:
        raise ValueError("contamination must be greater than 0 and at most 0.5")
    missing = [column for column in FEATURE_COLUMNS if column not in features]
    if missing:
        raise ValueError(f"Missing model features: {missing}")

    features = features.copy()
    features.index = _naive_index(features.index)
    if not features.index.is_monotonic_increasing:
        features = features.sort_index()
    values = features[FEATURE_COLUMNS]
    if not np.isfinite(values.to_numpy()).all():
        raise ValueError("Model features must contain only finite values")

    split = pd.Timestamp(split_date)
    train = features.loc[features.index < split, FEATURE_COLUMNS]
    test = features.loc[features.index >= split, FEATURE_COLUMNS]
    if len(train) < 3 or test.empty:
        raise ValueError("Need at least 3 training rows and 1 holdout row")

    known_dates = pd.DatetimeIndex(known_dates)
    if known_dates.tz is not None:
        known_dates = known_dates.tz_localize(None)
    known_dates = known_dates.normalize().unique()
    test_dates = test.index.normalize()
    holdout_events = known_dates[known_dates.isin(test_dates)]
    if len(holdout_events) == 0:
        raise ValueError(
            "No known event dates fall in the holdout period; adjust the split date or data period"
        )

    results = []
    for name, model in _candidate_models(len(train), contamination).items():
        model.fit(train)
        flags = pd.Series(model.predict(test) == -1, index=test.index)
        results.append({"model": name, **_metrics(flags, holdout_events)})

    return pd.DataFrame(results).sort_values(
        ["f1", "precision", "recall"], ascending=False, kind="stable"
    ).reset_index(drop=True)


def main() -> None:
    from data.fetcher import fetch_historical_data
    from detector.anomaly import calculate_features

    parser = argparse.ArgumentParser(
        description="Compare anomaly detectors on a chronological holdout."
    )
    parser.add_argument("--ticker", default="AAPL", help="Stock ticker (default: AAPL)")
    parser.add_argument(
        "--period",
        default="5y",
        help="Yahoo Finance history period (default: 5y, to cover known event dates)",
    )
    parser.add_argument(
        "--split-date",
        default=DEFAULT_SPLIT_DATE,
        help=f"First holdout date (default: {DEFAULT_SPLIT_DATE})",
    )
    parser.add_argument(
        "--events",
        type=Path,
        default=ROOT_DIR / "data" / "known_events.csv",
        help="CSV file with a date column containing known event dates",
    )
    parser.add_argument(
        "--contamination",
        type=float,
        default=0.03,
        help="Expected anomaly fraction used by the detectors (default: 0.03)",
    )
    args = parser.parse_args()

    raw = fetch_historical_data(args.ticker, period=args.period)
    features = calculate_features(raw)
    known_dates = load_known_events(args.events)
    report = compare_models(
        features,
        known_dates,
        split_date=args.split_date,
        contamination=args.contamination,
    )

    print(f"\n{args.ticker.upper()} chronological holdout comparison")
    print(f"Training dates: before {args.split_date}; holdout: {args.split_date} onward")
    print(
        f"Known events represented in holdout: "
        f"{int(report.iloc[0]['known_events'])}"
    )
    print(report.to_string(
        index=False,
        formatters={
            "precision": "{:.3f}".format,
            "recall": "{:.3f}".format,
            "f1": "{:.3f}".format,
        },
    ))
    leader = report.iloc[0]
    if leader["f1"] == 0:
        print(
            "\nNo candidate detected a known holdout event (F1=0); "
            "these results do not support selecting a winner."
        )
    else:
        print(
            f"\nHighest holdout F1: {leader['model']} "
            f"(F1={leader['f1']:.3f}; provisional, based on event-date labels)."
        )
    print(
        "Caution: unlisted days are treated as normal, so these are proxy "
        "metrics, not verified market-anomaly ground truth."
    )


if __name__ == "__main__":
    main()
