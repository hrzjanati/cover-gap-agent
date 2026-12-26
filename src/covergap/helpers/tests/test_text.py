import pytest

from covergap.helpers.errors import AppError
from covergap.helpers.text import label, normalise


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
    ],
)
def test_normalise_ignores_typography_only(one, other, same):
    assert (normalise(one) == normalise(other)) is same


def test_errors_carry_a_code_for_translation():
    error = AppError("not_a_pdf", "a.txt: not a PDF", name="a.txt")
    assert error.payload() == {
        "detail": "a.txt: not a PDF",
        "code": "not_a_pdf",
        "params": {"name": "a.txt"},
    }
