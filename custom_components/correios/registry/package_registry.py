"""Subdispositivos e sensores dos pacotes nos registros do Home Assistant."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from ..const import DOMAIN
from ..entities import package_entity_unique_id

if TYPE_CHECKING:
    from collections.abc import Iterator
    from collections.abc import Set as AbstractSet

    from homeassistant.core import HomeAssistant

    from ..models import CorreiosConfigEntry


class CorreiosPackageRegistry:
    """
    Pacotes que o Home Assistant já tem registrados para uma conta.

    Excluir o subdispositivo também exclui os sensores dele. Os sensores sem
    subdispositivo são de versões anteriores, que os criavam no dispositivo da
    conta. O pacote de um sensor é o trecho do unique id que segue o prefixo, até
    o próximo ``_``, porque um código de rastreamento não tem ``_``.
    """

    def __init__(self, hass: HomeAssistant, entry: CorreiosConfigEntry) -> None:
        """Inicializa com a config entry cujos pacotes são conferidos."""
        self._entry_id = entry.entry_id
        self._devices = dr.async_get(hass)
        self._entities = er.async_get(hass)

    @property
    def tracking_codes(self) -> frozenset[str]:
        """Retorna o código de todo pacote com subdispositivo ou sensor."""
        return frozenset(code for _, code in self._package_devices()) | frozenset(
            code for _, code in self._package_sensors()
        )

    def remove_untracked(self, tracked_codes: AbstractSet[str]) -> None:
        """Remove tudo o que pertence a pacotes fora de ``tracked_codes``."""
        for device_id, tracking_code in list(self._package_devices()):
            if tracking_code not in tracked_codes:
                self._devices.async_remove_device(device_id)
        for entity_id, tracking_code in list(self._package_sensors()):
            if tracking_code not in tracked_codes:
                self._entities.async_remove(entity_id)

    def _package_devices(self) -> Iterator[tuple[str, str]]:
        for device in dr.async_child_entries_for_config_entry(
            self._devices, self._entry_id
        ):
            for domain, tracking_code in device.identifiers:
                if domain == DOMAIN:
                    yield device.id, tracking_code

    def _package_sensors(self) -> Iterator[tuple[str, str]]:
        prefix = package_entity_unique_id(self._entry_id, "")
        for entity in er.async_entries_for_config_entry(self._entities, self._entry_id):
            if entity.domain == Platform.SENSOR and entity.unique_id.startswith(prefix):
                tracking_code = entity.unique_id.removeprefix(prefix).partition("_")[0]
                yield entity.entity_id, tracking_code.upper()
