"""Demo shop API: the service Sentinel will monitor and debug."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlmodel import Session, select

from demo_shop import reporter
from demo_shop.db import engine, get_session, init_db
from demo_shop.models import OrderCreate, OrderRead, Product, ProductRead
from demo_shop.seed import seed
from demo_shop.services import OrderError, get_order, place_order


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Code before `yield` runs at startup; code after it runs at shutdown."""
    init_db()
    with Session(engine) as session:
        seed(session)
    yield


app = FastAPI(title="Demo Shop", version="0.1.0", lifespan=lifespan)

# A reusable type meaning "a Session, provided by get_session".
SessionDep = Annotated[Session, Depends(get_session)]


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """Last line of defence: report any unhandled crash to Sentinel, then answer 500."""
    await reporter.report(exc, request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check: monitoring systems call this to see if the service is up."""
    return {"status": "ok"}


@app.get("/products", response_model=list[ProductRead])
def list_products(session: SessionDep) -> list[Product]:
    """Return the full catalogue."""
    return list(session.exec(select(Product)).all())


@app.get("/products/{product_id}", response_model=ProductRead)
def get_product(product_id: int, session: SessionDep) -> Product:
    """Return one product, or 404 if it doesn't exist."""
    product = session.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/orders", response_model=OrderRead, status_code=201)
def create_order(order_in: OrderCreate, session: SessionDep) -> OrderRead:
    """Place an order. A broken business rule becomes 400 Bad Request."""
    try:
        return place_order(session, order_in)
    except OrderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/orders/{order_id}", response_model=OrderRead)
def read_order(order_id: int, session: SessionDep) -> OrderRead:
    """Return one order with its lines, or 404 if it doesn't exist."""
    order = get_order(session, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
