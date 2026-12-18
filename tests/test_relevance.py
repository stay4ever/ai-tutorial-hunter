"""Tests for the relevance filter and source configuration."""

import pytest

from ai_tutorial_hunter.agents.relevance import (
    filter_trends,
    filter_tutorials,
    is_awesome_list,
    relevance_score,
)
from ai_tutorial_hunter.config.settings import Settings
from ai_tutorial_hunter.models.trend import Trend
from ai_tutorial_hunter.models.tutorial import Tutorial
from ai_tutorial_hunter.sources.arxiv import ArXivSource
from ai_tutorial_hunter.sources.base import BaseSource


def _settings(**kw) -> Settings:
    return Settings(_env_file=None, **kw)


def _trend(topic: str) -> Trend:
    return Trend(topic=topic, query=topic)


def _tut(title: str, url: str = "https://x.dev/a", summary: str = "", topic: str = "") -> Tutorial:
    return Tutorial(title=title, url=url, source="github", summary=summary, topic=topic)


class TestScoring:
    def test_ai_terms_score(self):
        assert relevance_score("Claude agents and RAG", settings=_settings()) >= 3

    def test_offtopic_scores_zero(self):
        assert relevance_score("Gmail Send as ends January 2027", settings=_settings()) == 0

    def test_extra_terms(self):
        s = _settings(relevance_extra_terms="quantum, robotics")
        assert relevance_score("robotics intro", settings=s) == 1


class TestAwesome:
    @pytest.mark.parametrize(
        "title,url",
        [("punkpeye/awesome-remote-mcp-servers", ""), ("x", "https://github.com/a/awesome-ai")],
    )
    def test_detects(self, title, url):
        assert is_awesome_list(title, url)

    def test_normal_title_ok(self):
        assert not is_awesome_list("An awesome guide to LLM agents", "https://x.dev/a")


class TestFilters:
    def test_filter_trends(self):
        trends = [_trend("Claude Code task framing"), _trend("Get a Cable Modem Go to Jail (1999)")]
        kept = filter_trends(trends, _settings())
        assert [t.topic for t in kept] == ["Claude Code task framing"]

    def test_filter_tutorials_ignores_stamped_topic(self):
        items = [
            _tut("Build RAG with embeddings", topic="Gmail"),
            _tut("Optimizing Rustc trait solver", topic="Claude Code"),  # topic must not rescue it
        ]
        kept = filter_tutorials(items, _settings())
        assert [t.title for t in kept] == ["Build RAG with embeddings"]

    def test_filter_tutorials_drops_awesome_lists(self):
        items = [
            _tut("MobinX/awesome-mcp-list", summary="MCP servers for LLM agents"),
            _tut("LLM agents handbook", summary="agents"),
        ]
        kept = filter_tutorials(items, _settings())
        assert [t.title for t in kept] == ["LLM agents handbook"]

    def test_awesome_exclusion_can_be_disabled(self):
        items = [_tut("a/awesome-llm", summary="LLM list")]
        assert len(filter_tutorials(items, _settings(exclude_awesome_lists=False))) == 1

    def test_filter_can_be_disabled(self):
        assert len(filter_trends([_trend("Cable Modem")], _settings(relevance_enabled=False))) == 1


class TestSources:
    def test_arxiv_uses_https(self):
        assert ArXivSource.base_url.startswith("https://")

    def test_clients_follow_redirects(self):
        class _S(BaseSource):
            async def fetch_trending(self, limit=20):
                return []

            async def search_tutorials(self, query, limit=20):
                return []

        assert _S()._client.follow_redirects is True

    def test_github_token_setting_reads_env(self, monkeypatch):
        monkeypatch.setenv("GITHUB_TOKEN", "ghp_test")
        assert Settings(_env_file=None).github_token == "ghp_test"
