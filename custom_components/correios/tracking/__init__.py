"""Acompanhamento dos pacotes de uma consulta para a outra."""

from .changes import detect_package_changes
from .missing_packages import CorreiosMissingPackages

__all__ = ["CorreiosMissingPackages", "detect_package_changes"]
