import json

import fakeredis
import numpy as np

from stream import consumer


class FlagEverything:
    """Stand-in model: every day it scores counts as unusual."""

    def decision_function(self, X):
        return np.full(len(X), -1.0)


def test_consumer_acks_and_does_not_duplicate(tmp_path, monkeypatch):
    alerts = tmp_path / "anomalies.jsonl"
    monkeypatch.setattr(consumer, "ALERTS", str(alerts))
    r = fakeredis.FakeRedis(decode_responses=True)
    bundle = {"model": FlagEverything(), "threshold": 0.0,
              "ticker": "AAPL", "test_start": "2025-01-01"}

    def send(day):
        price = 100 + day
        r.xadd("test", {"ticker": "AAPL", "timestamp": f"2025-01-{day:02d}",
                        "open": price, "high": price + 1, "low": price - 1,
                        "close": price, "volume": 1000})

    for day in range(1, 26):
        send(day)
    consumer.consume(r, bundle, "test", idle_exit=True)

    first_run = alerts.read_text().splitlines()
    assert first_run
    assert r.xpending("test", consumer.GROUP)["pending"] == 0

    # simulate a crash after writing the alert but before acknowledging
    send(25)
    r.xreadgroup(consumer.GROUP, consumer.CONSUMER, {"test": ">"})
    assert r.xpending("test", consumer.GROUP)["pending"] == 1
    consumer.consume(r, bundle, "test", idle_exit=True)

    days = [json.loads(line)["timestamp"] for line in alerts.read_text().splitlines()]
    assert len(days) == len(first_run)
    assert len(days) == len(set(days))
    assert r.xpending("test", consumer.GROUP)["pending"] == 0