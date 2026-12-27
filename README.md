# Stock Anomaly Detector

Flags unusual trading days in AAPL daily data. Historical days are replayed through Redis Streams, scored by a consumer and served by FastAPI.

## Result
Fit on data before 2024, model chosen on 2024, tested on 2025 onwards.
A z-score baseline tied Isolation Forest and beat LOF and One-Class SVM,
so the baseline is used.

On test, its top 20 days included 7 of 19 event days. It raised 14 alerts,
6 of them on event days.

## Run
    pip install -r requirements.txt
    python -m detector.select_model
    python -m stream.producer --clear --period 5y --delay 0
    python -m stream.consumer      # Ctrl+C once caught up
    uvicorn api.main:app

## Limitations
- One stock and few labelled days.
- Labels are hand-picked events and earnings days.
- Also flags scheduled high-volume days, such as quarterly expiries.
- Uses daily data, so alerts come after the close.