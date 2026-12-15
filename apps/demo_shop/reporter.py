"""Error reporter: turns an unhandled exception into an alert and sends it to Sentinel.

Golden rule: reporting must NEVER make things worse. If Sentinel is down or slow,
we log a warning and move on; the shop's own behaviour is unchanged.
"""

import logging
import traceback
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from demo_shop.config import settings

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]  # reporter.py -> demo_shop -> apps -> root
VENV_DIR = PROJECT_ROOT / ".venv"


def _describe_frame(frame: traceback.FrameSummary) -> dict[str, Any]:
    """Convert one traceback frame into JSON, marking whether it is our own code."""
    path = Path(frame.filename).resolve()
    in_app = path.is_relative_to(PROJECT_ROOT) and not path.is_relative_to(VENV_DIR)
    filename = path.relative_to(PROJECT_ROOT).as_posix() if in_app else frame.filename
    return {
        "filename": filename,
        "lineno": frame.lineno or 0,
        "function": frame.name,
        "code": frame.line,
        "in_app": in_app,
    }


def build_alert(exc: BaseException, method: str, path: str) -> dict[str, Any]:
    """Build the JSON body Sentinel's webhook expects. A pure function: easy to test."""
    frames = traceback.extract_tb(exc.__traceback__)
    return {
        "service": "demo-shop",
        "environment": settings.environment,
        "error_type": type(exc).__name__,
        "message": str(exc),
        "traceback": "".join(traceback.format_exception(exc)),
        "frames": [_describe_frame(frame) for frame in frames],
        "request": {"method": method, "path": path},
        "occurred_at": datetime.now(UTC).isoformat(),
    }


async def send_alert(
    payload: dict[str, Any], transport: httpx.AsyncBaseTransport | None = None
) -> bool:
    """POST the alert to Sentinel. Returns True on success, False (with a warning) on failure."""
    url = f"{settings.sentinel_url.rstrip('/')}/webhooks/alerts"
    try:
        async with httpx.AsyncClient(transport=transport, timeout=2.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()  # turns 4xx/5xx replies into an exception
    except httpx.HTTPError as err:
        logger.warning("Could not report error to Sentinel: %s", err)
        return False
    return True


async def report(exc: BaseException, method: str, path: str) -> None:
    """Report a crash to Sentinel, if reporting is switched on."""
    if not settings.sentinel_url:
        return
    await send_alert(build_alert(exc, method, path))
