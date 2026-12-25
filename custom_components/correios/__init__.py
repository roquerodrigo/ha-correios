"""Integração dos Correios para o Home Assistant."""

from datetime import timedelta
from typing import TYPE_CHECKING, cast

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_SCAN_INTERVAL, Platform
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.loader import async_get_loaded_integration

from .api import CorreiosApiClient
from .card import CorreiosCardRegistration
from .const import (
    CONF_DELIVERED_RETENTION_DAYS,
    DEFAULT_DELIVERED_RETENTION_DAYS,
    DEFAULT_SCAN_INTERVAL_SECONDS,
    DOMAIN,
)
from .coordinators import CorreiosPackagesCoordinator
from .devices import CorreiosAccountDevice, CorreiosPackageDevice
from .models import CorreiosData

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.device_registry import AnyDeviceEntry

    from .models import CorreiosConfigData, CorreiosConfigEntry, CorreiosOptionsData

PLATFORMS: tuple[Platform, ...] = (Platform.EVENT, Platform.SENSOR)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CorreiosConfigEntry,
) -> bool:
    """Configura os Correios a partir de uma config entry."""
    config = cast("CorreiosConfigData", entry.data)
    options = cast("CorreiosOptionsData", entry.options)
    coordinator = CorreiosPackagesCoordinator(
        hass=hass,
        config_entry=entry,
        client=CorreiosApiClient(
            username=config["username"],
            password=config["password"],
            session=async_create_clientsession(hass),
        ),
        scan_interval=timedelta(
            seconds=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SECONDS)
        ),
        delivered_retention=timedelta(
            days=options.get(
                CONF_DELIVERED_RETENTION_DAYS, DEFAULT_DELIVERED_RETENTION_DAYS
            )
        ),
    )
    await coordinator.async_config_entry_first_refresh()

    integration = async_get_loaded_integration(hass, entry.domain)
    await CorreiosCardRegistration(hass).async_register(str(integration.version))

    entry.runtime_data = CorreiosData(
        coordinator=coordinator,
        account_device_id=CorreiosAccountDevice(entry).register(hass),
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: CorreiosConfigEntry,
) -> bool:
    """Descarrega uma config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant,
    entry: CorreiosConfigEntry,  # noqa: ARG001 -- parte da assinatura que o Home Assistant chama
) -> None:
    """Desfaz o registro do card quando a última entry é removida."""
    if hass.config_entries.async_entries(DOMAIN):
        return
    await CorreiosCardRegistration(hass).async_remove()


async def async_reload_entry(
    hass: HomeAssistant,
    entry: CorreiosConfigEntry,
) -> None:
    """Recarrega a config entry."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_remove_config_entry_device(
    hass: HomeAssistant,  # noqa: ARG001 -- parte da assinatura que o Home Assistant chama
    entry: CorreiosConfigEntry,
    device_entry: AnyDeviceEntry,
) -> bool:
    """
    Permite excluir dispositivos que esta entry não fornece mais.

    O Home Assistant esconde o botão "excluir dispositivo" a menos que a
    integração implemente este hook. O dispositivo da conta e os dos pacotes
    ainda rastreados são recusados porque continuam em uso; qualquer outra
    sobra pode ser excluída.
    """
    tracked_codes = (
        entry.runtime_data.coordinator.data
        if entry.state is ConfigEntryState.LOADED
        else {}
    )
    provided_identifiers = {CorreiosAccountDevice(entry).identifier} | {
        CorreiosPackageDevice.identifier_for(tracking_code)
        for tracking_code in tracked_codes
    }
    return not device_entry.identifiers & provided_identifiers
