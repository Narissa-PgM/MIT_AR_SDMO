# Acceptance tests · MIT Registrar work sample

Runs the same 16 acceptance tests on every push: layout at six widths, every index link,
the page's own integration checks under 77 critical-path delays, 11 cutover shifts and
12 assessment edits, separation of published MIT data from scenario records, automated
WCAG 2.2 AA scans (axe-core) at desktop and phone width, keyboard access, downloads,
and print of all five leadership reports.

## Set up
Copy `tests/`, `package.json` and `.github/` into the repository folder that holds `index.html`.
Push. Results appear under the repository's Actions tab, with the printed reports and a
results table kept as a download.

## Run locally
    npm install
    pip install playwright && python -m playwright install chromium
    python tests/acceptance.py
