"""Show the room photo beside the locally generated text concept."""

import streamlit as st

from roomify_ai.ui.messages import show_phase_notice


show_phase_notice()
st.title("Design comparison")
room_upload = st.session_state.get("room_upload")
draft_preferences = st.session_state.get("draft_preferences")
stored_brief = st.session_state.get("design_brief")
stored_redesigns = st.session_state.get("room_redesigns")
brief_is_current = bool(
    room_upload is not None
    and draft_preferences is not None
    and stored_brief
    and stored_brief.get("upload_id") == room_upload.upload_id
    and stored_brief.get("preferences") == draft_preferences
)

if room_upload is None:
    st.info("No active room is loaded. On New design, upload a photo or choose Continue a saved design from History.")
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

redesigns_are_current = bool(
    room_upload is not None
    and draft_preferences is not None
    and stored_redesigns
    and stored_redesigns.get("upload_id") == room_upload.upload_id
    and stored_redesigns.get("preferences") == draft_preferences
)
if redesigns_are_current and stored_redesigns["result"].concepts:
    st.divider()
    st.subheader("Before and after")
    batch = stored_redesigns["result"]
    columns = st.columns(len(batch.concepts) + 1)
    with columns[0]:
        st.image(
            room_upload.preview_bytes,
            caption="Before · original room",
            alt="Original room photograph before the redesign",
            width="stretch",
        )
    for index, (column, concept) in enumerate(zip(columns[1:], batch.concepts), start=1):
        with column:
            st.image(
                concept.image_bytes,
                caption=f"After · variation {index}",
                alt=f"AI generated room redesign variation {index}",
                width="stretch",
            )
            st.download_button(
                f"Download variation {index}",
                data=concept.image_bytes,
                file_name=f"roomify_variation_{index}.png",
                mime=concept.content_type,
                key=f"comparison_download_room_redesign_{index}",
            )
    st.caption("The generated images can be saved to local History from the New design page. They are not included in PDF reports.")

st.caption(
    "Text guidance is generated from a fixed local template; generated image variations are online model concepts, not architectural drawings. "
    "Dimensions, materials, prices, and affordability have not been verified."
)
