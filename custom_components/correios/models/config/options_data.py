"""Opções guardadas na config entry."""

from typing import TypedDict


class CorreiosOptionsData(TypedDict, total=False):
    """Opções guardadas na config entry."""

    scan_interval: float
    delivered_retention_days: float
