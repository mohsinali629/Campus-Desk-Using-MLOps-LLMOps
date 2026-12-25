import csv
import hashlib
import json
import math
import platform
import subprocess
import sys
from pathlib import Path
from statistics import mean
from fastapi.testclient import TestClient
from service import STABLE, RC, classify, create

OUT = Path("reports")
DATA = Path("golden.csv")


def evaluate(version):
    cases = list(csv.DictReader(DATA.read_text().splitlines()))
    for c in cases:
        c["actual"] = classify(c["text"], version)
        c["correct"] = c["actual"] == c["queue"]
    metrics = dict(accuracy=mean(c["correct"] for c in cases),
                   network_recall=mean(c["correct"] for c in cases if c["queue"] == "network"))
    return metrics, cases


def passes(m):
    return m["accuracy"] >= .90 and m["network_recall"] >= .85


def save(name, data):
    path = OUT / (name + ".json")
    path.write_text(json.dumps(data, indent=2) + "\n")
    return str(path)


def revision():
    # A ZIP download has no .git directory. Identify the source by content.
    if Path(".git").exists():
        try:
            return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        except (OSError, subprocess.CalledProcessError):
            pass
    source = b"".join(Path(f).read_bytes() for f in ("service.py", "demo.py", "requirements.txt"))
    return "archive-sha256-" + hashlib.sha256(source).hexdigest()


def track():
    import mlflow
    mlflow.set_tracking_uri(Path("mlruns").resolve().as_uri())
    mlflow.set_experiment("campus-helpdesk")
    results = {}
    for v in (STABLE, RC):
        metrics, rows = evaluate(v)
        with mlflow.start_run(run_name=v) as run:
            mlflow.log_params(dict(version=v, model="token votes", cases=len(rows),
                                   network_terms=5 if v == STABLE else 2,
                                   dataset_sha256=hashlib.sha256(DATA.read_bytes()).hexdigest(),
                                   python=platform.python_version(),
                                   commit=revision()))
            mlflow.log_metrics(metrics)
            for file in [save(v, rows), "golden.csv", "service.py", "demo.py", "requirements.txt"]:
                mlflow.log_artifact(file)
            mlflow.set_tag("gate", "PASS" if passes(metrics) else "BLOCK")
        r = mlflow.get_run(run.info.run_id)
        results[v] = dict(run_id=r.info.run_id, status=r.info.status, metrics=r.data.metrics,
                          params=r.data.params, gate=r.data.tags["gate"],
                          artifacts=[a.path for a in mlflow.MlflowClient().list_artifacts(r.info.run_id)])
    save("comparison", results)
    print(json.dumps(results, indent=2))


def summarize(rows):
    errors = mean(r["status"] >= 400 for r in rows)
    p95 = sorted(r["latency_ms"] for r in rows)[math.ceil(.95*len(rows))-1]
    old, new = [mean(r["length"] for r in window if r["status"] == 200)
                for window in (rows[:20], rows[20:])]
    return dict(requests=len(rows), error_rate=errors, p95_ms=p95, first_mean_chars=old,
                last_mean_chars=new, drift_ratio=new/old, drift_alarm=new/old >= 2,
                error_alarm=errors > .05, latency_alarm=p95 > 100)


def exercise():
    log = OUT / "traffic.jsonl"
    log.write_text("")
    with TestClient(create(STABLE, log)) as client:
        for i in range(40):
            text = "Wifi is slow" if i < 20 else "Wifi is slow throughout the entire first floor of the engineering building"
            client.post("/route", json={"text": text if i < 36 else " "})
    stats = summarize([json.loads(s) for s in log.read_text().splitlines()])
    save("monitoring", stats)
    print(stats)
    # Isolated staging rehearsal. Rebuild the client from the previous version on rejection.
    audit = OUT / "rollback.jsonl"
    audit.write_text("")
    events = []
    active = STABLE
    for phase in ("before", "staging", "recovered"):
        if phase == "staging":
            active = RC
        with TestClient(create(active, audit)) as client:
            health = client.get("/health")
            probe = client.post("/route", json={"text":"Wifi outage"})
            good = passes(evaluate(active)[0])
            events.append(dict(phase=phase, health=health.json(), probe=probe.json(),
                               gate="PASS" if good else "BLOCK", action="retain" if good else "rollback"))
            assert health.status_code == probe.status_code == 200
            assert health.json()["version"] == probe.json()["version"] == active
            if not good:
                active = STABLE
    save("recovery", events)
    print(events)
    assert events[1]["gate"] == "BLOCK" and events[1]["probe"]["queue"] == "general"
    assert events[2]["probe"] == {"queue":"network","version":STABLE} and events[2]["gate"] == "PASS"


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    if len(sys.argv) > 1:
        version, = sys.argv[1:]
        scores, _ = evaluate(version)
        print(version, scores, "PASS" if passes(scores) else "BLOCK")
        sys.exit(0 if passes(scores) else 1)
    track()
    exercise()
