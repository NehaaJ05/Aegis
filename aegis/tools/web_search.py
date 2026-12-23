from html.parser import HTMLParser
from urllib.parse import parse_qs, urljoin, urlparse

import requests


SEARCH_URL = "https://html.duckduckgo.com/html/"


class WebSearchError(RuntimeError):
    pass


class _SearchResultsParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.snippets = []
        self._capture = None
        self._capture_tag = None
        self._parts = []
        self._href = ""

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        classes = set(attributes.get("class", "").split())

        if tag == "a" and "result__a" in classes:
            self._capture = "title"
            self._capture_tag = tag
            self._parts = []
            self._href = attributes.get("href", "")
        elif "result__snippet" in classes:
            self._capture = "snippet"
            self._capture_tag = tag
            self._parts = []

    def handle_data(self, data):
        if self._capture:
            self._parts.append(data)

    def handle_endtag(self, tag):
        if tag != self._capture_tag:
            return

        text = " ".join(" ".join(self._parts).split())
        if self._capture == "title" and text:
            self.links.append({"title": text, "href": self._href})
        elif self._capture == "snippet":
            self.snippets.append(text)
        self._capture = None
        self._capture_tag = None
        self._parts = []


def _result_url(href: str) -> str:
    absolute_url = urljoin("https://duckduckgo.com/", href)
    parsed = urlparse(absolute_url)
    redirect_target = parse_qs(parsed.query).get("uddg")
    if redirect_target:
        return redirect_target[0]
    return absolute_url


def web_search(query: str, max_results: int = 5) -> dict:
    """Search DuckDuckGo's HTML results page without opening result links."""
    query = query.strip()
    if not query:
        raise ValueError("Search query must not be empty")
    if max_results < 1:
        raise ValueError("max_results must be at least 1")
    max_results = min(max_results, 10)

    try:
        response = requests.get(
            SEARCH_URL,
            params={"q": query},
            headers={"User-Agent": "Aegis/0.1 (local assistant)"},
            timeout=8,
        )
        response.raise_for_status()
    except requests.Timeout as error:
        raise WebSearchError("Web search timed out") from error
    except requests.RequestException as error:
        raise WebSearchError(f"Web search request failed: {error}") from error

    parser = _SearchResultsParser()
    parser.feed(response.text)

    results = []
    for index, link in enumerate(parser.links[:max_results]):
        url = _result_url(link["href"])
        if not url.startswith(("http://", "https://")):
            continue
        results.append(
            {
                "title": link["title"],
                "url": url,
                "snippet": parser.snippets[index] if index < len(parser.snippets) else "",
            }
        )

    return {
        "results": results,
        "message": "" if results else "No search results were found.",
    }
