"""Tests for the demo shop's product endpoints."""

from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_products_returns_seeded_catalogue(client: TestClient) -> None:
    response = client.get("/products")
    assert response.status_code == 200
    assert len(response.json()) == 5


def test_get_product_returns_one_product(client: TestClient) -> None:
    response = client.get("/products/1")
    assert response.status_code == 200
    assert response.json()["name"] == "Mechanical keyboard"


def test_get_missing_product_returns_404(client: TestClient) -> None:
    response = client.get("/products/999")
    assert response.status_code == 404
