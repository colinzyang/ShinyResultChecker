# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A **Shiny for Python** template app that lets students look up an interview
result (pass / not selected) by Student ID. The repository is a
community-friendly example: `data/result.csv` contains placeholder `DEMO…`
IDs, `static/example-qr.png` is a placeholder QR (points at `example.com`),
and every link/organisation name in `result_checker/config.py` is a
placeholder. Four small modules under `result_checker/` plus a thin `app.py`
entry point; browser assets live in `static/`. See README.md for the
community-facing overview.

## Commands

```bash
pip install -r requirements.txt   # unpinned: shiny, pandas

shiny run app.py                 # serves http://127.0.0.1:8000
shiny run app.py --reload        # restart on file edits
shiny run app.py --host 0.0.0.0  # expose on the LAN, e.g. to test on a phone
```

- A local `.venv` (git-ignored) with shiny/pandas already exists on this
  machine: use `.venv/bin/shiny run app.py` or activate it first.
- On this machine PyPI is unreachable — install with
  `pip install -i https://pypi.tuna.tsinghua.edu.cn/simple …`.
- The CSV path is resolved from the package location (`REPO_ROOT` in
  `result_checker/config.py`), so the app runs from any working directory.
- The CSV is read **once at import time** (`result_checker/data.py`) into the
  module-level `results_data` frame; data or code edits need a server restart.
- No test suite, linter, or build step. Validate by running the app and
  exercising the lookup in the browser; modules print `DEBUG:` / `ERROR:` /
  `CRITICAL` lines to the server console. Example IDs in `data/result.csv`
  cover the branches: `DEMO001` (pass), `demo004` (case-insensitive match),
  `000105` (leading zeros), `DEMO006`/`DEMO011`/`DEMO012` (not selected,
  including blank and non-numeric `Result`), a made-up ID (not found).
  README.md documents the same table for users.
- Deploy with the rsconnect-python CLI (`rsconnect deploy shiny .`, see its
  docs for authenticating against `https://api.shinyapps.io`) or the Posit
  Publisher VS Code extension. `rsconnect-python/` holds local deployment
  records only and is git-ignored; records are regenerated on deploy.

## Architecture

Layout:

```
app.py                    # entry point: App(app_ui, server, static_assets)
result_checker/
  config.py               # RELEASE_AT, CSV path, all user-facing copy
  data.py                 # load_results() → module-level results_data
  ui.py                   # app_ui: head links, release bootstrap, form
  server.py               # server(): lookup_result + build_*_modal builders
static/
  css/styles.css          # all styling; theme via :root custom properties
  js/countdown.js         # client-side countdown + Check-button unlock
  example-qr.png          # placeholder QR shown in the pass modal
data/result.csv           # placeholder records
```

It is **Shiny Core** (explicit UI + server function), not Shiny Express.

**Data flow**

1. `load_results()` runs at import of `result_checker.data` and produces the
   module-level DataFrame `results_data`, read with `usecols=["StudentID",
   "Result"]` and indexed by `StudentID`.
2. The user types an ID; `handle_check_click` in `server` normalises it with
   `.strip().upper()` and calls `lookup_result()`.
3. The outcome is shown with `ui.modal_show(ui.modal(...))` via the local
   `show_modal()` helper: `Result == 1` → pass modal (invite link + example
   QR), any other value → not-selected modal, unknown ID → "ID Not Found".
   All output is modals; nothing uses `@render.*`.

**ID contract and result semantics**

- IDs match case-insensitively after trimming, and both sides must keep the
  same normalisation: the loader does `dtype={"StudentID": str}` +
  `.str.strip().str.upper()`, the lookup does `.strip().upper()`. `dtype=str`
  is what stops pandas from turning all-digit IDs into ints (dropping leading
  zeros) and breaking the index lookup — see the `000105` example row.
- `Result` goes through `pd.to_numeric(errors="coerce").fillna(0).astype(int)`,
  so **anything non-numeric or blank silently becomes `0` = not selected**.
  Only `1` means pass. Example rows `DEMO011` (blank) and `DEMO012`
  (`pending`) demonstrate this.
- Duplicate IDs make `.loc` return a DataFrame; `lookup_result()` takes the
  first row in that case.
- To publish a new round of results, replace `data/result.csv` (keep the
  `StudentID,Result` header), update `RELEASE_AT`, and redeploy. All copy
  lives in `result_checker/config.py`.

**Release-time gate (client-side only)**

`RELEASE_AT` in `result_checker/config.py` is injected into the page as
`window.RELEASE_AT` (an ISO 8601 string, browser-local time) by a tiny inline
script in `ui.py` (wrapped in `ui.HTML` so it is not escaped);
`static/js/countdown.js` then ticks the countdown, hides
`#countdown-wrapper`, and enables `#checkButton` (which starts
`disabled=True`) at that instant. A malformed `window.RELEASE_AT` fails open
( releases immediately). The server does **not** check the time —
`handle_check_click` has no guard, so the lookup works before release if the
button is enabled manually in devtools. The example `RELEASE_AT`
(2025-12-01) is in the past so the demo starts unlocked.

**Static assets and styling**

- `static_assets={"/static": Path(__file__).parent / "static"}` in `app.py`
  mounts `static/` at the `/static` URL prefix. It deliberately uses
  `Path(__file__)`, not CWD, so it works on the hosted server. The head links
  `/static/css/styles.css` and `/static/js/countdown.js`; the pass modal
  references `/static/example-qr.png`.
- Styling is centralised in `static/css/styles.css`; brand colours are CSS
  custom properties on `:root` (`--color-gradient-start`,
  `--color-gradient-end`, `--color-text-dark-blue`, `--font-title`). The
  modal styles are the `.modal-*` classes used by `server.py`'s builders;
  there are no per-element `style=` strings left in the Python code.
- Two CDN `<link>`s (Google Fonts, Font Awesome) — the page degrades offline.

## Conventions

- Code comments and docstrings are **English**; user-facing copy is English
  and centralised in `result_checker/config.py`.
- Button/event handlers are side-effect handlers:
  `@reactive.effect` stacked on `@reactive.event(input.<id>, ignore_none=True)`.
- Modals are built by pure `build_*_modal()` functions in `server.py` and
  shown via the local `show_modal()` helper.
- Debugging is `print(...)` to the server console, not `logging`.
