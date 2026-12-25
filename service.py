"""Local intent classifier for a synthetic university help desk."""
import json
import re
import time
import uuid
from datetime import datetime, timezone
from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, StringConstraints
from typing import Annotated

STABLE, RC = "1.0.0", "1.1.0-rc.1"
RULES = {
    "accounts": {"login", "password", "locked", "signin", "mfa"},
    "finance": {"fee", "fees", "refund", "invoice", "tuition", "payment"},
    "network": {"wifi", "internet", "ethernet", "vpn", "network"},
}


class Ticket(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=250)]


def classify(text, version):
    if version not in (STABLE, RC):
        raise ValueError(version)
    words = set(re.findall("[a-z]+", text.lower()))
    scores = {k: len(words & v) for k, v in RULES.items()}
    if version == RC:  # Proposed smaller network vocabulary
        scores["network"] = len(words & {"network", "ethernet"})
    best = max(scores.values())
    return max(scores, key=scores.get) if best and list(scores.values()).count(best) == 1 else "general"


def create(version=STABLE, logfile="requests.log"):
    if version not in (STABLE, RC):
        raise ValueError(version)
    api = FastAPI(title="Campus Desk", version="1.0.0")

    @api.middleware("http")
    async def monitor(request: Request, call_next):
        start = time.perf_counter()
        rid = uuid.uuid4().hex
        status = 500
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = rid
            status = response.status_code
            return response
        finally:
            row = dict(time=datetime.now(timezone.utc).isoformat(), request_id=rid,
                       version=version, api=api.version, path=request.url.path,
                       status=status, latency_ms=round(1000*(time.perf_counter()-start), 4),
                       length=getattr(request.state, "length", None))
            with open(logfile, "a", encoding="utf8") as f:
                print(json.dumps(row), file=f)

    @api.get("/health")
    def health():
        return {"status": "ok", "version": version}

    @api.post("/route")
    def route(ticket: Ticket, request: Request):
        request.state.length = len(ticket.text)
        return {"queue": classify(ticket.text, version), "version": version}

    return api


app = create()
