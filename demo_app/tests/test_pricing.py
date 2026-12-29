from decimal import Decimal


def test_invoice_without_discount(client, order_payload):
    order_payload["discount_pct"] = 0

    order = client.post("/orders", json=order_payload).json()

    response = client.get(f"/orders/{order['order_id']}/invoice")

    assert response.status_code == 200

    invoice = response.json()

    assert Decimal(invoice["subtotal"]) == Decimal("3500.00")
    assert Decimal(invoice["discount_amount"]) == Decimal("0.00")
    assert Decimal(invoice["total_amount"]) == Decimal("3500.00")


def test_invoice_with_discount(client, order_payload):
    order = client.post("/orders", json=order_payload).json()

    response = client.get(f"/orders/{order['order_id']}/invoice")

    assert response.status_code == 200

    invoice = response.json()

    assert Decimal(invoice["subtotal"]) == Decimal("3500.00")
    assert Decimal(invoice["discount_pct"]) == Decimal("10")
    assert Decimal(invoice["discount_amount"]) == Decimal("350.00")
    assert Decimal(invoice["total_amount"]) == Decimal("3150.00")


def test_invoice_with_full_discount(client, order_payload):
    order_payload["discount_pct"] = 100

    order = client.post("/orders", json=order_payload).json()

    response = client.get(f"/orders/{order['order_id']}/invoice")

    assert response.status_code == 200

    invoice = response.json()

    assert Decimal(invoice["discount_amount"]) == Decimal("3500.00")
    assert Decimal(invoice["total_amount"]) == Decimal("0.00")


def test_invoice_nonexistent_order(client):
    response = client.get("/orders/ORD-INVALID/invoice")

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"
