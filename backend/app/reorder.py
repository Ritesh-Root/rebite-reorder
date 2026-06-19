"""Core reorder engine.

`build_cart` snapshots a past order into an editable cart that preserves context (items,
customisations, address, payment). `compute` derives the API view and detects edge cases.
`apply_resolution` returns a new cart with a single fix applied. `place_order` finalises.

Cart state is treated immutably: every mutation returns a new CartState via dataclasses.replace.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field, replace

from . import store
from .errors import BadRequestError, NotFoundError, NotReadyError
from .models import (
    AddressInfo,
    CartItem,
    Confirmation,
    Issue,
    PaymentInfo,
    ReorderCart,
    Resolution,
    RestaurantInfo,
    SubstituteInfo,
)
from .store import ADDRESSES, ITEM_NAMES, ORDERS, PAYMENTS, RESTAURANTS, USERS

BLOCKER = "blocker"
WARNING = "warning"
INFO = "info"

# Accept BOTH the canonical action names (used in tests/docs) and the frontend's vocabulary.
ACTION_ALIASES = {
    "ACCEPT_SUBSTITUTE": "ACCEPT_SUBSTITUTE", "substitute": "ACCEPT_SUBSTITUTE",
    "REMOVE_ITEM": "REMOVE_ITEM", "remove": "REMOVE_ITEM",
    "DROP_UNAVAILABLE": "DROP_UNAVAILABLE", "drop_unavailable": "DROP_UNAVAILABLE",
    "ACKNOWLEDGE_PRICE": "ACKNOWLEDGE_PRICE", "ack": "ACKNOWLEDGE_PRICE",
    "SCHEDULE_LATER": "SCHEDULE_LATER", "schedule": "SCHEDULE_LATER",
    "UPDATE_ADDRESS": "UPDATE_ADDRESS", "change_address": "UPDATE_ADDRESS",
    "UPDATE_PAYMENT": "UPDATE_PAYMENT", "change_payment": "UPDATE_PAYMENT",
    "ADD_ITEMS": "ADD_ITEMS",
    "BUMP_QTY": "BUMP_QTY", "bump_qty": "BUMP_QTY",
}


@dataclass(frozen=True)
class CartItemState:
    original_item_id: str
    item_id: str  # current item (changes after ACCEPT_SUBSTITUTE)
    qty: int
    customizations: tuple[str, ...]
    snapshot_price: int
    removed: bool = False
    substituted: bool = False
    price_acknowledged: bool = False


@dataclass(frozen=True)
class CartState:
    cart_id: str
    user_id: str
    source_order_id: str
    restaurant_id: str
    address_id: str
    payment_id: str
    items: tuple[CartItemState, ...]
    scheduled_slot: str | None = None


# --- Construction ---


def build_cart(user_id: str, source_order_id: str) -> CartState:
    order = ORDERS.get(source_order_id)
    if order is None:
        raise NotFoundError(f"order {source_order_id} not found")
    cart = CartState(
        cart_id=f"c_{uuid.uuid4().hex[:10]}",
        user_id=user_id,
        source_order_id=source_order_id,
        restaurant_id=order.restaurant_id,
        address_id=order.address_id,
        payment_id=order.payment_id,
        items=tuple(
            CartItemState(
                original_item_id=i.item_id,
                item_id=i.item_id,
                qty=i.qty,
                customizations=i.customizations,
                snapshot_price=i.snapshot_price,
            )
            for i in order.items
        ),
    )
    store.CARTS[cart.cart_id] = cart
    return cart


def get_cart(cart_id: str) -> CartState:
    cart = store.CARTS.get(cart_id)
    if cart is None:
        raise NotFoundError(f"cart {cart_id} not found")
    return cart


# --- Derivation + edge-case detection ---


def compute(cart: CartState) -> ReorderCart:
    restaurant = RESTAURANTS[cart.restaurant_id]
    address = ADDRESSES[cart.address_id]
    payment = PAYMENTS[cart.payment_id]
    active = [it for it in cart.items if not it.removed]

    items_dto: list[CartItem] = []
    issues: list[Issue] = []

    # Restaurant-level checks.
    if not restaurant.active:
        issues.append(Issue(
            code="RESTAURANT_OFFLINE", severity=BLOCKER,
            message=f"{restaurant.name} is no longer available on the platform.",
            suggested_action="VIEW_HISTORY",
        ))
    elif not restaurant.is_open and cart.scheduled_slot is None:
        issues.append(Issue(
            code="RESTAURANT_CLOSED", severity=BLOCKER,
            message=f"{restaurant.name} is closed right now.",
            suggested_action="SCHEDULE_LATER",
        ))

    # Address + payment checks.
    address_ok = address.zone in restaurant.serviceable_zones
    if not address_ok:
        issues.append(Issue(
            code="ADDRESS_UNSERVICEABLE", severity=BLOCKER,
            message=f"{restaurant.name} does not deliver to {address.label}.",
            suggested_action="UPDATE_ADDRESS",
        ))
    if payment.expired:
        issues.append(Issue(
            code="PAYMENT_EXPIRED", severity=BLOCKER,
            message=f"Your saved payment ({payment.label}) has expired.",
            suggested_action="UPDATE_PAYMENT",
        ))

    # Item-level checks.
    unavailable_count = 0
    for it in active:
        menu_item = restaurant.menu.get(it.item_id)
        available = menu_item is not None and menu_item.available
        unit_price = menu_item.price if menu_item else it.snapshot_price
        price_changed = (not it.substituted) and unit_price != it.snapshot_price

        substitute = None
        if not available and menu_item and menu_item.substitute_id:
            sub = restaurant.menu[menu_item.substitute_id]
            substitute = SubstituteInfo(item_id=sub.item_id, name=sub.name, unit_price=sub.price)

        items_dto.append(CartItem(
            item_id=it.item_id,
            name=ITEM_NAMES.get(it.item_id, it.item_id),
            qty=it.qty,
            customizations=list(it.customizations),
            unit_price=unit_price,
            original_unit_price=it.snapshot_price,
            available=available,
            price_changed=price_changed,
            substitute=substitute,
        ))

        if not available:
            unavailable_count += 1
            issues.append(Issue(
                code="ITEM_UNAVAILABLE", severity=BLOCKER,
                message=f"{ITEM_NAMES.get(it.item_id, it.item_id)} is currently unavailable.",
                item_id=it.original_item_id,
                suggested_action="ACCEPT_SUBSTITUTE" if substitute else "REMOVE_ITEM",
            ))
        elif price_changed and not it.price_acknowledged:
            issues.append(Issue(
                code="PRICE_CHANGED", severity=WARNING,
                message=(f"{ITEM_NAMES.get(it.item_id, it.item_id)} is now ₹{unit_price} "
                         f"(was ₹{it.snapshot_price})."),
                item_id=it.original_item_id,
                suggested_action="ACKNOWLEDGE_PRICE",
            ))

    if 0 < unavailable_count < len(active):
        issues.append(Issue(
            code="PARTIAL_AVAILABILITY", severity=INFO,
            message=f"{unavailable_count} of {len(active)} items need attention.",
            suggested_action="REVIEW_ITEMS",
        ))

    # Totals (only orderable items contribute).
    orderable = [it for it in active if _is_orderable(it, restaurant)]
    subtotal = sum(restaurant.menu[it.item_id].price * it.qty for it in orderable)
    original_subtotal = sum(it.snapshot_price * it.qty for it in active)
    delivery_fee = restaurant.delivery_fee if subtotal > 0 else 0
    total = subtotal + delivery_fee
    min_order_met = subtotal >= restaurant.min_order_value

    if orderable and not min_order_met:
        issues.append(Issue(
            code="MIN_ORDER_NOT_MET", severity=BLOCKER,
            message=(f"Minimum order is ₹{restaurant.min_order_value}; "
                     f"you're at ₹{subtotal}."),
            suggested_action="ADD_ITEMS",
        ))

    has_blocker = any(i.severity == BLOCKER for i in issues)
    ready_to_place = bool(orderable) and not has_blocker

    user = USERS[cart.user_id]
    saved_addresses = [
        AddressInfo(id=ad.id, label=ad.label, line=ad.line,
                    serviceable=ad.zone in restaurant.serviceable_zones)
        for ad in (ADDRESSES[aid] for aid in user.address_ids)
    ]
    saved_payments = [
        PaymentInfo(id=pm.id, label=pm.label, type=pm.type, expired=pm.expired)
        for pm in (PAYMENTS[pid] for pid in user.payment_ids)
    ]

    return ReorderCart(
        cart_id=cart.cart_id,
        source_order_id=cart.source_order_id,
        restaurant=RestaurantInfo(
            id=restaurant.id, name=restaurant.name, is_open=restaurant.is_open,
            next_open_slot=restaurant.next_open_slot, serviceable=address_ok,
        ),
        items=items_dto,
        delivery_address=AddressInfo(
            id=address.id, label=address.label, line=address.line, serviceable=address_ok,
        ),
        payment_method=PaymentInfo(
            id=payment.id, label=payment.label, type=payment.type, expired=payment.expired,
        ),
        subtotal=subtotal,
        original_subtotal=original_subtotal,
        delivery_fee=delivery_fee,
        total=total,
        min_order_value=restaurant.min_order_value,
        min_order_met=min_order_met,
        issues=issues,
        ready_to_place=ready_to_place,
        saved_addresses=saved_addresses,
        saved_payments=saved_payments,
    )


def _is_orderable(it: CartItemState, restaurant) -> bool:
    menu_item = restaurant.menu.get(it.item_id)
    return menu_item is not None and menu_item.available


# --- Resolution ---


def apply_resolution(cart: CartState, res: Resolution) -> CartState:
    restaurant = RESTAURANTS[cart.restaurant_id]
    items = list(cart.items)
    address_id, payment_id, scheduled = cart.address_id, cart.payment_id, cart.scheduled_slot

    def replace_item(target: str, **changes) -> list[CartItemState]:
        if not any(it.original_item_id == target for it in items):
            raise BadRequestError(f"item {target} not in cart")
        return [replace(it, **changes) if it.original_item_id == target else it for it in items]

    action = ACTION_ALIASES.get(res.action, res.action)
    if action == "ACCEPT_SUBSTITUTE":
        target = _require(res.item_id, "item_id")
        current = next(it for it in items if it.original_item_id == target)
        menu_item = restaurant.menu.get(current.item_id)
        if menu_item is None or not menu_item.substitute_id:
            raise BadRequestError("no substitute available for this item")
        sub = restaurant.menu[menu_item.substitute_id]
        items = replace_item(target, item_id=sub.item_id, substituted=True, snapshot_price=sub.price)
    elif action == "REMOVE_ITEM":
        items = replace_item(_require(res.item_id, "item_id"), removed=True)
    elif action == "DROP_UNAVAILABLE":
        items = [
            replace(it, removed=True) if (not it.removed and not _is_orderable(it, restaurant)) else it
            for it in items
        ]
    elif action == "ACKNOWLEDGE_PRICE":
        items = replace_item(_require(res.item_id, "item_id"), price_acknowledged=True)
    elif action == "SCHEDULE_LATER":
        scheduled = res.value or restaurant.next_open_slot
        if scheduled is None:
            raise BadRequestError("no slot available to schedule")
    elif action == "UPDATE_ADDRESS":
        address_id = _require_choice(res.value, USERS[cart.user_id].address_ids, "address")
    elif action == "UPDATE_PAYMENT":
        payment_id = _require_choice(res.value, USERS[cart.user_id].payment_ids, "payment")
    elif action == "ADD_ITEMS":
        add_id = _require(res.value, "value")
        add = restaurant.menu.get(add_id)
        if add is None or not add.available:
            raise BadRequestError(f"item {add_id} cannot be added")
        items = items + [CartItemState(add.item_id, add.item_id, 1, (), add.price)]
    elif action == "BUMP_QTY":
        if res.item_id:
            idxs = [k for k, it in enumerate(items) if it.original_item_id == res.item_id]
        else:
            idxs = [k for k, it in enumerate(items)
                    if not it.removed and _is_orderable(it, restaurant)]
        if not idxs:
            raise BadRequestError("no item available to increase quantity")
        k = idxs[0]
        items[k] = replace(items[k], qty=items[k].qty + 1)
    else:
        raise BadRequestError(f"unknown action {res.action}")

    new_cart = replace(cart, items=tuple(items), address_id=address_id,
                       payment_id=payment_id, scheduled_slot=scheduled)
    store.CARTS[new_cart.cart_id] = new_cart
    return new_cart


def apply_resolutions(cart: CartState, resolutions: list[Resolution]) -> CartState:
    for res in resolutions:
        cart = apply_resolution(cart, res)
    return cart


def _require(value: str | None, field_name: str) -> str:
    if not value:
        raise BadRequestError(f"{field_name} is required for this action")
    return value


def _require_choice(value: str | None, allowed: tuple[str, ...], label: str) -> str:
    value = _require(value, f"{label}_id")
    if value not in allowed:
        raise BadRequestError(f"{label} {value} is not available for this user")
    return value


# --- Placement ---


def place_order(cart: CartState) -> Confirmation:
    view = compute(cart)
    if not view.ready_to_place:
        raise NotReadyError("cart has unresolved blocker issues")
    order_id = f"o_{uuid.uuid4().hex[:6]}"
    scheduled = cart.scheduled_slot is not None
    store.PLACED_ORDERS[order_id] = {
        "cart_id": cart.cart_id, "source_order_id": cart.source_order_id,
        "total": view.total, "scheduled_for": cart.scheduled_slot,
    }
    store.CARTS.pop(cart.cart_id, None)
    return Confirmation(
        order_id=order_id,
        status="scheduled" if scheduled else "confirmed",
        eta_minutes=None if scheduled else 35,
        scheduled_for=cart.scheduled_slot,
        total=view.total,
    )
