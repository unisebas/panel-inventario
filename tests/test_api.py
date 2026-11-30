import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    # Base en memoria: cada prueba empieza con los mismos datos y no toca archivos.
    with TestClient(create_app("sqlite://")) as test_client:
        yield test_client


def product(client, product_id=1):
    return next(p for p in client.get("/api/products").json() if p["id"] == product_id)


def test_summary_matches_product_list(client):
    products = client.get("/api/products").json()
    summary = client.get("/api/summary").json()
    assert summary["products"] == len(products)
    assert summary["inventory_value"] == sum(p["stock"] * p["unit_price"] for p in products)
    assert summary["low_stock"] == sum(p["stock"] <= p["min_stock"] for p in products)


def test_entry_increases_stock(client):
    before = product(client)["stock"]
    response = client.post("/api/movements", json={"product_id": 1, "kind": "in", "quantity": 5})
    assert response.status_code == 201
    assert product(client)["stock"] == before + 5


def test_cannot_take_more_than_available(client):
    before = product(client)["stock"]
    response = client.post("/api/movements", json={"product_id": 1, "kind": "out", "quantity": before + 1})
    assert response.status_code == 409
    assert product(client)["stock"] == before


@pytest.mark.parametrize("payload, status", [
    ({"product_id": 999, "kind": "in", "quantity": 1}, 404),
    ({"product_id": 1, "kind": "in", "quantity": 0}, 422),
    ({"product_id": 1, "kind": "otro", "quantity": 1}, 422),
])
def test_rejects_invalid_movements(client, payload, status):
    assert client.post("/api/movements", json=payload).status_code == status


def test_daily_series_includes_every_day(client):
    series = client.get("/api/movements/daily?days=30").json()
    assert len(series) == 30
    assert len({d["date"] for d in series}) == 30


def test_search_treats_wildcards_as_text(client):
    assert client.get("/api/products", params={"search": "%"}).json() == []
    assert len(client.get("/api/products", params={"search": "red-"}).json()) == 4


def test_dashboard_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Panel de inventario" in response.text
