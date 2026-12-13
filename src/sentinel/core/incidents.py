"""Turning alerts into incidents: create a new one or update an existing one."""

from sqlmodel import Session, col, select

from sentinel.core.fingerprint import compute_fingerprint, culprit
from sentinel.core.models import AlertIn, Incident


def record_alert(session: Session, alert: AlertIn) -> tuple[Incident, bool]:
    """Store an alert. Returns (incident, created) where created=False means a duplicate."""
    fingerprint = compute_fingerprint(alert)
    incident = session.exec(select(Incident).where(Incident.fingerprint == fingerprint)).first()

    if incident is None:
        incident = Incident(
            fingerprint=fingerprint,
            service=alert.service,
            error_type=alert.error_type,
            message=alert.message,
            culprit=culprit(alert),
            first_seen=alert.occurred_at,
            last_seen=alert.occurred_at,
            latest_traceback=alert.traceback,
        )
        created = True
    else:
        incident.occurrences += 1
        incident.last_seen = alert.occurred_at
        incident.message = alert.message  # keep the most recent wording
        incident.latest_traceback = alert.traceback
        created = False

    session.add(incident)
    session.commit()
    session.refresh(incident)  # reload from the database (fills in the id)
    return incident, created


def list_incidents(session: Session) -> list[Incident]:
    """All incidents, most recently seen first."""
    statement = select(Incident).order_by(col(Incident.last_seen).desc())
    return list(session.exec(statement).all())
