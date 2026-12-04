"""Database tables and API schemas for the demo shop."""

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
