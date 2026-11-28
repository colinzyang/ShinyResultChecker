"""Server logic for the Interview Result Checker.

The server side is intentionally small: a single reactive effect reacts to
the Check button, normalises the entered ID, looks it up in the DataFrame
that ``data.py`` loaded at startup, and answers with a modal. All wording
comes from ``config.py``, so this module contains logic only.
"""

import asyncio
from datetime import datetime
from typing import Optional

import pandas as pd
from htmltools import Tag
from shiny import Inputs, Outputs, Session, reactive, ui

from .config import (
    ANNOUNCEMENT_DATE,
    EMPTY_INPUT_MESSAGE,
    ERROR_PREFIX,
    GROUP_CHAT_URL,
    GROUP_LINK_TEXT,
    NOT_FOUND_HINT,
    NOT_FOUND_TITLE,
    NOT_RELEASED_BODY,
    NOT_RELEASED_TITLE,
    NOT_SELECTED_BODY,
    NOT_SELECTED_TITLE,
    PASS_BODY,
    PASS_TITLE,
    RELEASE_AT,
    SESSION_IDLE_TIMEOUT_SECONDS,
    TAGLINE,
)
from .data import results_data


def lookup_result(student_id: str) -> Optional[int]:
    """Return the Result code for a known Student ID, or None if unknown.

    ``1`` means "passed"; any other value means "not selected". If the CSV
    accidentally contains duplicate IDs, ``.loc`` returns a DataFrame instead
    of a Series -- the first row then wins, which keeps the lookup
    deterministic.
    """
    if student_id not in results_data.index:
        return None

    record = results_data.loc[student_id]
    if isinstance(record, pd.DataFrame):  # duplicate ID rows
        return int(record.iloc[0]["Result"])
    return int(record["Result"])


# ---------------------------------------------------------------------------
# Modal builders -- one pure function per outcome, all copy from config.py.
# ---------------------------------------------------------------------------


def build_pass_modal() -> Tag:
    """The "you passed" modal: congratulations copy, invite link, and QR code."""
    return ui.div(
        ui.h1(PASS_TITLE, class_="modal-result-title"),
        ui.p(PASS_BODY, class_="modal-body-text"),
        ui.br(),
        # Link out to the group chat. GROUP_CHAT_URL is an EXAMPLE placeholder
        # (https://example.com/) -- point it at your real invite link.
        ui.div(
            ui.a(
                GROUP_LINK_TEXT,
                href=GROUP_CHAT_URL,
                target="_blank",  # open in a new tab
                class_="modal-link",
            ),
            class_="modal-link-block",
        ),
        # QR code for the same group chat, served from static/. Replace
        # static/example-qr.png with your own image to reuse this element.
        ui.img(
            src="/static/example-qr.png",
            alt="Group chat QR code (example)",
            class_="modal-qr",
        ),
        ui.p(ui.strong(TAGLINE), class_="modal-tagline modal-tagline--accent"),
        ui.p(ANNOUNCEMENT_DATE, class_="modal-date"),
    )


def build_not_selected_modal() -> Tag:
    """The "not selected" modal: a respectful, encouraging rejection."""
    return ui.div(
        ui.h3(NOT_SELECTED_TITLE, class_="modal-result-heading"),
        ui.p(NOT_SELECTED_BODY, class_="modal-body-text"),
        ui.br(),
        ui.p(ui.strong(TAGLINE), class_="modal-tagline modal-tagline--dark"),
        ui.p(ANNOUNCEMENT_DATE, class_="modal-date"),
    )


def build_not_released_modal() -> Tag:
    """The "too early" modal, shown when the server-side release gate trips."""
    return ui.div(
        ui.h3(NOT_RELEASED_TITLE),
        ui.p(NOT_RELEASED_BODY),
        class_="modal-centered",
    )


