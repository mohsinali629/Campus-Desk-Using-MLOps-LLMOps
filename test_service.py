import json
import pytest
from demo import *


@pytest.mark.parametrize("payload", [{}, {"text":"   "}, {"text":42}, {"text":"x"*251}, {"text":"wifi","extra":1}])
def test_invalid(tmp_path, payload):
    log = tmp_path/"test.log"
    with TestClient(create(STABLE, log)) as c:
        response = c.post("/route", json=payload)
    row = json.loads(log.read_text())
    assert response.status_code == row["status"] == 422
    assert response.headers["x-request-id"] == row["request_id"]


def test_gate():
    metrics, cases = evaluate(STABLE)
    assert len({c["text"] for c in cases}) == 24 and passes(metrics)
    assert not passes(evaluate(RC)[0])
    assert not passes(dict(accuracy=1, network_recall=.84))
    assert not passes(dict(accuracy=.89, network_recall=1))


def test_tie():
    assert classify("wifi payment", STABLE) == "general"


def test_monitor():
    rows = [dict(status=200 if i<36 else 422, latency_ms=i, length=5 if i<20 else 15) for i in range(40)]
    result = summarize(rows)
    assert result["p95_ms"] == 37 and result["error_rate"] == .1
    assert result["drift_alarm"] and result["error_alarm"]


def test_recovery(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    OUT.mkdir()
    import demo
    monkeypatch.setattr(demo, "DATA", Path(__file__).resolve().with_name("golden.csv"))
    exercise()
