# Interview Result Checker

English | [简体中文](README.zh-CN.md)

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Shiny](https://img.shields.io/badge/Shiny-for%20Python-0052CC)](https://shiny.posit.co/py/)
[![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Last commit](https://img.shields.io/github/last-commit/colinzyang/ShinyResultChecker)](https://github.com/colinzyang/ShinyResultChecker/commits/main)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A tiny [Shiny for Python](https://shiny.posit.co/py/) template for announcing
recruitment or interview results. Students enter their Student ID and get an
immediate answer; until the configured release time, the page shows a live
countdown and keeps the Check button disabled.

> **This repository is a community template.** The bundled CSV, QR code, and
> links are placeholders (`DEMO…` IDs, `example.com`). The full checklist for
> making it yours is in [Running a real event](#running-a-real-event).

## Features

- **Server-enforced release gate** — the Check button stays disabled until
  the release time, and the server independently rejects lookups made
  before it, so tweaking the browser can never unlock results early.
- **Forgiving ID matching** — IDs are trimmed and matched
  case-insensitively, and leading zeros are preserved (IDs are always read
  as text, never numbers).
- **Every outcome covered** — pass, not selected, unknown ID, and system
  errors each get their own modal.
- **Single CSV data source** — publish a new round by replacing one file; a
  missing or malformed file stops the app at startup instead of silently
  telling every student "ID Not Found".
- **Idle session reaping** — inactive sessions close automatically
  (`SESSION_IDLE_TIMEOUT_SECONDS`), so a metered host such as shinyapps.io
  does not burn hours on tabs parked on the countdown.
- **Zero third-party assets** — system fonts and an inline SVG icon; the
  page loads fully even when every CDN is unreachable.
- **Central configuration** — every piece of user-facing copy lives in
  [`result_checker/config.py`](result_checker/config.py).

## Quick start

Python 3.11+ (current unpinned `shiny`/`pandas` releases require 3.10/3.11
respectively; older stacks run on older Pythons):

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
shiny run app.py                 # → http://127.0.0.1:8000
```

Then try the example IDs from [`data/result.csv`](data/result.csv):

| Enter      | You get         | Why                                                        |
| ---------- | --------------- | ---------------------------------------------------------- |
| `DEMO001`  | ✅ Passed        | `Result` is `1`                                            |
| `demo004`  | ✅ Passed        | the row is stored lower-case — matching is case-insensitive |
| `000105`   | ✅ Passed        | leading zeros survive because IDs are read as text         |
| `DEMO006`  | ❌ Not selected  | `Result` is `0`                                            |
| `DEMO011`  | ❌ Not selected  | blank `Result` is treated as `0`                           |
| `DEMO012`  | ❌ Not selected  | non-numeric `Result` (`pending`) is treated as `0`         |
| `424242`   | ⚠️ ID Not Found  | any ID not present in the CSV                              |

## Running a real event

The checklist for announcing one round of results, from raw data to a live
app.

1. **Prepare the CSV.** Two columns with the `StudentID,Result` header; `1`
   means pass, everything else means not selected. Write the file directly
   from your source system — do **not** round-trip it through Excel, which
   rewrites long all-digit IDs in scientific notation (e.g. `510683…` →
   `5.10683E+17`) and strips leading zeros, silently breaking those
   students' lookups.
2. **Set the release time.** `RELEASE_AT` and `RELEASE_TIMEZONE` in
   `result_checker/config.py`. The countdown ends at that exact moment in
   every visitor's local time; set it slightly after your announced time
   (e.g. 12:00:30 for a "noon" announcement) to leave a small buffer.
3. **Rehearse locally.** Set `RELEASE_AT` a few minutes into the future and
   run `shiny run app.py`: watch the countdown tick, confirm the button
   unlocks on time, then try a pass ID, a fail ID, a made-up ID, and an
   empty input. Set the real time afterwards.
4. **Swap the placeholders.** Group-chat link, QR image, organisation name,
   tagline — all in `config.py` and `static/` (see
   [Customising](#customising)).
5. **(Optional) load-test.** Run [scripts/loadtest.py](scripts/loadtest.py)
   against a local instance if you want your own numbers (see
   [Performance & scaling](#performance--scaling)).
6. **Deploy to your own account** — see [Deploying](#deploying).
7. **Release day.** Don't edit `data/result.csv` and expect it to take
   effect: the CSV is read once at startup, so a data fix means a redeploy
   (about a minute). If you are close to the free-tier active-hours cap,
   watch *Account → Usage* in the dashboard.
8. **Afterwards.** The app sleeps on its own once traffic stops. For the
   next round, replace the CSV, bump `RELEASE_AT`, and redeploy the *same*
   app — the 5-application limit is per app, not per round.

## Deploying

The app deploys to any Shiny host. For managed hosting, use **your own
[shinyapps.io](https://www.shinyapps.io/) account** — this template is
community code with no server of its own, so every organiser deploys their
own copy (whether the free tier suffices for your event: see the capacity
report in [Performance & scaling](#performance--scaling)):

1. **Sign up** at <https://www.shinyapps.io> (the free tier is enough to
   try it).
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
under your own account and quota. The `rsconnect-python/` folder the CLI
creates holds local deployment records and is git-ignored, so your
credentials and deployment state never end up in the repository.
Alternatively, deploy to Posit Connect or any server with
`uvicorn app:app --workers N` (see [Performance & scaling](#performance--scaling)).

> Posit has announced that shinyapps.io will eventually consolidate into
> [Connect Cloud](https://connect.posit.cloud/); today both work, and
> existing apps are unaffected.

## How it works

The lifecycle in three lanes:

```text
startup    data/result.csv ─▶ result_checker/data.py ─▶ results_data
           (read once; indexed by normalised Student ID)

browser    result_checker/ui.py renders the page;
           static/js/countdown.js ticks down to RELEASE_AT and
           unlocks the Check button; static/css/styles.css styles it

on Check   result_checker/server.py:
           normalise the ID ─▶ enforce the release gate ─▶ look up
           results_data ─▶ answer with a modal
```

1. **Startup** — `data.py` reads the CSV once into a DataFrame indexed by
   normalised Student ID. A broken file raises immediately, and editing the
   CSV later requires a restart.
2. **Release gate** — `config.py` injects the timezone-aware `RELEASE_AT`
   into the page as `window.RELEASE_AT`; the countdown runs to that
   absolute moment. The server also checks the clock on every lookup, so
   the gate holds even if a visitor bypasses the client-side logic.
3. **Lookup** — the server normalises the entered ID (`.strip().upper()`),
   checks the DataFrame, and shows the modal built by the `build_*_modal()`
   functions in `server.py`.

**Result semantics:** only a numeric `1` means *passed*. Anything else —
`0`, blank, or non-numeric values — means *not selected*.

## Project structure

```text
.
├── app.py                     # entry point: App(app_ui, server, static_assets)
├── result_checker/            # the application package
│   ├── config.py              # release time, idle timeout, CSV path, all copy
│   ├── data.py                # load_results() → results_data (fails loudly)
│   ├── ui.py                  # app_ui: stylesheet link, release bootstrap, form
│   └── server.py              # server(): release gate, lookup, modal builders
├── data/
│   └── result.csv             # placeholder records (StudentID,Result)
├── static/                    # served at /static
│   ├── css/styles.css         # all styling, themed via :root variables
│   ├── js/countdown.js        # client-side countdown + button unlock
│   └── example-qr.png         # placeholder QR shown in the pass modal
├── scripts/
│   └── loadtest.py            # concurrent-session load test (dev only)
├── tests/                     # pytest unit suite (lookup, loader, modals)
├── requirements.txt           # runtime deps (shiny, pandas)
├── requirements-dev.txt       # dev-only deps (pytest, websockets)
├── README.md                  # English documentation
└── README.zh-CN.md            # Chinese documentation
```

## Customising

| To change…                    | Edit…                                                             |
| ----------------------------- | ----------------------------------------------------------------- |
| The results themselves        | `data/result.csv` — keep the `StudentID,Result` header            |
| The release time / timezone   | `RELEASE_AT` and `RELEASE_TIMEZONE` in `result_checker/config.py` |
| Idle session timeout          | `SESSION_IDLE_TIMEOUT_SECONDS` in `result_checker/config.py`      |
| Modal wording, date, link     | the constants in `result_checker/config.py`                       |
| The QR code                   | replace `static/example-qr.png` (or update the `src` in `server.py`) |
| Colours & fonts               | the `:root` custom properties in `static/css/styles.css`          |

For the full round-publishing workflow, see
[Running a real event](#running-a-real-event).

## Performance & scaling

The load profile is a *release stampede*: the whole audience arrives at
once, and each visitor performs a single in-memory lookup. That is close to
the ideal case for this design — the results table is loaded once at
startup and shared read-only by every session.

Measured with [scripts/loadtest.py](scripts/loadtest.py) (simulated sessions
speaking the real Shiny websocket protocol; single worker on a 2023 dev
machine):

| Concurrent sessions | All answered in | Latency (p50 / p95) | Server RAM      |
| ------------------- | --------------- | ------------------- | --------------- |
| 100                 | 0.20 s          | 34 / 43 ms          | ~108 KB/session |
| 300                 | 0.42 s          | 100 / 125 ms        | ~90 KB/session  |
| 1000                | 1.4 s           | 336 / 492 ms        | ~115 MB total   |

A single ~1 GB instance comfortably absorbs the whole audience checking at
once. To go wider on self-hosted deployments, run multiple workers — the
data is read-only and process-local, so workers scale linearly:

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

### Free-plan capacity report (shinyapps.io, theoretical)

On metered hosting, raw capacity is rarely the constraint — idle sessions
are (see [shinyapps.io active hours](https://www.shinyapps.io/#pricing)).
Combining the measurements above with the platform's published limits —
Free plan: **25 active hours/month, 5 applications, one default 1024 MB
"large" instance, no CPU guarantees** ([pricing](https://www.shinyapps.io/#pricing),
[instance docs](https://docs.posit.co/shinyapps.io/guide/applications/)):

| Resource      | Free-plan budget      | This app (measured)                          | Theoretical verdict                             |
| ------------- | --------------------- | -------------------------------------------- | ------------------------------------------------ |
| Memory        | 1,024 MB per instance | ~111 MB base + ~0.1 MB per session           | ceiling ≈ 7,000 parked sessions; 1,000–2,000 stays sub-second |
| Concurrency   | one instance (Basic plan adds more) | 1,000 clicks answered in 1.4 s | a whole department can check at once |
| Active hours  | 25 h per month        | ~1–1.5 h per event with the 600 s reaper     | ≈ 15–20 release events per month                |

Reading notes:

- **Active hours** are hours an instance is up, including a 15-minute idle
  drain *after the last connection closes* (a 15-minute single-user visit
  costs 0.5 active hours). With the reaper at its 600 s default, one event
  costs roughly: traffic window + ≤10 min reaper tail + 15 min platform
  idle timeout. Without the reaper, a single "students park the tab all
  morning" event can burn 3–4 hours on its own.
- Exceeding 25 hours on the Free plan **suspends all your apps until the
  next monthly cycle** — plan the calendar, don't discover this on
  announcement day.
- Latency figures were measured on a 2023 dev machine; hosted CPUs are
  unspecified and typically slower, so treat RTTs as optimistic bounds. The
  memory-per-session figure (~0.1 MB) transfers directly.
- These are estimates from a single-worker measurement model, not a
  guarantee of platform behaviour; re-run `scripts/loadtest.py` against a
  staging deployment if you need confidence for a large event.

## Development

```bash
pip install -r requirements-dev.txt
pytest            # 23 unit tests: lookup contract, loader fail-fast, modals
```

[CI](https://github.com/colinzyang/ShinyResultChecker/actions) runs the
suite on every push and pull request. For concurrency behaviour, use
[scripts/loadtest.py](scripts/loadtest.py) against a local run (see
[Performance & scaling](#performance--scaling)).

## Known limitations

- **Results are enumerable by scripted lookups.** Student IDs are
  low-entropy (short numeric strings) and the lookup endpoint answers any
  ID after release, so a determined visitor could brute-force the full pass
  list. This is inherent to public ID-based lookup; rate limiting or
  per-student random lookup codes would mitigate it but were deliberately
  left out to keep the template minimal.
- Data edits require a restart or redeploy — the CSV is read once at import
  time.
- The release gate trusts the server clock; a wrong clock opens the gate at
  the wrong instant (NTP-synced hosts are fine).
- Idle sessions close after `SESSION_IDLE_TIMEOUT_SECONDS`; a returning
  visitor sees Shiny's reconnect prompt and needs to reload the page.
- The result is delivered as rendered modal HTML over the websocket — a
  devtools-savvy student can only read their *own* result, since the CSV
  itself never leaves the server.

## License

Released under the [MIT License](LICENSE) — you are free to use, modify, and
redistribute this template, including for your own events, as long as the
license notice is preserved.
