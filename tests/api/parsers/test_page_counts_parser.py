from custom_components.correios.api.parsers import parse_page_counts
from custom_components.correios.models import CorreiosPackageDirection


def test_page_counts_per_direction():
    payload = {
        "paginacao": {
            "enviadoParaVoce": {"pagina": 1, "totalPaginas": 7},
            "enviadoPorVoce": {"pagina": 1, "totalPaginas": 1},
        }
    }
    assert parse_page_counts(payload) == {
        CorreiosPackageDirection.RECEIVED: 7,
        CorreiosPackageDirection.SENT: 1,
    }


def test_page_counts_ignore_missing_or_malformed_pagination():
    payload = {
        "paginacao": {
            "enviadoParaVoce": {"totalPaginas": "7"},
            "enviadoPorVoce": {"totalPaginas": True},
        }
    }
    assert parse_page_counts(payload) == {}
    assert parse_page_counts({}) == {}
