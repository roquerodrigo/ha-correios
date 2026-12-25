"""Um pacote no arquivo de diagnóstico."""

from typing import TypedDict


class CorreiosDiagnosticsPackage(TypedDict):
    """Um pacote no arquivo de diagnóstico, sem o que identifica a encomenda."""

    direction: str
    delivered: bool
    delayed: bool
    status: str
    category: str | None
    expected_delivery: str | None
    last_event_at: str | None
    event_count: int
