"""Read days from the Redis stream, score them with the saved model, record alerts, then ack."""
import json
import logging
import os
import socket
from datetime import datetime

import joblib
import pandas as pd
import redis

from config import Config
from detector.features import FEATURES, WINDOW, make_features
from detector.select_model import MODEL_PATH

GROUP = "detectors"
CONSUMER = os.getenv("CONSUMER_NAME", socket.gethostname())
ALERTS = os.path.join(Config.LOG_DIR, "anomalies.jsonl")
logger = logging.getLogger(__name__)


def already_recorded(day: str) -> bool:
    if not os.path.exists(ALERTS):
        return False
    with open(ALERTS) as fh:
        return any(f'"timestamp": "{day}"' in line for line in fh)


def process(r, stream, msg_id, bundle):
    # history comes from the stream itself, so a restart loses nothing
    history = r.xrevrange(stream, max=msg_id, count=WINDOW + 1)[::-1]
    df = pd.DataFrame([d for _, d in history])
    if df.iloc[-1]["ticker"] != bundle["ticker"] or df.iloc[-1]["timestamp"] < bundle["test_start"]:
        return
    df = df.rename(columns=str.capitalize)
    cols = ["Open", "High", "Low", "Close", "Volume"]
    df[cols] = df[cols].astype(float)
    f = make_features(df)
    day = df.iloc[-1]["Timestamp"]
    if f.empty or f.iloc[-1]["Timestamp"] != day:
        return
    row = f.iloc[[-1]]
    score = float(bundle["model"].decision_function(row[FEATURES])[0])
    if score > bundle["threshold"] or already_recorded(day):
        return
    x = row.iloc[0]
    record = {"detected_at": datetime.now().isoformat(timespec="seconds"), "timestamp": day,
              "close": float(x["Close"]), "spread": float(x["High"] - x["Low"]),
              "z_score": float(x["z_score"]), "score": score,
              "change_pct": float(x["return_pct"])}
    with open(ALERTS, "a") as fh:
        fh.write(json.dumps(record) + "\n")
    logger.info("Anomaly %s", day)


def consume(r, bundle, stream=Config.REDIS_STREAM_NAME, idle_exit=False):
    Config.ensure_log_dir()
    try:
        r.xgroup_create(stream, GROUP, id="0", mkstream=True)
    except redis.ResponseError as e:
        if "BUSYGROUP" not in str(e):
            raise
    last = "0"  # first retry anything delivered but never acked
    while True:
        reply = r.xreadgroup(GROUP, CONSUMER, {stream: last}, count=50, block=2000)
        messages = reply[0][1] if reply else []
        if not messages:
            if last == "0":
                last = ">"
                logger.info("Waiting for new messages (Ctrl+C to stop)")
            elif idle_exit:
                return
            continue
        for msg_id, _ in messages:
            process(r, stream, msg_id, bundle)
            r.xack(stream, GROUP, msg_id)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    conn = redis.Redis(host=Config.REDIS_HOST, port=Config.REDIS_PORT, decode_responses=True)
    consume(conn, joblib.load(MODEL_PATH))
