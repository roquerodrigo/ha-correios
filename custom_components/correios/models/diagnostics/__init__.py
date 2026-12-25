"""Modelos do arquivo de diagnóstico."""

from .diagnostics_entry import CorreiosDiagnosticsEntry
from .diagnostics_package import CorreiosDiagnosticsPackage
from .diagnostics_payload import CorreiosDiagnosticsPayload

__all__ = [
    "CorreiosDiagnosticsEntry",
    "CorreiosDiagnosticsPackage",
    "CorreiosDiagnosticsPayload",
]
