"""Parsers que transformam as respostas do site em modelos."""

from .packages_parser import parse_packages
from .page_counts_parser import parse_page_counts

__all__ = ["parse_packages", "parse_page_counts"]
