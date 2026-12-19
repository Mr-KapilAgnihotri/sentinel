"""Business logic for orders. Routes stay thin; the rules live here."""

from decimal import ROUND_HALF_UP, Decimal
from typing import cast

from sqlmodel import Session, select

from demo_shop import bugs
from demo_shop.models import Order, OrderCreate, OrderLine, OrderLineRead, OrderRead, Product

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
DISCOUNT_CODES: dict[str, Decimal] = {
    "WELCOME10": Decimal("0.10"),
    "BIGSPENDER": Decimal("0.20"),
}


class OrderError(Exception):
    """A business rule was broken: unknown product, not enough stock, bad discount code."""


def calculate_discount(subtotal: Decimal, code: str | None) -> Decimal:
    """Return the discount amount for a code, rounded to the cent."""
    if bugs.is_active("discount_code_none_crash"):
        # PLANTED BUG: forgets that the discount code is optional and may be None.
        code = cast(str, code).upper()
    if code is None:
        return ZERO
    if bugs.is_active("discount_unknown_code_keyerror"):
        # PLANTED BUG: indexing with [] instead of .get(), so an unknown code raises KeyError.
        rate: Decimal | None = DISCOUNT_CODES[code.upper()]
    else:
        rate = DISCOUNT_CODES.get(code.upper())
    if rate is None:
        raise OrderError(f"Unknown discount code: {code}")
    if bugs.is_active("discount_float_rounding"):
        # PLANTED BUG: float arithmetic and no rounding, so money gets many decimals.
        return Decimal(float(subtotal) * float(rate))
    return (subtotal * rate).quantize(CENT, rounding=ROUND_HALF_UP)


def place_order(session: Session, order_in: OrderCreate) -> OrderRead:
    """Check stock, reserve it, price the order and save it, all in one transaction."""
    reserved: list[tuple[int, int, Decimal]] = []  # (product_id, quantity, unit_price)
    subtotal = ZERO

    for item in order_in.items:
        product = session.get(Product, item.product_id)
        if product is None:
            if not bugs.is_active("missing_product_crash"):
                raise OrderError(f"Product {item.product_id} does not exist")
            # PLANTED BUG: carries on as if the product had been found.
            product = cast(Product, product)
        if product.stock < item.quantity:
            raise OrderError(f"Not enough stock for {product.name}")
        product.stock -= item.quantity
        if bugs.is_active("subtotal_float_mixing"):
            # PLANTED BUG: mixes a float into Decimal arithmetic, which Python refuses.
            subtotal += cast(Decimal, float(product.price) * item.quantity)
        else:
            subtotal += product.price * item.quantity
        reserved.append((item.product_id, item.quantity, product.price))

    discount = calculate_discount(subtotal, order_in.discount_code)
    order = Order(subtotal=subtotal, discount=discount, total=subtotal - discount)
    session.add(order)
    session.flush()  # sends the INSERT so the database assigns order.id (not yet committed)
    assert order.id is not None  # narrows `int | None` to `int` for mypy

    lines = [
        OrderLine(order_id=order.id, product_id=pid, quantity=qty, unit_price=price)
        for pid, qty, price in reserved
    ]
    session.add_all(lines)
    response = _to_read(order, lines)  # build (and validate) the response BEFORE saving
    session.commit()  # only now does everything become permanent
    return response


def get_order(session: Session, order_id: int) -> OrderRead | None:
    """Load one order with its lines, or None if it doesn't exist."""
    order = session.get(Order, order_id)
    if order is None:
        return None
    lines = session.exec(select(OrderLine).where(OrderLine.order_id == order_id)).all()
    return _to_read(order, list(lines))


def _to_read(order: Order, lines: list[OrderLine]) -> OrderRead:
    """Convert database objects into the public API schema."""
    assert order.id is not None
    return OrderRead(
        id=order.id,
        subtotal=order.subtotal,
        discount=order.discount,
        total=order.total,
        created_at=order.created_at,
        lines=[
            OrderLineRead(
                product_id=line.product_id, quantity=line.quantity, unit_price=line.unit_price
            )
            for line in lines
        ],
    )
