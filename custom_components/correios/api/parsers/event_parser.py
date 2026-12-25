"""Parser de um evento de rastreamento."""

from typing import TYPE_CHECKING

from ...models import CorreiosPackageEvent
from .json_values import read_object, read_text
from .location_parser import parse_location
from .timestamp_parser import parse_timestamp

if TYPE_CHECKING:
    from ...models import JsonObject


def parse_event(raw_event: JsonObject) -> CorreiosPackageEvent:
    """Monta um evento do histórico de um pacote."""
    unit = read_object(raw_event.get("unidade"))
    destination = read_object(raw_event.get("unidadeDestino"))
    return CorreiosPackageEvent(
        description=read_text(raw_event.get("descricao")) or "",
        detail=read_text(raw_event.get("detalhe")),
        occurred_at=parse_timestamp(raw_event.get("dtHrCriado")),
        unit=_parse_unit_name(unit),
        location=parse_location(read_object(unit.get("endereco"))),
        destination_unit=_parse_unit_name(destination),
        destination=parse_location(read_object(destination.get("endereco"))),
    )


def _parse_unit_name(raw_unit: JsonObject) -> str | None:
    """Monta o nome da unidade como o site o exibe, ex.: ``País, CHINA``."""
    parts = (read_text(raw_unit.get("tipo")), read_text(raw_unit.get("nome")))
    return ", ".join(part.strip() for part in parts if part) or None
