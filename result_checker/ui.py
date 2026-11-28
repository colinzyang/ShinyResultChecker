"""Page layout for the Interview Result Checker.

Declares everything the browser renders on first paint: the CDN font and
icon links, the app stylesheet, the release-time bootstrap script, the
countdown, and the ID lookup form. The result modals are *not* part of this
layout -- they are built on demand by ``server.py``.

Styling lives in ``static/css/styles.css`` and the countdown logic in
``static/js/countdown.js``; both are served from the ``/static`` mount that
``app.py`` wires up.
"""

from shiny import ui

from .config import APP_TITLE, RELEASE_AT

app_ui = ui.page_fluid(
    ui.tags.head(
        # App stylesheet, served from static/ (see app.py's static_assets).
        # Fonts are the system serif stack (set in styles.css) and the modal
        # icon is an inline SVG, so the page loads zero third-party assets
        # and never blocks on an unreachable CDN.
        ui.tags.link(rel="stylesheet", href="/static/css/styles.css"),
        # Expose the release instant to the browser as a timezone-aware ISO
        # 8601 string; countdown.js reads it on load. ui.HTML keeps the
        # generated <script> content from being HTML-escaped.
        ui.tags.script(ui.HTML(f"window.RELEASE_AT = '{RELEASE_AT.isoformat()}';")),
        # Countdown and release gate that unlocks the Check button.
        ui.tags.script(src="/static/js/countdown.js"),
    ),
    ui.div(
        ui.h1(APP_TITLE),
        # Countdown block: visible until RELEASE_AT, then hidden by
        # countdown.js, which also unlocks the Check button below.
        ui.div(
            ui.h2("Results will be announced in:"),
            ui.div(
                ui.tags.span(ui.tags.span("00", id="days"), " days", class_="countdown-item"),
                ui.tags.span(ui.tags.span("00", id="hours"), " hrs", class_="countdown-item"),
                ui.tags.span(ui.tags.span("00", id="minutes"), " min", class_="countdown-item"),
                ui.tags.span(ui.tags.span("00", id="seconds"), " sec", class_="countdown-item"),
                id="countdown-timer",
            ),
            id="countdown-wrapper",
        ),
        # Lookup form. The button starts disabled and is enabled by
        # countdown.js the moment the countdown finishes.
        ui.div(
            ui.p("Enter your Student ID to check:"),
            ui.input_text("idInput", label="", placeholder="Enter your Student ID"),
            ui.input_action_button("checkButton", "Check", disabled=True),
            class_="query-section",
        ),
        class_="container",
    ),
)
