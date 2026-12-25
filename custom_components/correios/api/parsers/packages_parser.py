"""Parser dos pacotes de uma listagem."""

from datetime import date, datetime
from typing import TYPE_CHECKING

from ...const import LOGGER
from ...models import CorreiosPackage
from .event_parser import parse_event
from .json_values import read_object, read_objects, read_text
from .location_parser import parse_location
from .sections import DIRECTION_BY_SECTION
from .timestamp_parser import parse_timestamp

if TYPE_CHECKING:
    from ...models import CorreiosPackageDirection, CorreiosPackages, JsonObject

_DELIVERED_BY_GROUP: dict[str, bool] = {"transito": False, "entregue": True}


def parse_packages(payload: JsonObject) -> CorreiosPackages:
    """Monta todos os pacotes do payload, por código de rastreamento."""
    packages: CorreiosPackages = {}
    for section, direction in DIRECTION_BY_SECTION.items():
        groups = read_object(payload.get(section))
        for group, delivered in _DELIVERED_BY_GROUP.items():
            for raw_package in read_objects(groups.get(group)):
                tracking_code = _parse_tracking_code(raw_package)
                if tracking_code is None:
                    LOGGER.debug("Skipped a package without a tracking code")
                    continue
                packages[tracking_code] = _parse_package(
                    raw_package, tracking_code, direction, delivered=delivered
                )
    return packages


def _parse_package(
    raw_package: JsonObject,
    tracking_code: str,
    direction: CorreiosPackageDirection,
    *,
    delivered: bool,
) -> CorreiosPackage:
    tracked_object = read_object(raw_package.get("objeto"))
    postal_type = read_object(tracked_object.get("tipoPostal"))
    return CorreiosPackage(
        tracking_code=tracking_code,
        direction=direction,
        delivered=delivered,
        delayed=tracked_object.get("atrasado") is True,
        status=read_text(raw_package.get("descricao")) or "",
        status_detail=read_text(raw_package.get("detalhe")),
        location=parse_location(raw_package),
        category=read_text(postal_type.get("categoria")),
        expected_delivery=_parse_expected_delivery(raw_package),
        last_event_at=parse_timestamp(raw_package.get("data_evento")),
        events=tuple(
            parse_event(raw_event)
            for raw_event in read_objects(tracked_object.get("eventos"))
        ),
    )


def _parse_tracking_code(raw_package: JsonObject) -> str | None:
    """Desfaz o agrupamento de dígitos que o site aplica para exibição."""
    displayed_code = read_text(raw_package.get("cod_objeto"))
    return "".join(displayed_code.split()).upper() if displayed_code else None


def _parse_expected_delivery(raw_package: JsonObject) -> date | None:
    value = read_text(raw_package.get("data_prevista")) or ""
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date()  # noqa: DTZ007 -- uma data de calendário não tem fuso horário
    except ValueError:
        return None
