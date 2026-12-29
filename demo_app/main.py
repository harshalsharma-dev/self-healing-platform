from fastapi import FastAPI, HTTPException, status

from demo_app.models import Invoice, Order, OrderCreate
from demo_app.orders import create_order, get_order
from demo_app.pricing import generate_invoice

app = FastAPI(
    title="ShopLite API",
    description="Demo e-commerce application for Self-Healing Platform",
    version="0.1.0",
)


@app.post(
    "/orders",
    response_model=Order,
    status_code=status.HTTP_201_CREATED,
)
def create_order_endpoint(order_data: OrderCreate) -> Order:
    return create_order(order_data)


@app.get("/orders/{order_id}", response_model=Order)
def get_order_endpoint(order_id: str) -> Order:
    order = get_order(order_id)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    return order


@app.get("/orders/{order_id}/invoice", response_model=Invoice)
def get_invoice_endpoint(order_id: str) -> Invoice:
    order = get_order(order_id)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    return generate_invoice(order)