def build_not_found_modal(student_id: str) -> Tag:
    """The "unknown ID" modal, echoing back the ID the visitor typed."""
    return ui.div(
        # Inline warning triangle (no Font Awesome CDN dependency). Coloured
        # via the CSS `color` on .modal-alert-icon; see styles.css.
        ui.HTML(
            '<svg class="modal-alert-icon" viewBox="0 0 24 24" role="img" '
            'aria-label="Warning">'
            '<path d="M12 2.5 23 21.5H1Z" fill="currentColor"/>'
            '<rect x="11" y="9" width="2" height="7" rx="1" fill="#fff"/>'
            '<circle cx="12" cy="19" r="1.3" fill="#fff"/>'
            "</svg>"
        ),
        ui.h3(NOT_FOUND_TITLE),
        ui.p(f'No results found for "{student_id}".'),
        ui.p(NOT_FOUND_HINT),
        class_="modal-centered",
    )


def build_error_modal(message: str) -> Tag:
    """Fallback modal shown if the lookup itself raises."""
    return ui.div(f"{ERROR_PREFIX}{message}", class_="modal-error")


# ---------------------------------------------------------------------------
# The Shiny server function.
# ---------------------------------------------------------------------------


def server(input: Inputs, output: Outputs, session: Session) -> None:
    """Handle the Check button: normalise the ID and show the right modal."""

    def show_modal(content) -> None:
        """Show ``content`` in the standard dismissible modal."""
        ui.modal_show(
            ui.modal(
                content,
                title=None,
                footer=ui.modal_button("Close"),
                easy_close=True,
                fade=True,
            )
        )

    # --- Idle session reaper ---------------------------------------------
    #
    # Every open tab holds a websocket session, which keeps burning metered
    # hosting (e.g. shinyapps.io active hours) for as long as the tab stays
    # open -- even if the visitor walked away minutes ago. The reaper closes
    # the session after SESSION_IDLE_TIMEOUT_SECONDS without activity; any
    # Check click re-arms the timer. The visitor just reloads if they come
    # back and want to check another ID.

    _idle_close_task: Optional[asyncio.Task] = None

    async def _close_after_idle() -> None:
        await asyncio.sleep(SESSION_IDLE_TIMEOUT_SECONDS)
        print(f"DEBUG: Closing idle session {session.id} after "
              f"{SESSION_IDLE_TIMEOUT_SECONDS}s of inactivity.")
        await session.close()

    def arm_idle_timer() -> None:
        """(Re)start the idle countdown for this session."""
        nonlocal _idle_close_task
        if not SESSION_IDLE_TIMEOUT_SECONDS:
            return  # reaper disabled in config
        if _idle_close_task is not None:
            _idle_close_task.cancel()
        _idle_close_task = asyncio.create_task(_close_after_idle())

    arm_idle_timer()

    # --- Lookup handler ----------------------------------------------------

    # Side-effect handler for the Check button. ignore_none=True skips the
    # artificial initial "click" Shiny synthesises when a session starts, so
    # the handler reacts only to real user clicks.
    @reactive.effect
    @reactive.event(input.checkButton, ignore_none=True)
    def handle_check_click() -> None:
        print("DEBUG: Button clicked.")
        arm_idle_timer()  # the visitor is still here -- extend the session

        # Normalise input exactly the way the loader does (trim + upper-case);
        # otherwise the index membership test below misses valid IDs.
        student_id = input.idInput().strip().upper()

        if not student_id:
            show_modal(ui.div(EMPTY_INPUT_MESSAGE, class_="modal-centered"))
            return

        # Server-side release gate. The browser countdown is cosmetic; this
        # check is what actually holds the results until RELEASE_AT. It uses
        # the server clock and the timezone-aware RELEASE_AT, so it cannot be
        # bypassed by tweaking the client (e.g. enabling the button in
        # devtools or faking the system clock).
        if datetime.now(RELEASE_AT.tzinfo) < RELEASE_AT:
            print(f"DEBUG: Lookup of {student_id} attempted before release.")
            show_modal(build_not_released_modal())
            return

        try:
            result = lookup_result(student_id)

            if result is None:
                print(f"DEBUG: ID {student_id} NOT found.")
                show_modal(build_not_found_modal(student_id))
                return

            print(f"DEBUG: ID {student_id} found. Result: {result}")
            if result == 1:
                show_modal(build_pass_modal())
            else:
                show_modal(build_not_selected_modal())

        except Exception as exc:
            # Keep the app alive whatever the lookup raised; surface the
            # message to both the user and the server console.
            print(f"ERROR: {exc}")
            show_modal(build_error_modal(str(exc)))
