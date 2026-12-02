"""Show the room photo beside the locally generated text concept."""

import streamlit as st

from roomify_ai.ui.messages import show_phase_notice


show_phase_notice()
st.title("Design comparison")
room_upload = st.session_state.get("room_upload")
draft_preferences = st.session_state.get("draft_preferences")
stored_brief = st.session_state.get("design_brief")
brief_is_current = bool(
    room_upload is not None
    and draft_preferences is not None
    and stored_brief
    and stored_brief.get("upload_id") == room_upload.upload_id
    and stored_brief.get("preferences") == draft_preferences
)

if room_upload is None:
    st.info("No room photo is available in this session. Upload and validate a photo on the New design page.")
elif brief_is_current:
    brief = stored_brief["result"]
    left, right = st.columns([1, 1])
    with left:
        with st.container(border=True):
            st.subheader("Original room")
            st.image(room_upload.preview_bytes, alt="Original validated room photo", width="stretch")
    with right:
        with st.container(border=True):
            st.subheader("Local text concept")
            st.markdown(f"### {brief.title}")
            st.write(brief.room_context)
            st.markdown("**Direction**")
            st.write(brief.design_direction)
            st.markdown("**Palette**")
            st.write(" · ".join(brief.palette))
            st.markdown("**Furniture and storage**")
            for item in brief.furniture:
                st.markdown(f"- {item}")
            st.markdown("**Lighting**")
            for item in brief.lighting:
                st.markdown(f"- {item}")
            st.markdown("**Finishes and decor**")
            for item in brief.finishes_and_decor:
                st.markdown(f"- {item}")
            st.markdown("**Budget note**")
            st.write(brief.budget_note)
            if brief.user_instructions:
                st.markdown("**Your instructions**")
                st.write(brief.user_instructions)
            st.caption(" · ".join(brief.limitations))
else:
    st.info("A current text concept is not available. On the New design page, save preferences and create the free text concept.")

st.caption(
    "Text guidance is generated from a fixed local template; it is not an AI-generated visualization or architectural drawing. "
    "Dimensions, materials, prices, and affordability have not been verified."
)
