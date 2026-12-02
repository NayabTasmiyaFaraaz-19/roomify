"""Roomify AI home screen."""

import streamlit as st

from roomify_ai.ui.messages import show_phase_notice


show_phase_notice()
st.title("Roomify AI")
st.subheader("Smart Interior Design and Visualization Using AI")
st.write(
    "Plan an interior concept from a room photograph, a design theme, and "
    "your budget. This prototype is building the workflow one phase at a time."
)

if st.button("Start a design", type="primary", icon=":material/arrow_forward:"):
    st.switch_page("app_pages/new_design.py")

st.markdown("### How the planned workflow works")
step1, step2, step3 = st.columns(3)
with step1:
    with st.container(border=True):
        st.subheader("1. Describe the room")
        st.write("Provide a room photo and optional notes.")
with step2:
    with st.container(border=True):
        st.subheader("2. Set preferences")
        st.write("Choose a design theme and enter an approximate budget.")
with step3:
    with st.container(border=True):
        st.subheader("3. Review a concept")
        st.write("Review the local text concept and optional generated image variations.")

st.info(
    "Photo validation, consent-gated Gemini room analysis, and a local text concept are available. Optional redesign images use a free hosted model with a small shared quota; no paid image fallback is used. "
    "Saved history and local PDF reports are available; detailed price estimates remain under development.",
    title="Development status",
)
st.caption(
    "Future images are concepts, not architectural drawings. Measurements and "
    "costs will be approximate unless verified information is supplied."
)
