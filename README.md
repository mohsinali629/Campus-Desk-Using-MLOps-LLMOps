# Campus Desk
A local mock AI service assigns English campus tickets to accounts, finance, network or general support. It uses one vote per distinct matching token. Ties and unknowns go to general for human triage. This project adapts the Module 9 student kit's evaluation and release exercise to a new domain. All tickets are synthetic.
> ## GitHub
[Visit GitHub](https://github.com/mohsinali629/Campus-Desk-Using-MLOps-LLMOps.git)
## Reproduce from the repository root
Use Git and Python 3.12 in a clean environment. On Windows activate with `.venv\Scripts\Activate.ps1` in place of the source command.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python demo.py
python demo.py 1.0.0
python demo.py 1.1.0-rc.1
```

The last command deliberately exits 1. GitHub Actions uploads the reports before this step and should show a blocked release. No cloud credentials or deployment required. To refresh the saved gate transcript in Bash run the following.

```sh
python demo.py 1.1.0-rc.1 > reports/gate.txt
echo "exit code $?" >> reports/gate.txt
python demo.py 1.0.0 >> reports/gate.txt
python -m pytest -q > reports/tests.txt
```

Run `python -m uvicorn service:app` and open [Swagger](http://127.0.0.1:8000/docs). GET /health returns ok with version 1.0.0. POST /route with `{"text":"WiFi dropped"}` returns network and 1.0.0. Try `{"text":" "}` for HTTP 422. Only text is allowed, trimmed to 3–250 characters. Match the X-Request-ID header to requests.log. Logs omit ticket content. Use synthetic inputs only.

## Why the release stopped
The frozen [benchmark](golden.csv) contains six cases per queue. Accuracy is correct routes divided by 24. Network recall is correct network routes divided by six. Require at least 90% accuracy to tolerate at most two overall misses and 85% network recall to prevent even one missed outage in this small suite.

| Model | Correct | Accuracy | Network recall | Decision |
|---|---:|---:|---:|---|
| 1.0.0 | 24/24 | 100% | 6/6 | Retain |
| 1.1.0-rc.1 | 20/24 | 83.33% | 2/6 | Block |

The candidate drops wifi, internet and vpn from its vocabulary. Four network tickets fall into general. The benchmark directly reflects known rules and cannot establish performance on real campus data. Evaluate unseen paraphrases and multilingual requests before any real use.

[MLflow export](reports/comparison.json) contains two finished run IDs, parameters, hashes, metrics and artifact listings. Each full demo appends two local MLflow runs under mlruns and replaces the evaluation and monitoring reports. Review per-case predictions in reports/1.0.0.json and reports/1.1.0-rc.1.json. Run IDs, timestamps and latency vary. The tracked commit identifies the code used before adding evidence.

## Incident drill
[Traffic](reports/traffic.jsonl) contains 40 sequential TestClient requests. Four deliberately blank submissions caused 422 responses. The non-2xx error measure here counts HTTP 400 and above, giving 10% against a 5% maximum. No server failures occurred. Check client validation first. Nearest-rank P95 is sorted latency number 38, measured inside middleware before network transfer. At 11.9025 ms it stayed below 100 ms.

[Monitoring](reports/monitoring.json) compares valid input lengths in two 20-request windows. The mean rose from 12 to 74 characters, crossing the 2x threshold. Inspect longer tickets for mixed intents and expand the benchmark. Length drift alone does not prove accuracy loss. Alerts are local flags.

[Recovery](reports/recovery.json) and [probe logs](reports/rollback.jsonl) show the isolated staging switch and return to stable. Health remained green even while the WiFi probe failed. See [release notes](RELEASE.md).

## Screenshots
Browser captures of the exported reports are available for [evaluation](reports/release.png) and [operations](reports/operations.png). Optionally install playwright, run `python -m playwright install chromium` and then `python capture.py` to refresh them.

## ZIP and GitHub upload

Extract the archive first. In a new GitHub repository, upload the contents of CampusDesk so README.md appears at the repository root. Include .gitignore and .github/workflows/ci.yml. If the browser skips the hidden directory, use Add file → Create new file, enter `.github/workflows/ci.yml` and paste the enclosed YAML unchanged. Commit the files. Check the Actions log for the passing tests and the intentionally rejected candidate in the final step.

The [original Git log](reports/git-history.txt) records the local commits and semantic tags for the evidence run. Browser upload creates new history and does not transfer tags. The ZIP edition adds an archive fingerprint for running demo.py without Git metadata. It leaves model behavior and thresholds unchanged.

For submission, check access from a signed-out window if public, or grant the instructor read access if private. Put just the repository URL in a plain text file. Do not submit the archive.
