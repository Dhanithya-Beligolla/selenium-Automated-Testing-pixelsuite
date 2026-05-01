# PixelsSuite Selenium Automation (Python, Modular)

This version restructures the automation into multiple files and fixes the earlier issue where the script only searched for visible `input[type=file]` elements in the regular DOM.

## Why the earlier script failed
The failures strongly suggest one or both of these are true:
- the upload control is hidden and exposed through a custom UI, or
- the upload control is rendered in a deeper DOM layer such as a shadow root.

This modular version uses deep DOM search and is more tolerant of SPA-style UI transitions.

## Project structure

```text
pixelssuite_selenium_modular/
├── run_tests.py
├── requirements.txt
└── pixelssuite_qa/
    ├── config.py
    ├── models.py
    ├── runner.py
    ├── pages/
    │   ├── base_page.py
    │   ├── home_page.py
    │   └── tool_page.py
    └── utils/
        ├── browser.py
        ├── dom.py
        ├── files.py
        └── reporting.py
```

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python run_tests.py --open-report
```

Headless:

```bash
python run_tests.py --headless --open-report
```

## Output
A new folder is created per run:

- `screenshots/` → one screenshot per test case
- `testdata/` → generated sample files
- `report/index.html` → final HTML summary report
- `report/summary.json` → machine-readable summary

## Notes
- The runner intentionally keeps the assertions business-oriented.
- It does **not** assume the upload control must be visible.
- It searches standard DOM and shadow DOM for upload inputs.
- For action buttons such as `Rotate` or `Extract`, it prefers the lower visible button on the page to avoid confusing home navigation buttons with in-tool action buttons.
