"""Um pacote rastreado pela conta dos Correios."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date, datetime

    from .direction import CorreiosPackageDirection
    from .event import CorreiosPackageEvent


@dataclass(frozen=True, slots=True)
class CorreiosPackage:
    """Última situação conhecida de um pacote e o seu histórico de eventos."""

    tracking_code: str
    direction: CorreiosPackageDirection
    delivered: bool
    delayed: bool
    status: str
    status_detail: str | None
    location: str | None
    category: str | None
    expected_delivery: date | None
    last_event_at: datetime | None
    events: tuple[CorreiosPackageEvent, ...]

    @property
    def unit(self) -> str | None:
        """Retorna a unidade dos Correios onde o pacote está."""
        return self.events[0].unit if self.events else None

    @property
    def destination_unit(self) -> str | None:
        """Retorna a unidade para onde o pacote está sendo transferido."""
        return self.events[0].destination_unit if self.events else None

    @property
    def destination(self) -> str | None:
        """Retorna a cidade para onde o pacote está sendo transferido."""
        return self.events[0].destination if self.events else None
