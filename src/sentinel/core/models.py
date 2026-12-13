"""Alerts coming in, and the incidents Sentinel builds from them."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel

# ---------- Incoming alert (the webhook's JSON body) ----------


class StackFrame(SQLModel):
    """One line of a traceback: where the code was when the error happened."""

    filename: str
    lineno: int
    function: str
    code: str | None = None  # the source line, if available
    in_app: bool  # True = our code; False = a library (FastAPI, pydantic, ...)


class RequestInfo(SQLModel):
    """The HTTP request that triggered the error."""

    method: str
    path: str


class AlertIn(SQLModel):
    """An error report sent by a monitored service."""

    service: str = Field(min_length=1, max_length=100)
    environment: str = "local"
    error_type: str  # e.g. "AttributeError"
    message: str  # e.g. "'NoneType' object has no attribute 'stock'"
    traceback: str  # the full traceback text, exactly as Python prints it
    frames: list[StackFrame] = Field(min_length=1)  # outermost first, innermost last
    request: RequestInfo | None = None
    occurred_at: datetime


# ---------- Incident (the database table) ----------


class Incident(SQLModel, table=True):
    """A group of identical errors. Fifty identical crashes become ONE incident."""

    id: int | None = Field(default=None, primary_key=True)
    fingerprint: str = Field(index=True, unique=True, max_length=64)
    service: str
    error_type: str
    message: str
    culprit: str  # "file:function" where the error happened in OUR code
    status: str = "open"
    occurrences: int = 1
    first_seen: datetime = Field(default_factory=lambda: datetime.now(UTC))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(UTC))
    latest_traceback: str


# ---------- API responses ----------


class AlertAck(SQLModel):
    """The reply to a webhook call: which incident the alert was filed under."""

    incident_id: int
    created: bool  # True = brand-new incident; False = duplicate of an existing one
    occurrences: int


class IncidentRead(SQLModel):
    """An incident as returned by the API."""

    id: int
    fingerprint: str
    service: str
    error_type: str
    message: str
    culprit: str
    status: str
    occurrences: int
    first_seen: datetime
    last_seen: datetime
    latest_traceback: str
