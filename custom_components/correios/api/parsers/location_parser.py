"""Parser do lugar em que um pacote está."""

from typing import TYPE_CHECKING

from .json_values import read_text

if TYPE_CHECKING:
    from ...models import JsonObject


def parse_location(raw_address: JsonObject) -> str | None:
    """Junta a cidade e a UF como o site as exibe, ex.: ``Valinhos - SP``."""
    parts = (read_text(raw_address.get("cidade")), read_text(raw_address.get("uf")))
    return " - ".join(part.strip() for part in parts if part) or None
