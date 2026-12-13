"""Fingerprinting: decide whether two alerts describe the same underlying problem."""

import hashlib

from sentinel.core.models import AlertIn, StackFrame


def culprit_frame(frames: list[StackFrame]) -> StackFrame:
    """The innermost frame in OUR code; fall back to the innermost frame of all."""
    for frame in reversed(frames):  # innermost first
        if frame.in_app:
            return frame
    return frames[-1]


def culprit(alert: AlertIn) -> str:
    """A short human-readable location, e.g. 'apps/demo_shop/services.py:place_order'."""
    frame = culprit_frame(alert.frames)
    return f"{frame.filename}:{frame.function}"


def compute_fingerprint(alert: AlertIn) -> str:
    """Hash the stable parts of an alert into a 64-character id.

    Deliberately left out:
    - the line number: it shifts whenever someone edits code above it;
    - the message: it often contains changing values (ids, amounts).
    """
    frame = culprit_frame(alert.frames)
    key = "|".join([alert.service, alert.error_type, frame.filename, frame.function])
    return hashlib.sha256(key.encode("utf-8")).hexdigest()
