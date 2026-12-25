"""Uma mudança detectada em um pacote entre duas atualizações consecutivas."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .change_type import CorreiosPackageChangeType
    from .package import CorreiosPackage


@dataclass(frozen=True, slots=True)
class CorreiosPackageChange:
    """Um pacote junto com o que mudou nele."""

    change_type: CorreiosPackageChangeType
    package: CorreiosPackage
