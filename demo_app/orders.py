from uuid import uuid4

from demo_app.models import Order, OrderCreate

_orders: dict[str, Order] = {}


def create_order(order_data: OrderCreate) -> Order:
    order_id = f"ORD-{uuid4().hex}"

    order = Order(
        order_id=order_id,
        **order_data.model_dump(),
    )

    _orders[order_id] = order

    return order


def get_order(order_id: str) -> Order | None:
    return _orders.get(order_id)


def clear_orders() -> None:
    _orders.clear()
