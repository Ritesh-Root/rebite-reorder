"""API DTOs (Pydantic v2) — the request/response shapes published in the frontend contract."""
from __future__ import annotations

from pydantic import BaseModel, Field

# --- Reference data shared across responses ---


class RestaurantInfo(BaseModel):
    id: str
    name: str
    is_open: bool
    next_open_slot: str | None = None
    serviceable: bool


class AddressInfo(BaseModel):
    id: str
    label: str
    line: str
    serviceable: bool


class PaymentInfo(BaseModel):
    id: str
    label: str
    type: str
    expired: bool


class SubstituteInfo(BaseModel):
    item_id: str
    name: str
    unit_price: int


class CartItem(BaseModel):
    item_id: str
    name: str
    qty: int
    customizations: list[str] = Field(default_factory=list)
    unit_price: int
    original_unit_price: int
    available: bool
    price_changed: bool
    substitute: SubstituteInfo | None = None


class Issue(BaseModel):
    code: str
    severity: str  # "blocker" | "warning" | "info"
    message: str
    item_id: str | None = None
    suggested_action: str


class ItemPreview(BaseModel):
    name: str
    emoji: str | None = None


# --- Order history / detail ---


class OrderSummary(BaseModel):
    order_id: str
    restaurant_id: str
    restaurant_name: str
    items_preview: list[ItemPreview]
    item_count: int
    total: int
    last_ordered_at: str
    order_count: int
    is_weekly_usual: bool
    cadence_days: int


class OrderHistoryResponse(BaseModel):
    orders: list[OrderSummary]


class OrderDetail(OrderSummary):
    items: list[CartItem]


# --- Reorder cart (core) ---


class ReorderCart(BaseModel):
    cart_id: str
    source_order_id: str
    restaurant: RestaurantInfo
    items: list[CartItem]
    delivery_address: AddressInfo
    payment_method: PaymentInfo
    subtotal: int
    original_subtotal: int
    delivery_fee: int
    total: int
    min_order_value: int
    min_order_met: bool
    issues: list[Issue] = Field(default_factory=list)
    ready_to_place: bool
    saved_addresses: list[AddressInfo] = Field(default_factory=list)
    saved_payments: list[PaymentInfo] = Field(default_factory=list)


# --- Requests ---


class ReorderRequest(BaseModel):
    source_order_id: str


class Resolution(BaseModel):
    code: str
    action: str
    item_id: str | None = None
    value: str | None = None  # carries address_id / payment_id / slot / item_id to add


class ResolveRequest(BaseModel):
    cart_id: str
    resolutions: list[Resolution] = Field(default_factory=list)


class PlaceRequest(BaseModel):
    cart_id: str


class Confirmation(BaseModel):
    order_id: str
    status: str  # "confirmed" | "scheduled"
    eta_minutes: int | None = None
    scheduled_for: str | None = None
    total: int


class SessionMetric(BaseModel):
    session_id: str
    taps: int
    duration_ms: int
    completed: bool
    edge_cases: list[str] = Field(default_factory=list)
