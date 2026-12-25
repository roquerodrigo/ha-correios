"""Entidade base dos correios."""

from typing import TYPE_CHECKING

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..const import ATTRIBUTION
from ..coordinators import CorreiosPackagesCoordinator
from ..devices import CorreiosAccountDevice
from ..models import CorreiosTrackedPackages

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import ChildDeviceInfo, DeviceInfo


class CorreiosEntity(CoordinatorEntity[CorreiosPackagesCoordinator]):
    """Entidade base dos Correios."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    @property
    def device_info(self) -> DeviceInfo | ChildDeviceInfo:
        """Retorna o device info da conta que a config entry representa."""
        return CorreiosAccountDevice(self.coordinator.config_entry).info

    @property
    def tracked(self) -> CorreiosTrackedPackages:
        """Retorna os pacotes acompanhados, nenhum antes da primeira atualização."""
        tracked: CorreiosTrackedPackages | None = self.coordinator.data
        return CorreiosTrackedPackages(packages={}) if tracked is None else tracked
