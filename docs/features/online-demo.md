# Online demo and Codespaces

Two ways to see the agent without installing it.

## Behaviour

- **GitHub Pages:** a static copy with the two saved cases. It has no server, model or key. `demo.js`
  answers the page's requests in the browser. Decisions disappear when the tab is closed or reloaded.
- **Codespaces:** the full app on the visitor's own GitHub account. They add their own key if they want
  to analyse PDFs.
- Every push to `main` publishes the demo again, after the tests pass.

## Limits

- The demo cannot analyse new documents.
- `demo.js` repeats the risk and report code in JavaScript. A test compares both results.

## Code and tests

| Part | File |
| --- | --- |
| Build | `demo/build.py` |
| Notice in place of the upload form | `web/views/static/components/demo-notice.js` |
| Stand-in for the server | `demo/demo.js` |
| Publishing | `.github/workflows/pages.yml` |
| Codespaces | `.devcontainer/devcontainer.json` |
| Tests | `tests/test_demo.py` |
