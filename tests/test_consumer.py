import json

from stream import consumer

def test_for_duplicates(tmp_path,monkeypatch):
    alerts_file = tmp_path/"anomalies.jsonl"
    alerts_file.write_text(
        json.dumps({"timestamp":"2025-01-01"}) + "\n",
        encoding = "utf-8",
    )
    monkeypatch.setattr(consumer,"ALERTS",str(alerts_file))
    assert consumer.already_recorded("2025-01-01") is True
    assert consumer.already_recorded("2025-01-02") is False