"""The page in a real Chrome, against the running app."""

import re

import pytest
from playwright.sync_api import expect, sync_playwright

from covergap.app import SAMPLE


@pytest.fixture(scope="module")
def chrome():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        yield browser
        browser.close()


@pytest.fixture
def page(chrome, server):
    context = chrome.new_context(locale="en-GB", color_scheme="light")
    context.set_default_timeout(5000)
    page = context.new_page()
    problems = []
    page.on("pageerror", lambda error: problems.append(str(error)))
    page.goto(server)
    expect(page.locator("#upload")).to_be_visible()
    yield page
    context.close()
    assert not problems


@pytest.fixture
def case(page):
    page.click("#example-fictional")
    expect(page.locator("#findings article").first).to_be_visible()
    return page


def test_a_click_right_after_writing_a_note_is_kept(case):
    case.fill("#R1-note", "Call them first")
    case.locator("#R2-note").evaluate("note => note.value = 'half written'")
    accept = case.locator("#R1-accepted")
    accept.scroll_into_view_if_needed()
    box = accept.bounding_box()
    case.mouse.move(box["x"] + 5, box["y"] + 5)
    with case.expect_response("**/findings/R1"):  # the note is saved while the button is down
        case.mouse.down()
    case.wait_for_timeout(50)
    case.mouse.up()
    expect(accept).to_have_attribute("aria-pressed", "true")
    expect(case.locator("#R1-note")).to_have_value("Call them first")
    expect(case.locator("#R2-note")).to_have_value("half written")


def test_review_sign_off_and_report(case):
    count = case.locator("#findings article").count()
    expect(case.locator("#approve")).to_be_disabled()
    for number in range(1, count + 1):
        case.click(f"#R{number}-{'rejected' if number == 2 else 'accepted'}")
    expect(case.locator("#approve")).to_be_enabled()
    case.click("#approve")
    with case.expect_popup() as opened:
        case.click("#report")
    expect(opened.value.locator("body")).to_contain_text("# Cover review: Fennbridge")
    case.fill("#R1-note", "Changed my mind")
    case.locator("#R1-note").blur()
    expect(case.locator("#approve")).to_be_visible()  # any change cancels the sign-off


def test_keyboard_keeps_its_place(case):
    for selector in ("#R1-rejected", "#filter-people", "[id^=cell-]"):
        case.locator(selector).first.focus()
        name = case.evaluate("document.activeElement.id")
        case.keyboard.press("Enter")
        expect(case.locator(f"#{name}")).to_have_attribute("aria-pressed", "true")
        assert case.evaluate("document.activeElement.id") == name


def test_a_quote_opens_its_source(case):
    case.locator("#R1 summary").click()
    quote = case.locator("#R1 .cite").first
    quote.click()
    expect(case.locator(".source mark")).to_be_visible()


@pytest.mark.parametrize(
    ("code", "title"),
    [
        ("es", "Analizar una empresa"),
        ("fr", "Analyser une entreprise"),
        ("de-AT", "Unternehmen analysieren"),
    ],
)
def test_language_changes_and_is_remembered(page, code, title):
    page.select_option("#language", code)
    expect(page.locator("#upload h2")).to_have_text(title)
    page.reload()
    expect(page.locator("#upload h2")).to_have_text(title)
    assert page.locator("html").get_attribute("lang") == code


def test_language_change_keeps_the_open_case(case):
    case.click("#R1-accepted")
    expect(case.locator("#R1-accepted")).to_have_attribute("aria-pressed", "true")
    case.select_option("#language", "de-AT")
    expect(case.locator("#findings-title")).to_have_text("Befunde")
    expect(case.locator("#R1-accepted")).to_have_attribute("aria-pressed", "true")
    assert not re.search(r"\b[a-z]+\.[a-z]+[A-Z_]\w+\b|undefined", case.inner_text("body"))


def test_theme_changes_and_is_remembered(page):
    colour = "getComputedStyle(document.body).backgroundColor"
    light = page.evaluate(colour)
    page.click("#theme")
    dark = page.evaluate(colour)
    assert dark != light
    page.reload()
    assert page.evaluate(colour) == dark


def test_files_are_checked_listed_and_removed(page, tmp_path):
    page.fill("#company-name", "Example Ltd")
    page.click("#upload [type=submit]")
    expect(page.locator("#files-error")).to_have_text("Add at least one PDF.")
    (tmp_path / "notes.txt").write_text("x")
    page.set_input_files("#files", [str(tmp_path / "notes.txt"), str(SAMPLE / "hse-report.pdf")])
    expect(page.locator("#files-error")).to_have_text("notes.txt is not a PDF.")
    expect(page.locator(".file-list li")).to_have_count(1)
    page.click(".file-list button")
    expect(page.locator(".file-list li")).to_have_count(0)


def test_dropped_files_are_added(page):
    page.evaluate(
        """() => {
          const data = new DataTransfer();
          data.items.add(new File(['%PDF-'], 'report.pdf', {type: 'application/pdf'}));
          const zone = document.querySelector('.drop-zone');
          for (const type of ['dragover', 'drop']) {
            zone.dispatchEvent(new DragEvent(type, {dataTransfer: data, cancelable: true, bubbles: true}));
          }
        }"""
    )
    expect(page.locator(".file-name")).to_have_text("report.pdf")


def test_server_errors_are_translated(page, tmp_path):
    page.select_option("#language", "fr")
    expect(page.locator("#upload h2")).to_have_text("Analyser une entreprise")
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"%PDF-1.7 nothing here")
    page.fill("#company-name", "Example Ltd")
    page.set_input_files("#files", str(broken))
    page.click("#upload [type=submit]")
    expect(page.locator("#message")).to_contain_text("broken.pdf n\u2019a pas pu")


@pytest.mark.parametrize("width", [320, 390, 768, 1280])
@pytest.mark.parametrize("code", ["en", "de-AT"])
def test_nothing_overflows(case, width, code):
    case.select_option("#language", code)
    case.set_viewport_size({"width": width, "height": 800})
    wide = "document.documentElement.scrollWidth"
    assert case.evaluate(wide) <= width
    case.click("#home")
    expect(case.locator("#upload")).to_be_visible()
    assert case.evaluate(wide) <= width
