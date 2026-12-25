"""Sensor que conta os pacotes a caminho do titular da conta."""

from homeassistant.components.sensor import SensorEntity, SensorStateClass

from ..entities import CorreiosEntity
from ..models import CorreiosPackageDirection


class CorreiosPackagesInTransitSensor(CorreiosEntity, SensorEntity):
    """Quantidade de pacotes endereçados ao titular da conta ainda não entregues."""

    _attr_icon = "mdi:truck-delivery"
    _attr_translation_key = "packages_in_transit"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _direction = CorreiosPackageDirection.RECEIVED

    @property
    def unique_id(self) -> str:
        """Retorna um unique id derivado do id da config entry."""
        return f"{self.coordinator.config_entry.entry_id}_{self._attr_translation_key}"

    @property
    def tracking_codes(self) -> list[str]:
        """Retorna os códigos de rastreamento dos pacotes contados."""
        return [
            package.tracking_code
            for package in self.tracked.packages.values()
            if package.direction is self._direction and not package.delivered
        ]

    @property
    def native_value(self) -> int | None:
        """
        Retorna quantos pacotes estão a caminho.

        Enquanto houver pacotes sem confirmação do site a contagem é desconhecida:
        contar só os listados mostraria 0 depois de uma listagem vazia.
        """
        if self.tracked.unconfirmed_codes:
            return None
        return len(self.tracking_codes)

    @property
    def extra_state_attributes(self) -> dict[str, list[str]]:
        """Expõe quais pacotes compõem a contagem."""
        return {"tracking_codes": self.tracking_codes}
