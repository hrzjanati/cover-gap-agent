"""The HTML that the server sends, before any script runs."""

from html.parser import HTMLParser

import pytest

from covergap.web.views.pages import HERE, render_page


class Page(HTMLParser):
    def __init__(self, html: str):
        super().__init__()
        self.tags: list[tuple[str, dict]] = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def all(self, tag: str) -> list[dict]:
        return [attrs for name, attrs in self.tags if name == tag]


@pytest.fixture
def page(client):
    reply = client.get("/")
    assert reply.status_code == 200
    assert reply.headers["content-type"].startswith("text/html")
    return Page(reply.text)


def test_page_has_the_basics(page):
    assert page.all("html") == [{"lang": "en"}]
    assert {"charset": "utf-8"} in page.all("meta")
    assert any(m.get("name") == "viewport" for m in page.all("meta"))
    for tag in ("title", "header", "main", "noscript"):
        assert len(page.all(tag)) == 1, tag
    ids = [attrs["id"] for _, attrs in page.tags if "id" in attrs]
    assert len(ids) == len(set(ids))
    assert {"header", "message", "progress", "notice", "screen"} == set(ids)


def test_every_file_that_the_page_names_is_served(page, client):
    names = [s["src"] for s in page.all("script")] + [link["href"] for link in page.all("link")]
    assert names
    for name in names:
        assert client.get(f"/{name}").status_code == 200, name


def test_every_page_extends_the_base():
    for path in (HERE / "templates").glob("*.html"):
        if path.name != "base.html":
            assert path.read_text().startswith('{% extends "base.html" %}'), path.name


def test_only_the_demo_loads_the_stand_in_before_the_app():
    assert "demo.js" not in render_page("index.html")
    scripts = [s["src"] for s in Page(render_page("index.html", demo=True)).all("script")]
    assert scripts.index("demo.js") < scripts.index("static/app.js")
