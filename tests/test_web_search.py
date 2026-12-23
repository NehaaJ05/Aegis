import requests
import pytest

from aegis.tools import web_search as search_module
from aegis.tools.web_search import web_search


HTML_RESULTS = """
<div class="result">
  <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fone">Example <b>One</b></a>
  <a class="result__snippet">A short snippet for the first result.</a>
</div>
<div class="result">
  <a class="result__a" href="https://example.org/two">Example Two</a>
  <a class="result__snippet">A short snippet for the second result.</a>
</div>
"""


class FakeResponse:
    def __init__(self, text, status_error=None):
        self.text = text
        self.status_error = status_error

    def raise_for_status(self):
        if self.status_error:
            raise self.status_error


def test_web_search_returns_titles_urls_and_snippets(monkeypatch):
    captured = {}

    def fake_get(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse(HTML_RESULTS)

    monkeypatch.setattr(search_module.requests, "get", fake_get)

    result = web_search("Aegis local agent", max_results=1)

    assert captured["url"] == search_module.SEARCH_URL
    assert captured["params"] == {"q": "Aegis local agent"}
    assert captured["timeout"] == 8
    assert len(result["results"]) == 1
    assert result["results"][0] == {
        "title": "Example One",
        "url": "https://example.com/one",
        "snippet": "A short snippet for the first result.",
    }
    assert result["message"] == ""


def test_web_search_returns_clear_message_when_no_results(monkeypatch):
    monkeypatch.setattr(
        search_module.requests,
        "get",
        lambda *args, **kwargs: FakeResponse("<html><body>No results</body></html>"),
    )

    assert web_search("a query with no matches") == {
        "results": [],
        "message": "No search results were found.",
    }


def test_web_search_reports_timeout(monkeypatch):
    def timeout(*args, **kwargs):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(search_module.requests, "get", timeout)

    with pytest.raises(search_module.WebSearchError, match="timed out"):
        web_search("current information")


def test_web_search_reports_http_errors(monkeypatch):
    response = FakeResponse("", requests.HTTPError("503 unavailable"))
    monkeypatch.setattr(
        search_module.requests,
        "get",
        lambda *args, **kwargs: response,
    )

    with pytest.raises(search_module.WebSearchError, match="request failed"):
        web_search("current information")


def test_web_search_rejects_empty_query_and_invalid_result_count():
    with pytest.raises(ValueError, match="query must not be empty"):
        web_search("   ")
    with pytest.raises(ValueError, match="at least 1"):
        web_search("query", max_results=0)
