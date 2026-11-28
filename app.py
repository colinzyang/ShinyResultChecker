"""Interview Result Checker -- a Shiny for Python template app.

Students enter their Student ID and learn whether they passed an interview
round. Until the configured release instant the page shows a countdown and
keeps the lookup button disabled; afterwards the lookup answers with a
pass / not-selected / not-found modal.

This file is only the entry point. Layout, server logic, configuration, and
data loading live in the ``result_checker`` package, and the browser-side
assets in ``static/`` -- see README.md for the full map. Run with:

    shiny run app.py
"""

from pathlib import Path

from shiny import App

from result_checker.server import server
from result_checker.ui import app_ui

# Serve static/ at the /static URL prefix (styles.css, countdown.js, the
# example QR). Uses the path of *this file*, not the current working
# directory, so the mount also resolves on hosted servers.
app = App(
    app_ui,
    server,
    static_assets={"/static": Path(__file__).parent / "static"},
)
