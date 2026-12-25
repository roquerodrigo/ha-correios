"""Recurso de dashboard do Lovelace."""

from typing import TypedDict


class CorreiosDashboardResource(TypedDict):
    """Recurso de dashboard como a coleção de recursos do Lovelace o armazena."""

    id: str
    url: str
