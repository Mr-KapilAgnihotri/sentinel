"""Bug switchboard: planted bugs that can be switched on for Sentinel to investigate.

Every bug is OFF unless its id is listed in the SHOP_ACTIVE_BUGS environment variable.
Each id will match an incident scenario in benchmarks/incidents/.
"""

from demo_shop.config import settings

KNOWN_BUGS = frozenset(
    {
        "missing_product_crash",
        "discount_code_none_crash",
        "discount_float_rounding",
        "discount_unknown_code_keyerror",
        "subtotal_float_mixing",
    }
)


def is_active(bug_id: str) -> bool:
    """Return True if this planted bug is switched on."""
    if bug_id not in KNOWN_BUGS:
        raise ValueError(f"Unknown bug id: {bug_id!r}")  # catches typos in bug ids
    return bug_id in settings.active_bug_ids
