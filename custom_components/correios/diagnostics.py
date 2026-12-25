"""Diagnósticos dos correios."""

from typing import TYPE_CHECKING

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import (
        CorreiosConfigEntry,
        CorreiosDiagnosticsPackage,
        CorreiosDiagnosticsPayload,
        CorreiosPackage,
    )

TO_REDACT: frozenset[str] = frozenset({CONF_PASSWORD, CONF_USERNAME})


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001 -- parte da assinatura que o Home Assistant chama
    entry: CorreiosConfigEntry,
) -> CorreiosDiagnosticsPayload:
    """
    Retorna os diagnósticos sem o título da entry, que é derivado do usuário.

    Eles também são pedidos quando o setup falhou, e o runtime_data só existe numa
    entry carregada.
    """
    tracked = None
    if entry.state is ConfigEntryState.LOADED:
        tracked = entry.runtime_data.coordinator.data
    return {
        "entry": {
            "version": entry.version,
            "domain": entry.domain,
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": async_redact_data(entry.options, TO_REDACT),
        },
        "packages": None
        if tracked is None
        else [_describe_package(package) for package in tracked.packages.values()],
        "unconfirmed_packages": None
        if tracked is None
        else len(tracked.unconfirmed_codes),
    }


def _describe_package(package: CorreiosPackage) -> CorreiosDiagnosticsPackage:
    """Descreve um pacote sem o código, os lugares nem os textos livres."""
    return {
        "direction": package.direction.value,
        "delivered": package.delivered,
        "delayed": package.delayed,
        "status": package.status,
        "category": package.category,
        "expected_delivery": package.expected_delivery.isoformat()
        if package.expected_delivery
        else None,
        "last_event_at": package.last_event_at.isoformat()
        if package.last_event_at
        else None,
        "event_count": len(package.events),
    }
