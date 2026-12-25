"""Conteúdo do arquivo de diagnóstico."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from .diagnostics_entry import CorreiosDiagnosticsEntry
    from .diagnostics_package import CorreiosDiagnosticsPackage


class CorreiosDiagnosticsPayload(TypedDict):
    """Conteúdo do arquivo de diagnóstico; sem pacotes quando a entry não carregou."""

    entry: CorreiosDiagnosticsEntry
    packages: list[CorreiosDiagnosticsPackage] | None
    unconfirmed_packages: int | None
