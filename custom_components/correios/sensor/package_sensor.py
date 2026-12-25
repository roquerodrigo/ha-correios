"""Sensor que expõe o status mais recente de um único pacote."""

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity

from ..entities import CorreiosPackageEntity

if TYPE_CHECKING:
    from ..models import CorreiosPackageEvent

type PackageAttribute = str | bool | list[dict[str, str | None]] | None

MAX_STATE_LENGTH = 255


def _event_attributes(event: CorreiosPackageEvent) -> dict[str, str | None]:
    return {
        "description": event.description,
        "detail": event.detail,
        "occurred_at": event.occurred_at.isoformat() if event.occurred_at else None,
        "unit": event.unit,
        "location": event.location,
        "destination_unit": event.destination_unit,
        "destination": event.destination,
    }


class CorreiosPackageSensor(CorreiosPackageEntity, SensorEntity):
    """Status de rastreamento mais recente de um pacote, no subdispositivo dele."""

    _attr_name = None
    _attr_icon = "mdi:package-variant-closed"
    _attr_translation_key = "package"
    _unrecorded_attributes = frozenset({"events"})

    @property
    def native_value(self) -> str | None:
        """Retorna o status mais recente informado para o pacote."""
        package = self.package
        return package.status[:MAX_STATE_LENGTH] if package is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, PackageAttribute]:
        """Expõe os detalhes e o histórico de eventos do pacote."""
        package = self.package
        if package is None:
            return {}
        return {
            "tracking_code": package.tracking_code,
            "direction": package.direction.value,
            "delivered": package.delivered,
            "delayed": package.delayed,
            "detail": package.status_detail,
            "unit": package.unit,
            "location": package.location,
            "destination_unit": package.destination_unit,
            "destination": package.destination,
            "category": package.category,
            "expected_delivery": package.expected_delivery.isoformat()
            if package.expected_delivery
            else None,
            "last_event_at": package.last_event_at.isoformat()
            if package.last_event_at
            else None,
            "events": [_event_attributes(event) for event in package.events],
        }
