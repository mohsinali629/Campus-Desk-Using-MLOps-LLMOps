# Release notes | 25 December 2026

- v1.0.0 introduced the four-queue API, validation, structured logs and fixed dataset.
- v1.1.0-rc.1 added evaluation, monitoring and CI. Its reduced vocabulary failed both quality thresholds. Keep 1.0.0 active. The two model implementations coexist for testing.
- Local rollback drill: run `python demo.py`. The staging client loads the candidate, detects the failed gate, restores the previous version and opens a new client. Verify /health reports 1.0.0, the WiFi probe returns network and the full stable gate passes. The live default never leaves stable.
- For manual recovery stop the affected process, run `python demo.py 1.0.0` on the evaluation branch and restart `python -m uvicorn service:app`. Repeat the two API probes in the README. Keep promotion paused if any check fails.
- Next candidate should restore the missing aliases and pass both thresholds before promotion.
