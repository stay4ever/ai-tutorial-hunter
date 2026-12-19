import asyncio

import httpx

from ai_tutorial_hunter.sources.github import GitHubSource


def test_fetch_trending_reads_string_topics():
    """GitHub returns repository topics as plain strings."""
    repo = {"name": "demo", "stargazers_count": 70, "topics": ["llm", "rag"]}

    async def run():
        source = GitHubSource()
        source._client = httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json={"items": [repo]})
            )
        )
        try:
            return await source.fetch_trending(limit=1)
        finally:
            await source._client.aclose()

    trends = asyncio.run(run())

    assert trends[0].related_topics == ["llm", "rag"]
