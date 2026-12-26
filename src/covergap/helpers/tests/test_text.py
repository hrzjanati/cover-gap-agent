import time

import pytest

from covergap.helpers.errors import AppError
from covergap.helpers.text import contains, label, normalise


def test_label():
    assert label("employers_liability") == "Employers liability"


@pytest.mark.parametrize(
    ("one", "other", "same"),
    [
        ("The worker\u2019s  route", "the worker's\nroute", True),
        ("un-\nmarked", "unmarked", True),
        ("high-\nrisk", "high-risk", True),
        ("5-\n10 staff", "5-10 staff", True),
        ("5-10 staff", "510 staff", False),
        ("not insured", "insured", False),
        ("high\u2010risk", "high-risk", True),
        ("un\u00ad\nmarked", "unmarked", True),
        ("a\u2014b", "a - b", True),
    ],
)
def test_normalise_ignores_typography_only(one, other, same):
    assert (normalise(one) == normalise(other)) is same


@pytest.mark.parametrize(
    ("page", "quote", "found"),
    [
        ("uninsured against flood", "insured against flood", False),
        ("insured against floods", "insured against flood", False),
        ("15 injuries were reported", "5 injuries were reported", False),
        ("1,250 staff", "250 staff", False),
        ("a rate of 0.5", "a rate of 0", False),
        ("a rate of 0.45 this year", "a rate of 0.", False),
        ("it fell to 5%", "it fell to 5", False),
        ("1/5 injuries", "5 injuries", False),
        ("\u00a3.5 million", "5 million", False),
        ("a total of 5. Then", "a total of 5.", True),
        ("a total of 5.", "a total of 5", True),
        ("our operations1 grew", "our operations", True),  # footnote mark
        ("they said (in 2026) that", "(in 2026)", True),
    ],
)
def test_a_quote_needs_whole_words_and_numbers(page, quote, found):
    assert contains(page, quote) is found


def test_long_gaps_in_a_page_do_not_slow_the_check_down():
    started = time.perf_counter()
    normalise("a-" + "\n" * 50_000 + "." + "b\u00ad" + " " * 50_000)
    assert time.perf_counter() - started < 1


def test_errors_carry_a_code_for_translation():
    error = AppError("not_a_pdf", "a.txt: not a PDF", name="a.txt")
    assert error.payload() == {
        "detail": "a.txt: not a PDF",
        "code": "not_a_pdf",
        "params": {"name": "a.txt"},
    }
