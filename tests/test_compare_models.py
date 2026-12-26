import numpy as np
import pandas as pd
import pytest

from detector.compare_models import FEATURE_COLUMNS, _metrics, compare_models


def test_metrics_counts_event_hits_and_false_alarms():
    dates = pd.date_range("2025-01-01", periods=4)
    flags = pd.Series([True, False, True, False], index=dates)
    known_dates = pd.DatetimeIndex([dates[0], dates[1], dates[3]])

    metrics = _metrics(flags, known_dates)

    assert metrics["known_events"] == 3
    assert metrics["detected_events"] == 1
    assert metrics["false_positives"] == 1
    assert metrics["missed_events"] == 2
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == pytest.approx(1 / 3)


def test_compare_models_trains_before_split_and_reports_holdout():
    rng = np.random.default_rng(42)
    dates = pd.date_range("2024-11-01", periods=80, freq="D")
    features = pd.DataFrame(
        rng.normal(size=(len(dates), len(FEATURE_COLUMNS))),
        index=dates,
        columns=FEATURE_COLUMNS,
    )
    event_dates = pd.DatetimeIndex([dates[55], dates[70]])

    report = compare_models(features, event_dates, split_date=str(dates[50].date()))

    assert set(report["model"]) == {
        "Isolation Forest",
        "Local Outlier Factor",
        "One-Class SVM",
    }
    assert (report["known_events"] == 2).all()
    assert report["f1"].between(0, 1).all()


def test_compare_models_requires_known_holdout_events():
    dates = pd.date_range("2024-11-01", periods=80, freq="D")
    features = pd.DataFrame(
        np.ones((len(dates), len(FEATURE_COLUMNS))),
        index=dates,
        columns=FEATURE_COLUMNS,
    )

    with pytest.raises(ValueError, match="No known event dates fall in the holdout"):
        compare_models(
            features,
            pd.DatetimeIndex([dates[20]]),
            split_date=str(dates[50].date()),
        )
