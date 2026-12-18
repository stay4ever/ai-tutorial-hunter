"""AI-relevance filtering applied before trends and tutorials enter the database."""

from __future__ import annotations

import logging
import re

from ai_tutorial_hunter.config.settings import Settings, get_settings
from ai_tutorial_hunter.models.trend import Trend
from ai_tutorial_hunter.models.tutorial import Tutorial

logger = logging.getLogger(__name__)

_TERMS = [
    r"\bai\b", r"\bllms?\b", r"\bgpt[-\s]?\d*\b", r"\bclaude\b", r"\banthropic\b",
    r"\bopenai\b", r"\bgemini\b", r"\bmistral\b", r"\bllama\b", r"\bdeepseek\b",
    r"\btransformers?\b", r"\bneural\b", r"machine learning", r"deep learning",
    r"\bml\b", r"\bagent(?:s|ic)?\b", r"\brag\b", r"\bembeddings?\b", r"fine[-\s]?tun",
    r"\bprompt(?:s|ing)?\b", r"\bdiffusion\b", r"\bcopilot\b", r"hugging\s?face",
    r"\blangchain\b", r"\bmcp\b", r"model context protocol", r"vector (?:database|search|store)",
    r"\binference\b", r"generative", r"\bchatbots?\b", r"\bcodex\b", r"\bcursor\b",
]
_BASE_PATTERNS = [re.compile(t, re.IGNORECASE) for t in _TERMS]
_AWESOME = re.compile(r"(^|[/\s])awesome[-_]", re.IGNORECASE)


def _patterns(settings: Settings) -> list[re.Pattern[str]]:
    extra = [t.strip() for t in settings.relevance_extra_terms.split(",") if t.strip()]
    return _BASE_PATTERNS + [re.compile(re.escape(t), re.IGNORECASE) for t in extra]


def relevance_score(*texts: str, settings: Settings | None = None) -> float:
    """Number of distinct AI terms found across the given texts."""
    blob = " ".join(t for t in texts if t)
    return float(sum(1 for p in _patterns(settings or get_settings()) if p.search(blob)))


def is_awesome_list(title: str = "", url: str = "") -> bool:
    return bool(_AWESOME.search(title or "") or _AWESOME.search(url or ""))


def filter_trends(trends: list[Trend], settings: Settings | None = None) -> list[Trend]:
    settings = settings or get_settings()
    if not settings.relevance_enabled:
        return trends
    kept = [
        t for t in trends
        if relevance_score(t.topic, t.query, " ".join(t.related_topics), settings=settings)
        >= settings.relevance_min_score
    ]
    logger.info("Relevance filter kept %d of %d trends", len(kept), len(trends))
    return kept


def filter_tutorials(tutorials: list[Tutorial], settings: Settings | None = None) -> list[Tutorial]:
    """Drop `awesome-*` lists and tutorials whose own text is not about AI.

    The trend topic is deliberately ignored: crawl stamps it onto every result.
    """
    settings = settings or get_settings()
    kept: list[Tutorial] = []
    for t in tutorials:
        if settings.exclude_awesome_lists and is_awesome_list(t.title, t.url):
            continue
        if settings.relevance_enabled and relevance_score(
            t.title, t.summary, " ".join(t.tags), settings=settings
        ) < settings.relevance_min_score:
            continue
        kept.append(t)
    logger.info("Relevance filter kept %d of %d tutorials", len(kept), len(tutorials))
    return kept
