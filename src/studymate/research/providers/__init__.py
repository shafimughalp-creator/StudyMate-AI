"""Research source providers."""

from studymate.research.providers.base import RawSource, SourceProvider
from studymate.research.providers.arxiv import ArxivProvider
from studymate.research.providers.crossref import CrossrefProvider
from studymate.research.providers.openalex import OpenAlexProvider

__all__ = [
    "ArxivProvider",
    "CrossrefProvider",
    "OpenAlexProvider",
    "RawSource",
    "SourceProvider",
]
