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
        "\u2010": "-",
        "\u2014": " - ",
    }
)


def label(code: str) -> str:
    """'employers_liability' becomes 'Employers liability'."""
    return code.replace("_", " ").capitalize()


def normalise(text: str) -> str:
    """One form for text that differs only in typography, line breaks, hyphenation or case."""
    text = re.sub(r"\u00ad(?:[^\S\n]*\n\s*)?", "", text)  # soft hyphens
    text = unicodedata.normalize("NFKC", text).translate(_QUOTES)
    # A hyphen at a line end may belong to the word or not, so hyphens between letters are ignored.
    text = re.sub(r"([^\W\d_])-\s*(?=[^\W\d_])", r"\1", text)
    text = re.sub(r"(\w)-[^\S\n]*\n\s*(?=\w)", r"\1-", text)  # "5-\n10" stays 5-10, never 510
    return re.sub(r"\s+", " ", text).strip().lower()


def contains(text: str, quote: str) -> bool:
    """Whether a normalised quote stands in a normalised text as whole words and whole numbers.

    'insured' is not in 'uninsured', '5 injuries' is not in '15 injuries', and 'fell to 0.' is not in
    'fell to 0.45'. A digit may follow a word, because PDFs glue footnote marks to words.
    findQuote() in the page's text.js has the same rules.
    """
    if not quote:
        return False
    before = after = ""
    if quote[0].isdigit():
        before = r"(?<![\w.,/])(?<!\d-)"
    elif quote[0].isalpha():
        before = r"(?<![^\W\d_])"
    if quote[-1].isdigit():
        after = r"(?!\w|[.,/-]\d|\s?%)"
    elif quote[-1].isalpha():
        after = r"(?![^\W\d_])"
    elif re.search(r"\d[.,-]$", quote):
        after = r"(?!\d)"
    return re.search(before + re.escape(quote) + after, text) is not None
