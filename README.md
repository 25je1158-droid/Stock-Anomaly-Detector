# Stock Anomaly Detector

Flags unusual trading days in AAPL daily data. Historical days are replayed through Redis Streams, scored by a consumer and served by FastAPI.

**Project roadmap:** See [ROADMAP.md](ROADMAP.md) for milestones through May 2028, the June 2027 India/NIFTY 50 project requirements, and study plan.

## Result
Fit on data before 2024, model chosen on 2024, tested on 2025 onwards.
A z-score baseline tied Isolation Forest and beat LOF and One-Class SVM,
so the baseline is used.

On test, its top 20 days included 7 of 19 event days. It raised 14 alerts,
6 of them on event days.

See the full working in [the walkthrough notebook](notebooks/walkthrough.ipynb).

## How it works
    Yahoo Finance -> producer -> Redis Stream -> consumer -> anomalies.jsonl -> FastAPI

- **Features:** daily range / close, daily return, 20-day price z-score,
  volume / previous 20-day average.
- **Baseline used:** a day scores high if its return or volume is far from
  the training average. It uses two of the four features.
- **Threshold:** set on training data at its most unusual 3% of days.
- **Restarts:** unacknowledged messages are retried.

## Layout
    data/       price download and event labels
    detector/   features and model selection
    stream/     Redis producer and consumer
    api/        endpoints for reading alerts

## Requirements
Python 3, a Redis server on localhost:6379 (for example
`docker run -d -p 6379:6379 redis:latest`) and internet access.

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
