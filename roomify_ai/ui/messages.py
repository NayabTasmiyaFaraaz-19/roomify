"""Shared status messages for the Streamlit placeholder screens."""

import streamlit as st


def show_phase_notice() -> None:
    """Make the current prototype capabilities clear on each screen."""
    st.caption(
        "Phase 9 prototype — local photo handling, consent-gated Gemini analysis, local text guidance, SQLite history, and PDF reports are available; "
        "other workflow modules may still be placeholders."
    )
