"""FastAPI app exposing the reorder API contract.

NOTE ON AUTH: this demo identifies the user via the `X-User-Id` header and trusts it.
That is fine for a hackathon demo but is NOT real authentication — there is no token
verification. Do not deploy this as-is to a public, multi-tenant environment.
"""
from __future__ import annotations

from fastapi import FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import orders as orders_svc
from . import reorder as reorder_svc
from . import store
from .errors import BadRequestError, NotFoundError, NotReadyError
from .models import (
    Confirmation,
    OrderDetail,
    OrderHistoryResponse,
    PlaceRequest,
    ReorderCart,
    ReorderRequest,
    ResolveRequest,
    SessionMetric,
)
from .store import USERS

app = FastAPI(title="FlowPilot Reorder API", version="1.0.0")

# Demo CORS: open for local frontend development. Tighten allow_origins for any real deploy.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _user_id(x_user_id: str | None) -> str:
    uid = x_user_id or "u_demo"
    if uid not in USERS:
        raise NotFoundError(f"user {uid} not found")
    return uid


# --- Exception handlers map domain errors to status codes ---


@app.exception_handler(NotFoundError)
async def _not_found(_: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"error": str(exc)})


@app.exception_handler(BadRequestError)
async def _bad_request(_: Request, exc: BadRequestError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"error": str(exc)})


@app.exception_handler(NotReadyError)
async def _not_ready(_: Request, exc: NotReadyError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"error": str(exc)})


# --- Routes ---


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/orders/history", response_model=OrderHistoryResponse)
def order_history(x_user_id: str | None = Header(default=None)) -> OrderHistoryResponse:
    uid = _user_id(x_user_id)
    return OrderHistoryResponse(orders=orders_svc.list_history(uid))


@app.get("/api/orders/{order_id}", response_model=OrderDetail)
def order_detail(order_id: str) -> OrderDetail:
    return orders_svc.get_order_detail(order_id)


@app.post("/api/reorder", response_model=ReorderCart)
def reorder(body: ReorderRequest, x_user_id: str | None = Header(default=None)) -> ReorderCart:
    uid = _user_id(x_user_id)
    cart = reorder_svc.build_cart(uid, body.source_order_id)
    return reorder_svc.compute(cart)


@app.post("/api/reorder/resolve", response_model=ReorderCart)
def resolve(body: ResolveRequest) -> ReorderCart:
    cart = reorder_svc.get_cart(body.cart_id)
    cart = reorder_svc.apply_resolutions(cart, body.resolutions)
    return reorder_svc.compute(cart)


@app.post("/api/orders/place", response_model=Confirmation)
def place(body: PlaceRequest) -> Confirmation:
    cart = reorder_svc.get_cart(body.cart_id)
    return reorder_svc.place_order(cart)


@app.post("/api/metrics/session")
def metrics(body: SessionMetric) -> dict[str, bool]:
    store.METRICS.append(body.model_dump())
    return {"ok": True}
