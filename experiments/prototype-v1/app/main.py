"""FastAPI entry point."""

from __future__ import annotations

import time

from fastapi import FastAPI, Request

from app import tracing

app = FastAPI(title="Funda planner", version="0.1.0")

UNTRACED = {"/health"}


@app.middleware("http")
async def trace_requests(request: Request, call_next):  # type: ignore[no-untyped-def]
    """One Langfuse trace per API request when tracing is on (D015). Records the route template, method,
    status and latency only: never bodies, query strings, headers or cookies."""
    if request.url.path in UNTRACED or not tracing.status()[0]:
        return await call_next(request)
    start = time.perf_counter()
    with tracing.observe(f"{request.method} request", as_type="span") as obs:
        response = await call_next(request)
        route = getattr(request.scope.get("route"), "path", None) or "unmatched"
        tracing.update(obs, name=f"{request.method} {route}", output={"status": response.status_code},
                       metadata={"route": route, "method": request.method, "status": response.status_code,
                                 "latency_ms": round((time.perf_counter() - start) * 1000, 1)},
                       level="ERROR" if response.status_code >= 500 else None)
    return response


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
