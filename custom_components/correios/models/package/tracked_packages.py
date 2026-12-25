"""Pacotes que a integração acompanha depois de uma consulta."""

from dataclasses import dataclass

from .package import CorreiosPackage

type CorreiosPackages = dict[str, CorreiosPackage]


@dataclass(frozen=True, slots=True)
class CorreiosTrackedPackages:
    """
    Pacotes acompanhados, por código de rastreamento.

    ``unconfirmed_codes`` são os pacotes que o Home Assistant já tinha registrados
    e que o site ainda não listou desde o início: existem, mas sem dados.
    """

    packages: CorreiosPackages
    unconfirmed_codes: frozenset[str] = frozenset()

    @property
    def tracking_codes(self) -> frozenset[str]:
        """Retorna os códigos de todos os pacotes, com ou sem dados."""
        return self.unconfirmed_codes | self.packages.keys()
