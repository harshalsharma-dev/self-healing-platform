from decimal import ROUND_HALF_UP, Decimal

from demo_app.models import Invoice, Order

MONEY_PRECISION = Decimal("0.01")


def round_money(amount: Decimal) -> Decimal:
    return amount.quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


def calculate_subtotal(order: Order) -> Decimal:
    subtotal = sum(
        (item.unit_price * item.quantity for item in order.items),
        Decimal("0.00"),
    )

    return round_money(subtotal)


def calculate_discount(
    subtotal: Decimal,
    discount_pct: Decimal,
) -> Decimal:
    discount_amount = subtotal * discount_pct / Decimal("100")

    return round_money(discount_amount)


def generate_invoice(order: Order) -> Invoice:
    subtotal = calculate_subtotal(order)

    discount_amount = calculate_discount(
        subtotal,
        order.discount_pct,
    )

    total_amount = round_money(subtotal + discount_amount)

    return Invoice(
        order_id=order.order_id,
        customer_id=order.customer_id,
        subtotal=subtotal,
        discount_pct=order.discount_pct,
        discount_amount=discount_amount,
        total_amount=total_amount,
    )
