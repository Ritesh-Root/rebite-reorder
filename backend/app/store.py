"""In-memory domain model + seed data.

The seed is engineered so that reordering different past orders triggers each of the eight
edge cases the challenge cares about. This is a demo store (no database) kept intentionally
simple — see plan.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# --- Domain dataclasses (internal; distinct from the API DTOs in models.py) ---


@dataclass(frozen=True)
class MenuItem:
    item_id: str
    name: str
    price: int
    available: bool = True
    substitute_id: str | None = None  # suggested replacement when unavailable
    category: str = "main"


@dataclass(frozen=True)
class Restaurant:
    id: str
    name: str
    is_open: bool
    active: bool  # False == removed from platform (offline)
    serviceable_zones: tuple[str, ...]
    min_order_value: int
    delivery_fee: int
    next_open_slot: str | None
    menu: dict[str, MenuItem]


@dataclass(frozen=True)
class Address:
    id: str
    label: str
    line: str
    zone: str


@dataclass(frozen=True)
class PaymentMethod:
    id: str
    label: str
    type: str
    expired: bool


@dataclass(frozen=True)
class OrderItem:
    item_id: str
    qty: int
    snapshot_price: int  # price the user paid last time
    customizations: tuple[str, ...] = ()


@dataclass(frozen=True)
class OrderRecord:
    order_id: str
    restaurant_id: str
    address_id: str
    payment_id: str
    items: tuple[OrderItem, ...]
    last_ordered_at: str
    order_count: int
    cadence_days: int


@dataclass(frozen=True)
class User:
    user_id: str
    name: str
    address_ids: tuple[str, ...]
    payment_ids: tuple[str, ...]


# --- Seed data ---

ADDRESSES: dict[str, Address] = {
    "a_1": Address("a_1", "Home", "12, 4th Block, Jayanagar", "South"),
    "a_2": Address("a_2", "Office", "WeWork, MG Road", "Central"),
}

PAYMENTS: dict[str, PaymentMethod] = {
    "p_1": PaymentMethod("p_1", "UPI · demo@oksbi", "upi", expired=False),
    "p_2": PaymentMethod("p_2", "Card · ****4242 (exp 04/25)", "card", expired=True),
    "p_3": PaymentMethod("p_3", "Card · ****8210", "card", expired=False),
}

USERS: dict[str, User] = {
    "u_demo": User("u_demo", "Demo User", ("a_1", "a_2"), ("p_1", "p_2", "p_3")),
}


def _menu(*items: MenuItem) -> dict[str, MenuItem]:
    return {i.item_id: i for i in items}


RESTAURANTS: dict[str, Restaurant] = {
    "r_1": Restaurant(
        "r_1", "Annapurna Tiffins", is_open=True, active=True,
        serviceable_zones=("South", "Central"), min_order_value=99, delivery_fee=29,
        next_open_slot=None,
        menu=_menu(
            MenuItem("i_1", "Veg Thali", 150),
            MenuItem("i_2", "Masala Dosa", 90),
            MenuItem("i_3", "Curd Rice", 80),
            MenuItem("i_4", "Paneer Butter Masala", 180, available=False, substitute_id="i_5"),
            MenuItem("i_5", "Dal Tadka", 140),
        ),
    ),
    "r_2": Restaurant(
        "r_2", "Spice Route", is_open=False, active=True,
        serviceable_zones=("South", "Central"), min_order_value=99, delivery_fee=35,
        next_open_slot="Tomorrow, 12:00 PM",
        menu=_menu(
            MenuItem("i_10", "Chicken Biryani", 220),
            MenuItem("i_11", "Veg Biryani", 180),
        ),
    ),
    "r_3": Restaurant(
        "r_3", "Curry Corner", is_open=False, active=False,  # offline / removed
        serviceable_zones=("South",), min_order_value=99, delivery_fee=29,
        next_open_slot=None,
        menu=_menu(
            MenuItem("i_20", "Butter Chicken", 240),
            MenuItem("i_21", "Naan", 40),
        ),
    ),
    "r_4": Restaurant(
        "r_4", "Green Bowl", is_open=True, active=True,
        serviceable_zones=("South",), min_order_value=149, delivery_fee=39,  # South only
        next_open_slot=None,
        menu=_menu(
            MenuItem("i_30", "Quinoa Salad", 160),
            MenuItem("i_31", "Smoothie Bowl", 150),
        ),
    ),
    "r_5": Restaurant(
        "r_5", "Tandoor House", is_open=True, active=True,
        serviceable_zones=("South", "Central"), min_order_value=99, delivery_fee=29,
        next_open_slot=None,
        menu=_menu(
            MenuItem("i_40", "Paneer Tikka", 200),
            MenuItem("i_41", "Butter Naan", 50),
        ),
    ),
}

# Past orders — each chosen to surface a specific edge case on reorder.
ORDERS: dict[str, OrderRecord] = {
    # Clean happy path — the <=2 tap demo. Weekly usual, most recent.
    "o_100": OrderRecord(
        "o_100", "r_1", "a_1", "p_1",
        (OrderItem("i_1", 2, 150, ("No onion",)), OrderItem("i_2", 1, 90)),
        "2026-06-16", order_count=11, cadence_days=7,
    ),
    # Price changed: i_1 was 140, now 150.
    "o_101": OrderRecord(
        "o_101", "r_1", "a_1", "p_1",
        (OrderItem("i_1", 2, 140), OrderItem("i_3", 1, 80)),
        "2026-06-06", order_count=6, cadence_days=7,
    ),
    # Item unavailable (i_4 -> substitute i_5); removing it then trips MIN_ORDER_NOT_MET.
    "o_102": OrderRecord(
        "o_102", "r_1", "a_1", "p_1",
        (OrderItem("i_4", 1, 180), OrderItem("i_2", 1, 90)),
        "2026-06-10", order_count=3, cadence_days=20,
    ),
    # Restaurant closed now -> schedule for next slot.
    "o_103": OrderRecord(
        "o_103", "r_2", "a_1", "p_1",
        (OrderItem("i_10", 1, 220), OrderItem("i_11", 1, 180)),
        "2026-06-11", order_count=4, cadence_days=7,
    ),
    # Address unserviceable: order used Office (Central); Green Bowl serves South only.
    "o_104": OrderRecord(
        "o_104", "r_4", "a_2", "p_1",
        (OrderItem("i_30", 1, 160), OrderItem("i_31", 1, 150)),
        "2026-06-09", order_count=5, cadence_days=7,
    ),
    # Payment expired: used the expired card p_2.
    "o_105": OrderRecord(
        "o_105", "r_5", "a_1", "p_2",
        (OrderItem("i_40", 1, 200), OrderItem("i_41", 2, 50)),
        "2026-06-08", order_count=2, cadence_days=30,
    ),
    # Restaurant offline / removed from platform.
    "o_106": OrderRecord(
        "o_106", "r_3", "a_1", "p_1",
        (OrderItem("i_20", 1, 240), OrderItem("i_21", 2, 40)),
        "2026-06-05", order_count=7, cadence_days=14,
    ),
}

# Mutable runtime stores (carts in progress, placed orders, captured metrics).
CARTS: dict[str, object] = {}
PLACED_ORDERS: dict[str, dict] = {}
METRICS: list[dict] = []

ITEM_NAMES: dict[str, str] = {
    item_id: item.name
    for r in RESTAURANTS.values()
    for item_id, item in r.menu.items()
}
