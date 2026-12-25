"""Um único evento de rastreamento no histórico de um pacote."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime


@dataclass(frozen=True, slots=True)
class CorreiosPackageEvent:
    """Uma etapa do trajeto percorrido por um pacote."""

    description: str
    detail: str | None
    occurred_at: datetime | None
    unit: str | None
    location: str | None
    destination_unit: str | None
    destination: str | None
