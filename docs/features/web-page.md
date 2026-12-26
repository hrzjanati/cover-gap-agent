# The page

One HTML page made of small components, in four languages and two themes.

## Behaviour

- `base.html` holds what every page needs. `index.html` extends it.
- `app.js` keeps the state and the actions. Each component draws one part and gets its data and
  callbacks as arguments. It never calls the server.
- Languages: English, Spanish, French and German as written in Austria (`de-AT`). The page starts in
  the browser's language, or in English. The choice is remembered.
- Themes: light and dark. The page follows the system until the user chooses.
- If an analysis finishes while another case is open, or after a reload, the screen stays as it is and
  a message offers the result.
- A note that could not be saved stays in its field. The page tries again when the case is opened,
  signed off or reported, and does not sign off without it.
- Errors arrive with a code, and the page shows the text for that code.

The [UI guide](../ui-guide.md) has the rules for colour, type, spacing, buttons and upload.

## Limits

- Everything inside a finding stays as it was written: the model's text, the quotes, and the notes,
  warnings and rejection reasons that the checks add in English. The report is in English.
- The translations have not been checked by a native speaker.
- Changing the language on the start page clears the upload form.

## Code and tests

| Part | File |
| --- | --- |
| Templates | `web/views/templates/base.html`, `web/views/templates/index.html` |
| Rendering and routes | `web/views/pages.py`, `web/controllers/pages.py` |
| State and actions | `web/views/static/app.js` |
| Shared components | `web/views/static/components/header.js`, `web/views/static/components/button.js`, `web/views/static/components/disclosure.js`, `web/views/static/components/result-notice.js` |
| Helpers | `web/views/static/helpers/api.js`, `web/views/static/helpers/dom.js`, `web/views/static/helpers/i18n.js`, `web/views/static/helpers/icons.js`, `web/views/static/helpers/settings.js`, `web/views/static/helpers/text.js` |
| Styles and first paint | `web/views/static/styles.css`, `web/views/static/theme.js` |
| Error codes | `helpers/errors.py`, `helpers/tests/test_text.py` |
| Texts | `web/views/static/locale/` |
| Tests | `web/tests/test_pages.py`, `web/tests/test_browser.py`, `web/tests/test_locales.py`, `web/tests/test_helpers.py` |
