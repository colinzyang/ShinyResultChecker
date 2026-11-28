"""Central configuration for the Interview Result Checker.

Every value an organiser might want to change before announcing their own
results lives in this module: the release instant, the CSV location, and all
user-facing copy. The rest of the app imports constants from here, so
re-using the template for your own event never requires touching logic.
"""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

# ---------------------------------------------------------------------------
# Release time
# ---------------------------------------------------------------------------

# Timezone the RELEASE_AT wall-clock below is expressed in. Change it to your
# event's timezone (any IANA name, e.g. "Europe/London" or "UTC").
RELEASE_TIMEZONE = ZoneInfo("Asia/Shanghai")

# The instant the results go live.
#
# * The browser countdown (static/js/countdown.js) ticks down to this
#   absolute instant and then unlocks the Check button. Every visitor's
#   countdown ends at the same moment, displayed in their local time.
# * The SERVER also enforces this instant (see the release gate in
#   server.py): lookups before it are rejected no matter what the browser
#   does.
#
# EXAMPLE VALUE: this bundled date is intentionally in the past so anyone
# running the demo starts with an unlocked checker. Set a future datetime to
# preview the countdown, and set your real release time before deploying.
RELEASE_AT = datetime(2025, 12, 1, 12, 0, 0, tzinfo=RELEASE_TIMEZONE)

# Short date printed at the bottom of the result modals. Derived from
# RELEASE_AT so the two can never drift apart.
ANNOUNCEMENT_DATE = RELEASE_AT.strftime("%Y/%m/%d")

# ---------------------------------------------------------------------------
# Hosting cost control
# ---------------------------------------------------------------------------

# Seconds of inactivity before the server closes a visitor's session.
#
# Every open browser tab holds a live websocket session, and on metered hosts
# such as shinyapps.io those idle sessions keep burning "active hours" -- a
# student who opens the page in the morning and waits for a noon release
# costs hours, not seconds. After this timeout the session (not the browser
# tab) is closed; the visitor simply reloads if they want to check again.
# Set to 0 to disable the reaper entirely.
SESSION_IDLE_TIMEOUT_SECONDS = 600

# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

# Absolute path to the results table. It is resolved relative to this file
# rather than the current working directory, so `shiny run app.py` works from
# any folder and the path still resolves on hosted servers (shinyapps.io etc.).
REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_FILE_PATH = REPO_ROOT / "data" / "result.csv"

# ---------------------------------------------------------------------------
# User-facing copy
# ---------------------------------------------------------------------------

APP_TITLE = "Interview Result Checker"

# --- Shown in the "passed" modal -------------------------------------------

PASS_TITLE = "Congratulations!"
PASS_BODY = (
    "In celebration of your outstanding excellence, and after considering "
    "your academic ability comprehensively, we are pleased to inform you that "
    "you have passed the first round interview. Please join the group chat "
    "below; information about the second round interview will be shared "
    "there. Thank you for your cooperation."
)

# EXAMPLE placeholder -- replace with your own group-chat invite link.
GROUP_CHAT_URL = "https://example.com/"
GROUP_LINK_TEXT = "Click here to join the group"

# --- Shared by both result modals -------------------------------------------

TAGLINE = "You are the heart of this community."

# --- Shown in the "not selected" modal ---------------------------------------

# EXAMPLE placeholder -- your club, team, or society's name.
ORGANIZATION_NAME = "the Example Club"

NOT_SELECTED_TITLE = "Interview Result"
NOT_SELECTED_BODY = (
    "Thank you for participating in the recruitment process for "
    f"{ORGANIZATION_NAME}. After careful evaluation, we regret to inform you "
    "that you were not selected to proceed to the next stage this year. "
    "However, this decision does not take away from the talent you have shown "
    "during the interview. We were impressed by your enthusiasm and unique "
    "strengths, and we highly encourage you to apply again in the next "
    "recruitment cycle. We hope to see you again in the future."
)

# --- Shown for pre-release lookups (server-side gate) ------------------------

NOT_RELEASED_TITLE = "Results Not Yet Available"
NOT_RELEASED_BODY = (
    f"The results will be released at {RELEASE_AT:%Y-%m-%d %H:%M} "
    f"({RELEASE_TIMEZONE.key} time). The checker unlocks automatically at "
    "that moment -- please check back then."
)

# --- Shown for unknown IDs, empty input, and lookup failures -----------------

NOT_FOUND_TITLE = "ID Not Found"
NOT_FOUND_HINT = "Please check if the ID is correct."

EMPTY_INPUT_MESSAGE = "Please enter your Student ID!"

ERROR_PREFIX = "System Error: "
