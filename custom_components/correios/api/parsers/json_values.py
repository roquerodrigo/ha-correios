"""Leitura de valores de um payload cujos tipos o site não garante."""

from collections.abc import Mapping
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...models import JsonObject, JsonValue


def read_text(value: JsonValue) -> str | None:
    """Retorna o texto, ou ``None`` quando ele falta, está vazio ou tem outro tipo."""
    return value if isinstance(value, str) and value.strip() else None


def read_object(value: JsonValue) -> JsonObject:
    """Retorna o objeto, vazio quando ele falta ou tem outro tipo."""
    return value if isinstance(value, Mapping) else {}


def read_objects(value: JsonValue) -> list[JsonObject]:
    """Retorna os objetos de uma lista, sem os itens de outro tipo."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, Mapping)]
