"""Streamlit AppTest smoke and interaction tests for app.py."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_renders_without_exceptions() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception
    # 4 filter selectboxes: Region, Counterparty type, Product, Counterparty
    assert len(at.selectbox) == 4
    # 5 KPI cards + toolbar + scope + trade banner rendered via markdown
    assert len(at.markdown) >= 8


def test_next_snapshot_and_restart_buttons() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception

    next_btn = next(b for b in at.button if b.label == "Next snapshot →")
    next_btn.click().run()
    assert not at.exception
    assert at.session_state["tick"] == 1

    restart_btn = next(b for b in at.button if b.label == "Restart")
    restart_btn.click().run()
    assert not at.exception
    assert at.session_state["tick"] == 0


def test_filter_selection_updates_state() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception

    region_sb = next(sb for sb in at.selectbox if sb.label == "Region")
    region_sb.select("EMEA").run()
    assert not at.exception
    assert at.session_state["filter_region"] == "EMEA"
