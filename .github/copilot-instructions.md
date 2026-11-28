# ShinyResultChecker — Copilot instructions

Full project guidance — commands, architecture, data contract, conventions —
lives in [CLAUDE.md](../CLAUDE.md). Read that first and treat it as
authoritative for this repository.

In short: a modular Shiny for Python template app. Run `shiny run app.py`
from the repository root after `pip install -r requirements.txt`. All
tunables and user-facing copy live in `result_checker/config.py`; the data
source is `data/result.csv` (placeholder example rows); browser-side assets
live in `static/`. Code comments and docstrings are English.
