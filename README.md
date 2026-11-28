# Interview Result Checker

English | [简体中文](README.zh-CN.md)

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Shiny](https://img.shields.io/badge/Shiny-for%20Python-0052CC)](https://shiny.posit.co/py/)
[![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Last commit](https://img.shields.io/github/last-commit/colinzyang/ShinyResultChecker)](https://github.com/colinzyang/ShinyResultChecker/commits/main)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A tiny [Shiny for Python](https://shiny.posit.co/py/) template for announcing
recruitment or interview results. Students enter their Student ID and receive
a modal telling them whether they passed; until the configured release time
the page shows a live countdown and keeps the lookup button disabled.

> **This repository is a community template.** The bundled CSV, QR code, and
> links are placeholders (`DEMO…` IDs, `example.com`). Swap in your own data
> before going live — see [Customising](#customising).

## Features

- **Countdown gate, enforced server-side** — the Check button stays disabled
  until the configured release instant; the server independently rejects
  lookups before that moment, so tweaking the browser cannot unlock results
  early.
- **Forgiving ID matching** — IDs are trimmed and matched case-insensitively,
  and leading zeros are preserved (IDs are read as text, never numbers).
- **Four outcomes** — pass, not selected, ID not found, and an error modal.
- **Single CSV data source** — publish a new round by replacing one file; a
  missing or malformed file stops the app at startup instead of silently
  telling every student "ID Not Found".
- **Idle session reaping** — inactive sessions close automatically, so a
  metered host (e.g. shinyapps.io) does not burn hours on parked countdown
  tabs.
- **Zero third-party assets** — system fonts and an inline SVG icon; the page
  loads fully even if every CDN is unreachable.
- **Central configuration** — every piece of user-facing copy lives in
  [`result_checker/config.py`](result_checker/config.py).

## Quick start

Python 3.11+ (the current unpinned `shiny`/`pandas` releases require 3.10/3.11 respectively; older stacks run on older Pythons):

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
shiny run app.py                 # → http://127.0.0.1:8000
```

Then try the example IDs in [`data/result.csv`](data/result.csv):

| Enter      | You get        | Why                                                        |
| ---------- | -------------- | ---------------------------------------------------------- |
| `DEMO001`  | ✅ Passed       | `Result` is `1`                                            |
| `demo004`  | ✅ Passed       | the row is stored lower-case — matching is case-insensitive |
| `000105`   | ✅ Passed       | leading zeros survive because IDs are read as text         |
| `DEMO006`  | ❌ Not selected | `Result` is `0`                                            |
| `DEMO011`  | ❌ Not selected | blank `Result` is treated as `0`                           |
| `DEMO012`  | ❌ Not selected | non-numeric `Result` (`pending`) is treated as `0`         |
| `424242`   | ⚠️ ID Not Found | any ID not present in the CSV                              |

## How it works

```text
data/result.csv ──▶ result_checker/data.py ──▶ results_data (loaded once at startup)
                                                      │
browser ──▶ result_checker/ui.py (layout) ──▶ result_checker/server.py
            static/css/styles.css                 │  normalises the ID, looks it up,
            static/js/countdown.js                 └─ answers with a modal
```

1. **Startup** — `result_checker/data.py` reads the CSV once into a DataFrame
   indexed by normalised Student ID. A broken file raises at startup; editing
   the CSV requires a restart.
2. **Release gate** — `RELEASE_AT` (timezone-aware, see
   `RELEASE_TIMEZONE`) from `config.py` is injected into the page as
   `window.RELEASE_AT`; `static/js/countdown.js` counts down to that absolute
   instant, then hides the countdown and enables the Check button. The server
   *also* checks the clock on every lookup, so the gate holds even if a
   visitor bypasses the client-side logic.
3. **Lookup** — the server normalises the entered ID (`.strip().upper()`),
   checks the DataFrame, and shows the matching modal built by the
   `build_*_modal()` functions in `server.py`.

**Result semantics:** only a numeric `1` means *passed*. Anything else — `0`,
blank, or non-numeric values — means *not selected*.

## Project structure

```text
.
├── app.py                     # entry point: App(app_ui, server, static_assets)
├── result_checker/            # the application package
│   ├── config.py              # release instant, idle timeout, CSV path, all copy
│   ├── data.py                # load_results() → results_data (fails loudly)
│   ├── ui.py                  # app_ui: stylesheet, release bootstrap, form
│   └── server.py              # server(): release gate, lookup, modal builders
├── data/
│   └── result.csv             # placeholder records (StudentID,Result)
├── static/                    # served at /static
│   ├── css/styles.css         # all styling, themed via :root variables
│   ├── js/countdown.js        # client-side countdown + button unlock
│   └── example-qr.png         # placeholder QR shown in the pass modal
├── scripts/
│   └── loadtest.py            # concurrent-session load test (dev only)
├── requirements.txt           # runtime deps (shiny, pandas)
├── requirements-dev.txt       # dev-only deps (websockets, for loadtest)
├── README.md                  # English documentation
└── README.zh-CN.md            # Chinese documentation
```

## Customising

| To change…                    | Edit…                                                              |
| ----------------------------- | ------------------------------------------------------------------ |
| The results themselves        | `data/result.csv` — keep the `StudentID,Result` header             |
| The release time / timezone   | `RELEASE_AT` and `RELEASE_TIMEZONE` in `result_checker/config.py`  |
| Idle session timeout          | `SESSION_IDLE_TIMEOUT_SECONDS` in `result_checker/config.py`       |
| Modal wording, date, link     | the constants in `result_checker/config.py`                        |
| The QR code                   | replace `static/example-qr.png` (or update the `src` in `server.py`) |
| Colours & fonts               | the `:root` custom properties in `static/css/styles.css`           |

To publish a new round of results: replace `data/result.csv`, set `RELEASE_AT`
to the new announcement time, and redeploy.

## Performance & scaling

The load profile is a *release stampede*: everyone arrives at the same
moment, each performing one in-memory lookup. That is close to the ideal
case for this design — the results table is loaded once at startup and
shared read-only by every session.

Measured with [scripts/loadtest.py](scripts/loadtest.py) (simulated sessions
speaking the real Shiny websocket protocol, single worker on a 2023 dev
machine):

| Concurrent sessions | All answered in | Latency (p50 / p95) | Server RAM        |
| ------------------- | --------------- | ------------------- | ----------------- |
| 100                 | 0.20 s          | 34 / 43 ms          | ~108 KB/session   |
| 300                 | 0.42 s          | 100 / 125 ms        | ~90 KB/session    |
| 1000                | 1.4 s           | 336 / 492 ms        | ~115 MB total     |

A single ~1 GB instance comfortably survives the whole audience checking at
once. To go wider (self-hosted deployments), run multiple workers — the data
is process-local and read-only, so workers scale linearly:

```bash
.venv/bin/uvicorn app:app --host 0.0.0.0 --port 8000 --workers 4
```

Re-run the numbers yourself:

```bash
pip install -r requirements-dev.txt
.venv/bin/shiny run app.py &                    # start the server
PID=$(lsof -ti tcp:8000 -sTCP:LISTEN)           # find its PID
.venv/bin/python scripts/loadtest.py --n 300 --pid $PID
```

On metered hosting, capacity is rarely the constraint — *idle* sessions are
(see [shinyapps.io active hours](https://www.shinyapps.io/#pricing)). This
template mitigates that with the idle session reaper above; the nuclear
option is hosting the countdown page as a static site and pointing it at the
app only at release time, so no Shiny sessions exist before the stampede.

## Deploying

The app deploys to any Shiny host. For the hosted option use **your own
[shinyapps.io](https://www.shinyapps.io/) account** — this template is
community code with no server of its own, so every organiser deploys their
own copy:

1. **Sign up** at <https://www.shinyapps.io> (a free tier is enough to try
   it; check the [pricing](https://www.shinyapps.io/#pricing) for real
   announcement-day traffic).
2. **Get your credentials**: in the portal, open *Account → Tokens* and
   create a token/secret pair.
3. **Authenticate and deploy** from the repository root:

   ```bash
   pip install rsconnect-python
   rsconnect add --name my-shinyapps \
       --account <your-account-name> \
       --token <your-token> --secret <your-secret>
   rsconnect deploy shiny .
   ```

Your app then lives at `https://<your-account>.shinyapps.io/<app-name>/`,
under *your* account and quota.

The `rsconnect-python/` folder the CLI creates holds local deployment
records (account name, app id) and is git-ignored, so your credentials and
deployment state never end up in the repository. Alternatively, deploy to
Posit Connect or any server with `uvicorn app:app --workers N` (see
[Performance & scaling](#performance--scaling)).

## Known limitations

- The CSV is read once at import time; data edits need a restart or redeploy.
- The release gate trusts the server clock. If the server clock is wrong,
  the gate opens at the wrong instant (NTP-synced hosts are fine).
- Idle sessions are closed after `SESSION_IDLE_TIMEOUT_SECONDS`; a visitor
  who returns later and clicks again will see Shiny's reconnect prompt and
  needs to reload the page.
- The lookup result is delivered over the websocket as rendered modal HTML —
  a devtools-savvy student can only read their *own* result, since the CSV
  itself never leaves the server.

## License

Released under the [MIT License](LICENSE) — you are free to use, modify, and
redistribute this template, including for your own events, as long as the
license notice is preserved.

