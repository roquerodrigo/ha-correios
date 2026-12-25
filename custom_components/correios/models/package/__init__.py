"""Modelos de um pacote rastreado."""

from .change import CorreiosPackageChange
from .change_type import CorreiosPackageChangeType
from .direction import CorreiosPackageDirection
from .event import CorreiosPackageEvent
from .package import CorreiosPackage

type CorreiosPackages = dict[str, CorreiosPackage]

__all__ = [
    "CorreiosPackage",
    "CorreiosPackageChange",
    "CorreiosPackageChangeType",
    "CorreiosPackageDirection",
    "CorreiosPackageEvent",
    "CorreiosPackages",
]
