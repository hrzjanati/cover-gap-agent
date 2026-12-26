"""Text conversions."""

import re
import unicodedata

_QUOTES = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u00ad": "",
    }
)


def label(code: str) -> str:
    """'employers_liability' becomes 'Employers liability'."""
    return code.replace("_", " ").capitalize()


def normalise(text: str) -> str:
    """One form for text that differs only in typography, line breaks, hyphenation or case."""
    text = unicodedata.normalize("NFKC", text).translate(_QUOTES)
    # A hyphen at a line end may belong to the word or not, so hyphens between letters are ignored.
    text = re.sub(r"([^\W\d_])-\s*(?=[^\W\d_])", r"\1", text)
    text = re.sub(r"(\w)-\s*\n\s*(?=\w)", r"\1-", text)  # "5-\n10" stays 5-10, never 510
    return re.sub(r"\s+", " ", text).strip().lower()
