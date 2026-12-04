"""Starter catalogue, so the shop isn't empty on first run."""

from decimal import Decimal

from sqlmodel import Session, select

from demo_shop.models import Product


def starter_products() -> list[Product]:
    """Build fresh objects each call (objects get bound to one session)."""
    return [
        Product(
            name="Mechanical keyboard",
            description="Tactile switches",
            price=Decimal("89.99"),
            stock=25,
        ),
        Product(
            name="Wireless mouse",
            description="Ergonomic, 2.4 GHz",
            price=Decimal("34.50"),
            stock=40,
        ),
        Product(
            name="USB-C hub",
            description="7 ports, 100 W passthrough",
            price=Decimal("49.00"),
            stock=15,
        ),
        Product(
            name="27-inch monitor", description="1440p, 144 Hz", price=Decimal("279.00"), stock=8
        ),
        Product(
            name="Laptop stand",
            description="Aluminium, adjustable",
            price=Decimal("39.90"),
            stock=0,
        ),
    ]


def seed(session: Session) -> None:
    """Insert the starter products only if the table is empty (safe to run repeatedly)."""
    if session.exec(select(Product)).first() is not None:
        return
    session.add_all(starter_products())
    session.commit()
