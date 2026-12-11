from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# Seed data: customer 1 owns recipients 1-2, customer 2 owns 3-4,
# customer 3 owns 5, customers 4 and 5 have no transfers.


def money(value):
    return Decimal(str(value))


def create_transfer(customer_id=1, recipient_id=1, amount=100):
    return client.post(
        "/transfers",
        json={"customerId": customer_id, "recipientId": recipient_id, "amount": amount},
    )


# ---------- GET /health ----------

def test_health_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_returns_error_when_database_is_down(monkeypatch):
    def broken_connection():
        raise ConnectionError("database down")

    monkeypatch.setattr("app.main.get_connection", broken_connection)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["status"] == "error"


# ---------- POST /transfers ----------

def test_create_transfer_success():
    response = create_transfer(amount=100)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "PENDING"
    assert body["customerId"] == 1
    assert body["recipientId"] == 1
    assert money(body["amount"]) == Decimal("100.00")
    assert money(body["fee"]) == Decimal("3.00")
    assert money(body["total"]) == Decimal("103.00")


def test_create_transfer_applies_minimum_fee():
    body = create_transfer(amount=50).json()
    assert money(body["fee"]) == Decimal("2.00")
    assert money(body["total"]) == Decimal("52.00")


def test_create_transfer_rejects_amount_too_low():
    response = create_transfer(amount=5)
    assert response.status_code == 400
    assert "between 10 and 1000" in response.json()["detail"]


def test_create_transfer_rejects_amount_too_high():
    assert create_transfer(amount=1000.01).status_code == 400


def test_create_transfer_rejects_more_than_two_decimals():
    assert create_transfer(amount=10.005).status_code == 400


def test_create_transfer_rejects_missing_fields():
    response = client.post("/transfers", json={"customerId": 1})
    assert response.status_code == 400


def test_create_transfer_rejects_non_numeric_amount():
    response = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": "abc"},
    )
    assert response.status_code == 400


def test_create_transfer_rejects_unknown_customer():
    response = create_transfer(customer_id=999999, recipient_id=1)
    assert response.status_code == 400
    assert "does not exist" in response.json()["detail"]


def test_create_transfer_rejects_recipient_of_another_customer():
    # Recipient 3 belongs to customer 2, not customer 1.
    response = create_transfer(customer_id=1, recipient_id=3)
    assert response.status_code == 400
    assert "does not belong" in response.json()["detail"]


# ---------- GET /transfers/{id} ----------

def test_get_transfer_returns_it():
    created = create_transfer(amount=200).json()
    response = client.get(f"/transfers/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_transfer_not_found():
    assert client.get("/transfers/999999999").status_code == 404


# ---------- PATCH /transfers/{id}/cancel ----------

def test_cancel_pending_transfer():
    created = create_transfer().json()
    response = client.patch(f"/transfers/{created['id']}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


def test_cancel_twice_returns_409():
    created = create_transfer().json()
    client.patch(f"/transfers/{created['id']}/cancel")
    response = client.patch(f"/transfers/{created['id']}/cancel")
    assert response.status_code == 409


def test_cancel_missing_transfer_returns_404():
    assert client.patch("/transfers/999999999/cancel").status_code == 404


# ---------- GET /customers/{id}/transfers ----------

def test_list_transfers_newest_first():
    create_transfer()
    response = client.get("/customers/1/transfers")
    assert response.status_code == 200
    dates = [t["createdAt"] for t in response.json()]
    assert len(dates) >= 2
    assert dates == sorted(dates, reverse=True)


def test_list_transfers_filters_by_status():
    created = create_transfer().json()
    client.patch(f"/transfers/{created['id']}/cancel")
    response = client.get("/customers/1/transfers?status=CANCELLED")
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) >= 1
    assert all(t["status"] == "CANCELLED" for t in rows)


def test_list_transfers_rejects_invalid_status():
    assert client.get("/customers/1/transfers?status=BANANA").status_code == 400


def test_list_transfers_unknown_customer_returns_404():
    assert client.get("/customers/999999/transfers").status_code == 404