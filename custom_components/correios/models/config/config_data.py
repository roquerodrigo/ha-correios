"""Credenciais guardadas na config entry."""

from typing import TypedDict


class CorreiosConfigData(TypedDict):
    """Credenciais guardadas na config entry."""

    username: str
    password: str
