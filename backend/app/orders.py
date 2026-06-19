"""Order history + detail services."""
from __future__ import annotations

from .errors import NotFoundError
from .models import CartItem, ItemPreview, OrderDetail, OrderSummary, SubstituteInfo
from .store import ITEM_NAMES, ORDERS, RESTAURANTS

# A "weekly usual" = ordered often, on a roughly weekly cadence.
_USUAL_MIN_ORDERS = 4
_USUAL_MAX_CADENCE_DAYS = 8

# Cosmetic only — the frontend renders real images by item name; emoji is a fallback hint.
EMOJI: dict[str, str] = {
    "Veg Thali": "🍛", "Masala Dosa": "🥞", "Curd Rice": "🍚",
    "Paneer Butter Masala": "🧀", "Dal Tadka": "🍲", "Chicken Biryani": "🍗",
    "Veg Biryani": "🍚", "Butter Chicken": "🍛", "Naan": "🫓",
    "Quinoa Salad": "🥗", "Smoothie Bowl": "🥣", "Paneer Tikka": "🧆", "Butter Naan": "🫓",
}


def _is_weekly_usual(order_count: int, cadence_days: int) -> bool:
    return order_count >= _USUAL_MIN_ORDERS and cadence_days <= _USUAL_MAX_CADENCE_DAYS


def _emoji(name: str) -> str:
    return EMOJI.get(name, "🍽️")


def _items_preview(items) -> list[ItemPreview]:
    return [
        ItemPreview(name=ITEM_NAMES.get(i.item_id, i.item_id), emoji=_emoji(ITEM_NAMES.get(i.item_id, i.item_id)))
        for i in items
    ]


def _order_total(items) -> int:
    return sum(i.snapshot_price * i.qty for i in items)


def _summary(order) -> OrderSummary:
    restaurant = RESTAURANTS[order.restaurant_id]
    return OrderSummary(
        order_id=order.order_id,
        restaurant_id=order.restaurant_id,
        restaurant_name=restaurant.name,
        items_preview=_items_preview(order.items),
        item_count=sum(i.qty for i in order.items),
        total=_order_total(order.items),
        last_ordered_at=order.last_ordered_at,
        order_count=order.order_count,
        is_weekly_usual=_is_weekly_usual(order.order_count, order.cadence_days),
        cadence_days=order.cadence_days,
    )


def list_history(user_id: str) -> list[OrderSummary]:
    summaries = [_summary(order) for order in ORDERS.values()]
    # Usuals first, then most-recent first — so the reorder target is at the top.
    summaries.sort(key=lambda s: (not s.is_weekly_usual, -_date_int(s.last_ordered_at)))
    return summaries


def _date_int(date_str: str) -> int:
    return int(date_str.replace("-", ""))


def get_order_detail(order_id: str) -> OrderDetail:
    order = ORDERS.get(order_id)
    if order is None:
        raise NotFoundError(f"order {order_id} not found")
    restaurant = RESTAURANTS[order.restaurant_id]

    items: list[CartItem] = []
    for i in order.items:
        menu_item = restaurant.menu.get(i.item_id)
        available = menu_item is not None and menu_item.available
        unit_price = menu_item.price if menu_item else i.snapshot_price
        substitute = None
        if not available and menu_item and menu_item.substitute_id:
            sub = restaurant.menu[menu_item.substitute_id]
            substitute = SubstituteInfo(item_id=sub.item_id, name=sub.name, unit_price=sub.price)
        items.append(CartItem(
            item_id=i.item_id,
            name=ITEM_NAMES.get(i.item_id, i.item_id),
            qty=i.qty,
            customizations=list(i.customizations),
            unit_price=unit_price,
            original_unit_price=i.snapshot_price,
            available=available,
            price_changed=unit_price != i.snapshot_price,
            substitute=substitute,
        ))

    base = _summary(order)
    return OrderDetail(**base.model_dump(), items=items)
