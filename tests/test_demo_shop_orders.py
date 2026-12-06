"""Tests for placing and reading orders, including the planted bugs."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from demo_shop import bugs
from demo_shop.config import settings
from demo_shop.services import OrderError, calculate_discount


def order_body(product_id: int, quantity: int, code: str | None = None) -> dict[str, object]:
    """Build the JSON body for POST /orders."""
    body: dict[str, object] = {"items": [{"product_id": product_id, "quantity": quantity}]}
    if code is not None:
        body["discount_code"] = code
    return body


# ---------- Unit tests: one function, no HTTP, no database ----------


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("WELCOME10", Decimal("10.00")),
        ("welcome10", Decimal("10.00")),  # codes are case-insensitive
        ("BIGSPENDER", Decimal("20.00")),
        (None, Decimal("0.00")),
    ],
)
def test_calculate_discount(code: str | None, expected: Decimal) -> None:
    assert calculate_discount(Decimal("100.00"), code) == expected


def test_discount_is_rounded_to_the_cent() -> None:
    assert calculate_discount(Decimal("89.99"), "WELCOME10") == Decimal("9.00")  # 8.999 -> 9.00


def test_unknown_discount_code_raises() -> None:
    with pytest.raises(OrderError, match="Unknown discount code"):
        calculate_discount(Decimal("100.00"), "FAKE")


# ---------- Integration tests: HTTP + database together ----------


def test_place_order_returns_201_with_totals(client: TestClient) -> None:
    response = client.post("/orders", json=order_body(product_id=1, quantity=2))

    assert response.status_code == 201
    data = response.json()
    assert data["subtotal"] == "179.98"
    assert data["discount"] == "0.00"
    assert data["total"] == "179.98"
    assert data["lines"] == [{"product_id": 1, "quantity": 2, "unit_price": "89.99"}]


def test_discount_code_is_applied(client: TestClient) -> None:
    response = client.post("/orders", json=order_body(product_id=1, quantity=1, code="WELCOME10"))

    data = response.json()
    assert data["discount"] == "9.00"
    assert data["total"] == "80.99"


def test_order_reduces_stock(client: TestClient) -> None:
    client.post("/orders", json=order_body(product_id=1, quantity=2))

    assert client.get("/products/1").json()["stock"] == 23  # was 25


def test_can_order_exactly_the_remaining_stock(client: TestClient) -> None:
    response = client.post("/orders", json=order_body(product_id=4, quantity=8))  # stock is 8

    assert response.status_code == 201


def test_order_can_be_read_back(client: TestClient) -> None:
    created = client.post("/orders", json=order_body(product_id=2, quantity=1)).json()

    response = client.get(f"/orders/{created['id']}")

    assert response.status_code == 200
    assert response.json()["total"] == "34.50"


def test_missing_order_returns_404(client: TestClient) -> None:
    assert client.get("/orders/999").status_code == 404


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (order_body(product_id=999, quantity=1), "does not exist"),
        (order_body(product_id=5, quantity=1), "Not enough stock"),
        (order_body(product_id=1, quantity=1, code="FAKE"), "Unknown discount code"),
    ],
    ids=["unknown-product", "out-of-stock", "bad-discount-code"],
)
def test_business_rule_violations_return_400(
    client: TestClient, body: dict[str, object], message: str
) -> None:
    response = client.post("/orders", json=body)

    assert response.status_code == 400
    assert message in response.json()["detail"]


def test_failed_order_does_not_change_stock(client: TestClient) -> None:
    # Item 1 is fine, item 2 is out of stock, so the whole order must be rolled back.
    body = {"items": [{"product_id": 1, "quantity": 2}, {"product_id": 5, "quantity": 1}]}

    client.post("/orders", json=body)

    assert client.get("/products/1").json()["stock"] == 25  # unchanged


@pytest.mark.parametrize(
    "body",
    [order_body(product_id=1, quantity=0), {"items": []}],
    ids=["zero-quantity", "no-items"],
)
def test_invalid_input_returns_422(client: TestClient, body: dict[str, object]) -> None:
    assert client.post("/orders", json=body).status_code == 422


# ---------- Planted bugs: prove each one really crashes when switched on ----------


@pytest.mark.parametrize(
    ("bug_id", "body", "expected_error"),
    [
        ("missing_product_crash", order_body(product_id=999, quantity=1), AttributeError),
        ("discount_code_none_crash", order_body(product_id=1, quantity=1), AttributeError),
        (
            "discount_float_rounding",
            order_body(product_id=1, quantity=1, code="WELCOME10"),
            ValidationError,
        ),
    ],
)
def test_planted_bug_crashes_when_switched_on(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    bug_id: str,
    body: dict[str, object],
    expected_error: type[Exception],
) -> None:
    monkeypatch.setattr(settings, "active_bugs", bug_id)

    with pytest.raises(expected_error):
        client.post("/orders", json=body)


def test_unknown_bug_id_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown bug id"):
        bugs.is_active("not_a_real_bug")
