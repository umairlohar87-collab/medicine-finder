"""Shared request/response helpers for route blueprints."""

from typing import Any, Dict

from flask import request


def wants_json() -> bool:
    """Return True when the caller prefers a JSON response over HTML."""
    if request.is_json:
        return True
    if request.args.get("format", "").lower() == "json":
        return True
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return (
        best == "application/json"
        and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]
    )


def get_payload() -> Dict[str, Any]:
    """Extract request body from JSON or HTML form data."""
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form.to_dict()


def parse_bool(value: Any, default: bool = False) -> bool:
    """Parse common boolean values from JSON or HTML form inputs."""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}
