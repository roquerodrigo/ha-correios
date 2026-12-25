"""Dados de execução guardados na config entry."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from ..coordinators import CorreiosPackagesCoordinator


@dataclass(frozen=True, slots=True)
class CorreiosData:
    """O que uma entry carregada dos Correios guarda."""

    coordinator: CorreiosPackagesCoordinator
    account_device_id: str


type CorreiosConfigEntry = ConfigEntry[CorreiosData]
