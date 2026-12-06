"""Database tables and API schemas for the demo shop."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlmodel import Field, SQLModel


class ProductBase(SQLModel):
    """Fields shared by every product schema."""

    name: str = Field(index=True, max_length=120)  # index: fast lookup by name
    description: str = ""
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)  # must be > 0
    stock: int = Field(ge=0)  # can't be negative


class Product(ProductBase, table=True):
    """The database table. `table=True` is what makes it a real table."""

    id: int | None = Field(default=None, primary_key=True)  # None until the DB assigns it


class ProductRead(ProductBase):
    """What the API returns: the same fields, but id is guaranteed to exist."""

    id: int


# ---------- Orders: database tables ----------


class Order(SQLModel, table=True):
    """An order header: the money totals and when it was placed."""

    __tablename__ = "orders"  # "order" is a reserved word in SQL, so we pluralise

    id: int | None = Field(default=None, primary_key=True)
    subtotal: Decimal = Field(max_digits=10, decimal_places=2)
    discount: Decimal = Field(max_digits=10, decimal_places=2)
    total: Decimal = Field(max_digits=10, decimal_places=2)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class OrderLine(SQLModel, table=True):
    """One product within an order, with the price paid at that moment."""

    __tablename__ = "order_lines"

    id: int | None = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="orders.id", index=True)  # which order it belongs to
    product_id: int = Field(foreign_key="product.id")
    quantity: int
    unit_price: Decimal = Field(max_digits=10, decimal_places=2)


# ---------- Orders: API schemas ----------


class OrderItemCreate(SQLModel):
    """One requested item: which product and how many."""

    product_id: int
    quantity: int = Field(gt=0, le=100)  # between 1 and 100


class OrderCreate(SQLModel):
    """The JSON body of POST /orders."""

    items: list[OrderItemCreate] = Field(min_length=1)  # at least one item
    discount_code: str | None = None  # optional


class OrderLineRead(SQLModel):
    """One line of an order, as returned by the API."""

    product_id: int
    quantity: int
    unit_price: Decimal


class OrderRead(SQLModel):
    """An order as returned by the API. Money may have at most 2 decimal places."""

    id: int
    subtotal: Decimal = Field(max_digits=10, decimal_places=2)
    discount: Decimal = Field(max_digits=10, decimal_places=2)
    total: Decimal = Field(max_digits=10, decimal_places=2)
    created_at: datetime
    lines: list[OrderLineRead]
