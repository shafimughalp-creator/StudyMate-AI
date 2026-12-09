"""Provider selection for the research engine.

Only free, keyless academic APIs are configured. No paid fallback exists.
"""

from __future__ import annotations

from studymate.config.settings import ResearchSettings
from studymate.research.providers.arxiv import ArxivProvider
from studymate.research.providers.base import SourceProvider
from studymate.research.providers.crossref import CrossrefProvider
from studymate.research.providers.openalex import OpenAlexProvider

_PROVIDER_CLASSES = {
    "openalex": OpenAlexProvider,
    "crossref": CrossrefProvider,
    "arxiv": ArxivProvider,
}


def build_default_providers(settings: ResearchSettings) -> list[SourceProvider]:
    """Instantiate the enabled free providers in configured order."""
    providers: list[SourceProvider] = []
    for name in settings.enabled_providers:
        provider_class = _PROVIDER_CLASSES.get(name)
        if provider_class is not None:
            providers.append(provider_class())
    return providers
