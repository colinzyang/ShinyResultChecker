"""Unit tests for configuration invariants and the modal builders.

The timezone-awareness checks guard a real failure mode: a naive RELEASE_AT
would make the server-side gate raise ``TypeError: can't compare offset-naive
and offset-aware datetimes`` on the first lookup after release.
"""

from datetime import datetime

from result_checker import config
from result_checker.server import (
    build_error_modal,
    build_not_found_modal,
    build_not_released_modal,
    build_not_selected_modal,
    build_pass_modal,
)


def test_release_at_is_timezone_aware() -> None:
    assert config.RELEASE_AT.tzinfo is not None
    assert config.RELEASE_AT.tzinfo is config.RELEASE_TIMEZONE


def test_gate_comparison_is_valid() -> None:
    # Mirrors the exact expression in server.handle_check_click; must not
    # raise regardless of the server's local timezone.
    assert isinstance(
        datetime.now(config.RELEASE_AT.tzinfo) < config.RELEASE_AT, bool
    )


def test_announcement_date_follows_release_at() -> None:
    assert config.ANNOUNCEMENT_DATE == config.RELEASE_AT.strftime("%Y/%m/%d")


def test_idle_timeout_is_non_negative() -> None:
    assert config.SESSION_IDLE_TIMEOUT_SECONDS >= 0


# --- Modal builders ----------------------------------------------------------


def test_pass_modal_contains_invite_link_and_qr() -> None:
    html = str(build_pass_modal())
    assert config.GROUP_CHAT_URL in html
    assert "/static/example-qr.png" in html
    assert config.PASS_TITLE in html


def test_not_selected_modal_uses_org_name() -> None:
    html = str(build_not_selected_modal())
    assert config.ORGANIZATION_NAME in html
    assert config.NOT_SELECTED_TITLE in html


def test_not_found_modal_echoes_the_id() -> None:
    html = str(build_not_found_modal("999XYZ"))
    assert "999XYZ" in html
    assert "Warning" in html  # the inline SVG's aria-label


def test_not_released_modal_mentions_release_time() -> None:
    html = str(build_not_released_modal())
    assert config.RELEASE_AT.strftime("%Y-%m-%d %H:%M") in html


def test_error_modal_prefixes_message() -> None:
    assert config.ERROR_PREFIX in str(build_error_modal("boom"))
