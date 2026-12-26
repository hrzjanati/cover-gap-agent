"""HTML pages. Every template extends `templates/base.html`."""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

HERE = Path(__file__).parent
STATIC = HERE / "static"
_templates = Environment(
    loader=FileSystemLoader(HERE / "templates"), autoescape=True, undefined=StrictUndefined
)


def render_page(name: str, *, demo: bool = False) -> str:
    """`demo` adds the script that stands in for the server on GitHub Pages."""
    return _templates.get_template(name).render(demo=demo)
