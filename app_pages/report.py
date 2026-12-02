"""Generate and download a PDF from one saved local design."""

import re

import streamlit as st

from roomify_ai.services import (
    DesignHistoryError,
    ReportGenerationError,
    build_design_report_pdf,
    list_saved_designs,
)
from roomify_ai.ui.messages import show_phase_notice


show_phase_notice()
st.title("Design report")
st.write("Create a PDF summary from a design saved in your local history.")
st.info(
    "The PDF is generated locally and includes only information saved with the selected design. "
    "It contains no live product prices or verified cost estimates.",
    title="Local PDF report",
)

try:
    designs = list_saved_designs()
except DesignHistoryError as exc:
    st.error(str(exc), title="Saved designs could not be loaded")
else:
    if not designs:
        st.info("No saved designs are available. Save one from the New design page before making a report.")
    else:
        design_by_id = {design.design_id: design for design in designs}
        selected_id = st.selectbox(
            "Choose a saved design",
            options=list(design_by_id),
            format_func=lambda design_id: (
                f"{design_by_id[design_id].title} - "
                f"{design_by_id[design_id].created_at.strftime('%Y-%m-%d %H:%M')}"
            ),
            key="report_design_choice",
        )
        design = design_by_id[selected_id]
        image_column, detail_column = st.columns([1, 2])
        with image_column:
            st.image(design.photo_bytes, caption="Saved room photo", width="stretch")
        with detail_column:
            st.subheader(design.title)
            st.write(f"Theme: {design.theme}")
            st.write(f"Budget ceiling: {design.currency} {design.budget:,.0f}")
            payload = design.payload
            available_sections = [
                label
                for label, key in (
                    ("Room observations", "room_analysis"),
                    ("Local text concept", "design_brief"),
                    ("Recommendations", "recommendations"),
                )
                if payload.get(key)
            ]
            if design.generated_images:
                available_sections.append("generated images (view in History; not included in this PDF)")
            st.write("Included saved content: " + (", ".join(available_sections) or "photo and preferences only"))

        if st.button("Prepare PDF report", type="primary", icon=":material/picture_as_pdf:"):
            try:
                pdf_bytes = build_design_report_pdf(design)
            except ReportGenerationError as exc:
                st.error(str(exc), title="PDF report could not be created")
            else:
                st.session_state["prepared_pdf_report"] = {
                    "design_id": design.design_id,
                    "bytes": pdf_bytes,
                }

        prepared = st.session_state.get("prepared_pdf_report")
        if prepared and prepared.get("design_id") == design.design_id:
            filename_theme = re.sub(r"[^a-zA-Z0-9]+", "_", design.theme.lower()).strip("_") or "design"
            st.download_button(
                "Download PDF report",
                data=prepared["bytes"],
                file_name=f"roomify_{filename_theme}_{design.design_id[:8]}.pdf",
                mime="application/pdf",
                icon=":material/download:",
                key="download_design_report",
            )
            st.success("Your PDF is ready to download.")
