"""Plataforma event dos correios."""

from typing import TYPE_CHECKING

from .package_update_event import CorreiosPackageUpdateEvent

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import CorreiosConfigEntry

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- parte da assinatura que o Home Assistant chama
    entry: CorreiosConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Configura o evento da conta."""
    async_add_entities([CorreiosPackageUpdateEvent(entry.runtime_data.coordinator)])
