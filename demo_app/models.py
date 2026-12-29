from decimal import Decimal

from pydantic import BaseModel, Field


class OrderItem(BaseModel):
    product_id: str = Field(min_length=1)
    product_name: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    unit_price: Decimal = Field(gt=0, decimal_places=2)


class OrderCreate(BaseModel):
    customer_id: str = Field(min_length=1)
    items: list[OrderItem] = Field(min_length=1)
    discount_pct: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        le=100,
        decimal_places=2,
    )


class Order(OrderCreate):
    order_id: str


class Invoice(BaseModel):
    order_id: str
    customer_id: str
    subtotal: Decimal
    discount_pct: Decimal
    discount_amount: Decimal
    total_amount: Decimal
