"""Browse and delete design snapshots saved in the local SQLite database."""

from datetime import timezone

import streamlit as st

from roomify_ai.services import (
    DesignHistoryError,
    delete_saved_design,
    list_saved_designs,
)
from roomify_ai.ui.messages import show_phase_notice


show_phase_notice()
st.title("Design history")
st.write("Saved designs are stored only in this project's local SQLite database.")
st.caption("Saved photo copies, generated images, preferences, and text results stay on this computer until you delete the entry.")

try:
    designs = list_saved_designs()
except DesignHistoryError as exc:
    st.error(str(exc), title="History could not be loaded")
else:
    if not designs:
        st.info("No designs have been saved yet. Open New design and choose Save design to history.")
    for design in designs:
        created = design.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        with st.container(border=True):
            st.subheader(design.title)
            st.caption(
                f"Saved {created.astimezone().strftime('%Y-%m-%d %H:%M')} · "
                f"Theme: {design.theme} · Budget: {design.currency} {design.budget:,.0f} · "
                f"ID: {design.design_id}"
            )
            photo_column, details_column = st.columns([1, 2])
            with photo_column:
                st.image(
                    design.photo_bytes,
                    caption="Saved prepared room photo",
                    alt="Room photo stored in this local design history entry",
                    width="stretch",
                )
            with details_column:
                payload = design.payload
                preferences = payload.get("preferences", {})
                st.markdown("**Room notes**")
                st.write(preferences.get("room_notes") or "No room notes saved.")
                instructions = preferences.get("prompt", "")
                if instructions:
                    st.markdown("**Design instructions**")
                    st.write(instructions)

                analysis = payload.get("room_analysis")
                if analysis:
                    st.markdown("**Saved room observations**")
                    st.write(f"Room type: {analysis.get('room_type', 'Not specified')}")
                    for object_name in analysis.get("visible_objects", []):
                        st.markdown(f"- {object_name}")

                brief = payload.get("design_brief")
                if brief:
                    st.markdown("**Saved local text concept**")
                    st.write(brief.get("design_direction", ""))
                    st.caption("Palette: " + " · ".join(brief.get("palette", [])))

                recommendations = payload.get("recommendations")
                if recommendations:
                    st.markdown("**Saved recommendations**")
                    for item in recommendations.get("items", []):
                        st.markdown(f"- **{item.get('category', 'Suggestion')}:** {item.get('suggestion', '')}")
                    colors = recommendations.get("palette", [])
                    if colors:
                        st.caption("Palette HEX: " + " · ".join(color.get("hex_value", "") for color in colors))

            if design.generated_images:
                st.markdown("**Saved before-and-after comparison**")
                comparison_columns = st.columns(len(design.generated_images) + 1)
                with comparison_columns[0]:
                    st.image(
                        design.photo_bytes,
                        caption="Before · original room",
                        alt="Original room image saved with this design",
                        width="stretch",
                    )
                for image, column in zip(design.generated_images, comparison_columns[1:]):
                    with column:
                        st.image(
                            image.image_bytes,
                            caption=f"After · variation {image.variation_number}",
                            alt=f"Saved generated redesign variation {image.variation_number}",
                            width="stretch",
                        )
                        st.download_button(
                            f"Download variation {image.variation_number}",
                            data=image.image_bytes,
                            file_name=f"roomify_{design.design_id[:8]}_variation_{image.variation_number}.png",
                            mime=image.mime_type,
                            key=f"history_download_{design.design_id}_{image.variation_number}",
                        )
            else:
                st.caption("This history entry has no generated image saved. Generate a redesign and save the design again to add variations.")

            confirm_key = f"confirm_delete_{design.design_id}"
            if st.checkbox("Confirm deletion of this saved design", key=confirm_key):
                if st.button("Delete saved design", key=f"delete_{design.design_id}"):
                    try:
                        was_deleted = delete_saved_design(design.design_id)
                    except DesignHistoryError as exc:
                        st.error(str(exc), title="Design could not be deleted")
                    else:
                        if was_deleted:
                            st.success("Saved design and its stored photo copy were deleted.")
                            st.rerun()
                        else:
                            st.warning("That history entry was already removed. Refresh the page.")
