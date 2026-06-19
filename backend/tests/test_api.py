"""API tests: happy path + every edge case + error handling."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
HDR = {"X-User-Id": "u_demo"}


def _reorder(order_id: str) -> dict:
    r = client.post("/api/reorder", json={"source_order_id": order_id}, headers=HDR)
    assert r.status_code == 200, r.text
    return r.json()


def _resolve(cart_id: str, resolutions: list[dict]) -> dict:
    r = client.post("/api/reorder/resolve", json={"cart_id": cart_id, "resolutions": resolutions})
    assert r.status_code == 200, r.text
    return r.json()


def _codes(cart: dict) -> set[str]:
    return {i["code"] for i in cart["issues"]}


# --- Basics ---


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_history_lists_usuals_first():
    orders = client.get("/api/orders/history", headers=HDR).json()["orders"]
    assert len(orders) == 7
    assert orders[0]["is_weekly_usual"] is True
    assert orders[0]["order_id"] == "o_100"  # most-recent usual on top
    # all usuals precede all non-usuals
    flags = [o["is_weekly_usual"] for o in orders]
    assert flags == sorted(flags, reverse=True)


def test_order_detail():
    d = client.get("/api/orders/o_100").json()
    assert d["restaurant_name"] == "Annapurna Tiffins"
    assert d["items"][0]["customizations"] == ["No onion"]


def test_order_detail_404():
    assert client.get("/api/orders/nope").status_code == 404


# --- Happy path: <=2 taps, context preserved, no issues ---


def test_happy_path_reorder_and_place():
    cart = _reorder("o_100")
    assert cart["issues"] == []
    assert cart["ready_to_place"] is True
    assert cart["subtotal"] == 390  # 2*150 + 90
    assert cart["total"] == 419  # + 29 delivery
    # context preserved from the original order
    assert cart["delivery_address"]["label"] == "Home"
    assert cart["payment_method"]["type"] == "upi"
    assert cart["items"][0]["customizations"] == ["No onion"]

    r = client.post("/api/orders/place", json={"cart_id": cart["cart_id"]})
    assert r.status_code == 200
    conf = r.json()
    assert conf["status"] == "confirmed"
    assert conf["eta_minutes"] == 35
    assert conf["total"] == 419


# --- Edge case: price changed ---


def test_price_changed_warning_then_acknowledge():
    cart = _reorder("o_101")
    assert "PRICE_CHANGED" in _codes(cart)
    assert cart["ready_to_place"] is True  # warning does not block
    item = next(i for i in cart["items"] if i["item_id"] == "i_1")
    assert item["price_changed"] is True
    assert item["unit_price"] == 150 and item["original_unit_price"] == 140

    resolved = _resolve(cart["cart_id"], [
        {"code": "PRICE_CHANGED", "action": "ACKNOWLEDGE_PRICE", "item_id": "i_1"}])
    assert "PRICE_CHANGED" not in _codes(resolved)


# --- Edge case: item unavailable -> substitute, and -> remove -> min not met -> add ---


def test_item_unavailable_accept_substitute():
    cart = _reorder("o_102")
    assert "ITEM_UNAVAILABLE" in _codes(cart)
    assert "PARTIAL_AVAILABILITY" in _codes(cart)
    assert cart["ready_to_place"] is False

    resolved = _resolve(cart["cart_id"], [
        {"code": "ITEM_UNAVAILABLE", "action": "ACCEPT_SUBSTITUTE", "item_id": "i_4"}])
    assert _codes(resolved) == set()
    assert resolved["ready_to_place"] is True


def test_item_unavailable_remove_triggers_min_then_add():
    cart = _reorder("o_102")
    removed = _resolve(cart["cart_id"], [
        {"code": "ITEM_UNAVAILABLE", "action": "REMOVE_ITEM", "item_id": "i_4"}])
    assert "MIN_ORDER_NOT_MET" in _codes(removed)
    assert removed["ready_to_place"] is False

    added = _resolve(cart["cart_id"], [
        {"code": "MIN_ORDER_NOT_MET", "action": "ADD_ITEMS", "value": "i_3"}])
    assert added["min_order_met"] is True
    assert added["ready_to_place"] is True


# --- Edge case: restaurant closed -> schedule ---


def test_restaurant_closed_schedule_then_place_scheduled():
    cart = _reorder("o_103")
    assert "RESTAURANT_CLOSED" in _codes(cart)
    assert cart["ready_to_place"] is False

    scheduled = _resolve(cart["cart_id"], [
        {"code": "RESTAURANT_CLOSED", "action": "SCHEDULE_LATER"}])
    assert scheduled["ready_to_place"] is True

    conf = client.post("/api/orders/place", json={"cart_id": cart["cart_id"]}).json()
    assert conf["status"] == "scheduled"
    assert conf["scheduled_for"] == "Tomorrow, 12:00 PM"
    assert conf["eta_minutes"] is None


# --- Edge case: address unserviceable -> update address ---


def test_address_unserviceable_update():
    cart = _reorder("o_104")
    assert "ADDRESS_UNSERVICEABLE" in _codes(cart)
    assert cart["ready_to_place"] is False

    fixed = _resolve(cart["cart_id"], [
        {"code": "ADDRESS_UNSERVICEABLE", "action": "UPDATE_ADDRESS", "value": "a_1"}])
    assert fixed["delivery_address"]["serviceable"] is True
    assert fixed["ready_to_place"] is True


# --- Edge case: payment expired -> update payment ---


def test_payment_expired_update():
    cart = _reorder("o_105")
    assert "PAYMENT_EXPIRED" in _codes(cart)
    assert cart["ready_to_place"] is False

    fixed = _resolve(cart["cart_id"], [
        {"code": "PAYMENT_EXPIRED", "action": "UPDATE_PAYMENT", "value": "p_1"}])
    assert fixed["payment_method"]["expired"] is False
    assert fixed["ready_to_place"] is True


# --- Edge case: restaurant offline -> no fix, cannot place ---


def test_restaurant_offline_cannot_place():
    cart = _reorder("o_106")
    assert "RESTAURANT_OFFLINE" in _codes(cart)
    assert cart["ready_to_place"] is False
    r = client.post("/api/orders/place", json={"cart_id": cart["cart_id"]})
    assert r.status_code == 409


# --- Error handling ---


def test_reorder_unknown_order_404():
    r = client.post("/api/reorder", json={"source_order_id": "nope"}, headers=HDR)
    assert r.status_code == 404


def test_resolve_unknown_cart_404():
    r = client.post("/api/reorder/resolve", json={"cart_id": "nope", "resolutions": []})
    assert r.status_code == 404


def test_update_address_invalid_choice_400():
    cart = _reorder("o_104")
    r = client.post("/api/reorder/resolve", json={
        "cart_id": cart["cart_id"],
        "resolutions": [{"code": "ADDRESS_UNSERVICEABLE", "action": "UPDATE_ADDRESS", "value": "a_99"}]})
    assert r.status_code == 400


def test_metrics_session():
    r = client.post("/api/metrics/session", json={
        "session_id": "s_1", "taps": 2, "duration_ms": 4200,
        "completed": True, "edge_cases": []})
    assert r.json() == {"ok": True}


def test_unknown_user_404():
    r = client.get("/api/orders/history", headers={"X-User-Id": "ghost"})
    assert r.status_code == 404


# --- Frontend contract compatibility ---


def test_items_preview_is_list_of_objects():
    orders = client.get("/api/orders/history", headers=HDR).json()["orders"]
    preview = orders[0]["items_preview"]
    assert isinstance(preview, list)
    assert "name" in preview[0] and "emoji" in preview[0]


def test_cart_exposes_saved_options():
    cart = _reorder("o_104")
    assert len(cart["saved_addresses"]) == 2
    assert len(cart["saved_payments"]) == 3
    # the alternative Home address is serviceable for a South-only restaurant
    home = next(a for a in cart["saved_addresses"] if a["id"] == "a_1")
    assert home["serviceable"] is True


def test_frontend_action_vocab_substitute():
    cart = _reorder("o_102")
    resolved = _resolve(cart["cart_id"], [
        {"code": "ITEM_UNAVAILABLE", "action": "substitute", "item_id": "i_4"}])
    assert _codes(resolved) == set()
    assert resolved["ready_to_place"] is True


def test_frontend_drop_unavailable_then_bump_qty():
    cart = _reorder("o_102")
    dropped = _resolve(cart["cart_id"], [
        {"code": "PARTIAL_AVAILABILITY", "action": "drop_unavailable"}])
    assert "ITEM_UNAVAILABLE" not in _codes(dropped)
    assert "MIN_ORDER_NOT_MET" in _codes(dropped)
    bumped = _resolve(cart["cart_id"], [
        {"code": "MIN_ORDER_NOT_MET", "action": "bump_qty"}])
    assert bumped["min_order_met"] is True
    assert bumped["ready_to_place"] is True


def test_frontend_vocab_schedule_change_address_payment():
    closed = _reorder("o_103")
    sched = _resolve(closed["cart_id"], [
        {"code": "RESTAURANT_CLOSED", "action": "schedule", "value": "Tomorrow, 12:00 PM"}])
    assert sched["ready_to_place"] is True

    addr = _reorder("o_104")
    fixed_addr = _resolve(addr["cart_id"], [
        {"code": "ADDRESS_UNSERVICEABLE", "action": "change_address", "value": "a_1"}])
    assert fixed_addr["ready_to_place"] is True

    pay = _reorder("o_105")
    fixed_pay = _resolve(pay["cart_id"], [
        {"code": "PAYMENT_EXPIRED", "action": "change_payment", "value": "p_1"}])
    assert fixed_pay["ready_to_place"] is True


def test_order_detail_extends_summary():
    d = client.get("/api/orders/o_100").json()
    assert d["is_weekly_usual"] is True          # OrderSummary field
    assert d["items"][0]["customizations"] == ["No onion"]  # CartItem field
    assert "available" in d["items"][0]
