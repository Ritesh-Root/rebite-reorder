"""Domain errors, mapped to HTTP status codes in main.py."""
from __future__ import annotations


class NotFoundError(Exception):
    """Requested resource does not exist (-> 404)."""


class BadRequestError(Exception):
    """Invalid input or resolution (-> 400)."""


class NotReadyError(Exception):
    """Cart still has unresolved blocker issues (-> 409)."""
