"""Evento que anuncia as mudanças dos pacotes."""

from homeassistant.components.event import EventEntity
from homeassistant.core import callback

from ..entities import CorreiosEntity
from ..models import CorreiosPackageChangeType


class CorreiosPackageUpdateEvent(CorreiosEntity, EventEntity):
    """Dispara sempre que um pacote aparece, se movimenta ou é entregue."""

    _attr_icon = "mdi:package-variant"
    _attr_translation_key = "package_update"
    _attr_event_types = [change_type.value for change_type in CorreiosPackageChangeType]  # noqa: RUF012 -- o Home Assistant declara o atributo como list

    @property
    def unique_id(self) -> str:
        """Retorna um unique id derivado do id da config entry."""
        return f"{self.coordinator.config_entry.entry_id}_package_update"

    @callback
    def _handle_coordinator_update(self) -> None:
        """
        Anuncia todas as mudanças detectadas pela última atualização.

        O estado é gravado uma vez por mudança porque uma entidade de evento só
        guarda o último evento recebido, e uma atualização pode movimentar
        vários pacotes. O estado atual vai antes: depois de uma queda, o evento sairia
        direto de ``unavailable``, transição que as automações ignoram.
        """
        super()._handle_coordinator_update()
        for change in self.coordinator.latest_changes:
            package = change.package
            self._trigger_event(
                change.change_type.value,
                {
                    "tracking_code": package.tracking_code,
                    "direction": package.direction.value,
                    "status": package.status,
                    "detail": package.status_detail,
                    "unit": package.unit,
                    "location": package.location,
                    "destination_unit": package.destination_unit,
                    "destination": package.destination,
                    "expected_delivery": package.expected_delivery.isoformat()
                    if package.expected_delivery
                    else None,
                },
            )
            self.async_write_ha_state()
