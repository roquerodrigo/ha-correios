"""Entidades base dos correios."""

from .base_entity import CorreiosEntity
from .package_entity import CorreiosPackageEntity, package_entity_unique_id

__all__ = ["CorreiosEntity", "CorreiosPackageEntity", "package_entity_unique_id"]
