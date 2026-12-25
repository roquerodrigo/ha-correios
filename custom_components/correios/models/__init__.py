"""Modelos dos correios."""

from .config import CorreiosConfigData, CorreiosOptionsData
from .diagnostics import (
    CorreiosDiagnosticsEntry,
    CorreiosDiagnosticsPackage,
    CorreiosDiagnosticsPayload,
)
from .json_types import JsonObject, JsonPrimitive, JsonValue
from .package import (
    CorreiosPackage,
    CorreiosPackageChange,
    CorreiosPackageChangeType,
    CorreiosPackageDirection,
    CorreiosPackageEvent,
    CorreiosPackages,
    CorreiosTrackedPackages,
)
from .runtime_data import CorreiosConfigEntry, CorreiosData

__all__ = [
    "CorreiosConfigData",
    "CorreiosConfigEntry",
    "CorreiosData",
    "CorreiosDiagnosticsEntry",
    "CorreiosDiagnosticsPackage",
    "CorreiosDiagnosticsPayload",
    "CorreiosOptionsData",
    "CorreiosPackage",
    "CorreiosPackageChange",
    "CorreiosPackageChangeType",
    "CorreiosPackageDirection",
    "CorreiosPackageEvent",
    "CorreiosPackages",
    "CorreiosTrackedPackages",
    "JsonObject",
    "JsonPrimitive",
    "JsonValue",
]
