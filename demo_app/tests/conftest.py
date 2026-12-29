import pytest
from fastapi.testclient import TestClient

from demo_app.main import app
from demo_app.orders import clear_orders


@pytest.fixture(autouse=True)
def reset_orders():
    clear_orders()
    yield
    clear_orders()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def order_payload():
    return {
        "customer_id": "CUST001",
        "items": [
            {
                "product_id": "PROD001",
                "product_name": "Keyboard",
                "quantity": 2,
                "unit_price": "1500.00",
            },
            {
                "product_id": "PROD002",
                "product_name": "Mouse",
                "quantity": 1,
                "unit_price": "500.00",
            },
        ],
        "discount_pct": 10,
    }
