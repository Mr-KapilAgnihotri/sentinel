"""Sentinel's HTTP API: receives alerts and exposes incidents."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session

from sentinel.core.db import get_session, init_db
from sentinel.core.incidents import list_incidents, record_alert
from sentinel.core.models import AlertAck, AlertIn, Incident, IncidentRead


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(title="Sentinel", version="0.1.0", lifespan=lifespan)

SessionDep = Annotated[Session, Depends(get_session)]


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check."""
    return {"status": "ok"}


@app.post("/webhooks/alerts", response_model=AlertAck, status_code=202)
def receive_alert(alert: AlertIn, session: SessionDep) -> AlertAck:
    """Receive an error report and file it under a new or existing incident."""
    incident, created = record_alert(session, alert)
    assert incident.id is not None
    return AlertAck(incident_id=incident.id, created=created, occurrences=incident.occurrences)


@app.get("/incidents", response_model=list[IncidentRead])
def get_incidents(session: SessionDep) -> list[Incident]:
    """All incidents, most recently seen first."""
    return list_incidents(session)


@app.get("/incidents/{incident_id}", response_model=IncidentRead)
def get_incident(incident_id: int, session: SessionDep) -> Incident:
    """One incident, or 404."""
    incident = session.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident
