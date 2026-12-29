def test_create_order(client, order_payload):
    response = client.post("/orders", json=order_payload)

    assert response.status_code == 201

    data = response.json()

    assert data["order_id"].startswith("ORD-")
    assert data["customer_id"] == "CUST001"
    assert len(data["items"]) == 2


def test_get_existing_order(client, order_payload):
    created = client.post("/orders", json=order_payload).json()

    response = client.get(f"/orders/{created['order_id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_nonexistent_order(client):
    response = client.get("/orders/ORD-INVALID")

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"


def test_create_order_invalid_quantity(client, order_payload):
    order_payload["items"][0]["quantity"] = 0

    response = client.post("/orders", json=order_payload)

    assert response.status_code == 422


def test_create_order_empty_items(client, order_payload):
    order_payload["items"] = []

    response = client.post("/orders", json=order_payload)

    assert response.status_code == 422


def test_create_order_invalid_discount(client, order_payload):
    order_payload["discount_pct"] = 110

    response = client.post("/orders", json=order_payload)

    assert response.status_code == 422
