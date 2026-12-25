"""Cliente do site de rastreamento dos Correios."""

from .client import CorreiosApiClient
from .exceptions import (
    CorreiosApiClientAuthenticationError,
    CorreiosApiClientCommunicationError,
    CorreiosApiClientError,
    CorreiosApiClientListingExpiredError,
)

__all__ = [
    "CorreiosApiClient",
    "CorreiosApiClientAuthenticationError",
    "CorreiosApiClientCommunicationError",
    "CorreiosApiClientError",
    "CorreiosApiClientListingExpiredError",
]
