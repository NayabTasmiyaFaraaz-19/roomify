"""Processing screen showing current workflow status and remaining gaps."""

import streamlit as st

from roomify_ai.ui.messages import show_phase_notice


show_phase_notice()
st.title("Processing")
st.write("This page shows which stages are implemented and which remain planned.")

steps = [
    "Validate and prepare the room photo",
    "Analyze visible room details",
    "Create a local text design concept",
    "Optionally generate hosted AI image variations (free quota)",
    "Prepare local recommendations and budget guidance",
]
room_upload = st.session_state.get("room_upload")
room_analysis = st.session_state.get("room_analysis")
design_brief = st.session_state.get("design_brief")
room_redesigns = st.session_state.get("room_redesigns")
recommendations = st.session_state.get("recommendations")
for number, label in enumerate(steps, start=1):
    with st.container(border=True):
        st.markdown(f"**Step {number}: {label}**")
        if number == 1 and room_upload is not None:
            st.success(f"Complete — photo validated and saved locally ({room_upload.upload_id}).")
        elif number == 2 and room_upload is not None and room_analysis and room_analysis.get("upload_id") == room_upload.upload_id:
            st.success("Complete — visible room observations are available in this session.")
        elif number == 3 and room_upload is not None and design_brief and design_brief.get("upload_id") == room_upload.upload_id:
            st.success("Complete — a local text concept is available in this session.")
        elif number == 4 and room_upload is not None and room_redesigns and room_redesigns.get("upload_id") == room_upload.upload_id and room_redesigns["result"].concepts:
            st.success(f"Complete — {len(room_redesigns['result'].concepts)} hosted image variation(s) are available in this session.")
        elif number == 5 and room_upload is not None and recommendations and recommendations.get("upload_id") == room_upload.upload_id:
            st.success("Complete — local suggestions and illustrative budget allocations are available.")
        elif number == 4:
            st.caption("Optional — generate from New design after reviewing and accepting the photo transfer notice.")
        elif number in (1, 2, 3, 5):
            start_page = "Recommendations and budget" if number == 5 else "New design"
            st.caption(f"Available — start this step on the {start_page} page.")
        else:
            st.caption("Planned — not implemented yet")

st.info(
    "Gemini analysis has separate consent. Image variations use a public Hugging Face Space, require photo-transfer consent, and may be unavailable when its free quota is busy or exhausted. No paid fallback is configured.",
    title="Current workflow limits",
)
