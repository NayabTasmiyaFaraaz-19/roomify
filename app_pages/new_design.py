"""Room photo upload and design preferences screen."""

import hashlib

import streamlit as st

from roomify_ai.config import settings
from roomify_ai.providers import GeminiVisionProvider
from roomify_ai.services import (
    ImageSaveError,
    ImageUploadError,
    ImageUploadResult,
    RoomAnalysisError,
    analyze_room,
    delete_room_image,
    create_design_brief,
    process_room_image,
    save_design,
    DesignHistoryError,
)
from roomify_ai.storage import ImageStorageError
from roomify_ai.ui.messages import show_phase_notice


show_phase_notice()
st.session_state.pop("design_concept", None)  # Clear any concept from an earlier paid-image prototype.
st.title("New design")
st.write("Choose one room photo. It will be validated before being saved locally.")

st.info(
    "After validation, the photo is saved in this project’s local data folder and is not sent to an AI provider. "
    "Use the remove button below to delete the saved files. If you close the app first, remove them manually from data/uploads.",
    title="Local photo handling",
)

uploaded_file = st.file_uploader(
    "Choose a room photo (JPG, JPEG, or PNG)",
    type=["jpg", "jpeg", "png"],
    max_upload_size=settings.max_upload_mb,
    help=(
        f"One image, up to {settings.max_upload_mb} MB. The file extension is only a first check; "
        "the app also checks the decoded image content."
    ),
    key="room_photo_upload",
)

saved_image: ImageUploadResult | None = st.session_state.get("room_upload")
selected_bytes = uploaded_file.getvalue() if uploaded_file is not None else None
selected_hash = hashlib.sha256(selected_bytes).hexdigest() if selected_bytes is not None else None

if uploaded_file is not None:
    st.text(f"Selected file: {uploaded_file.name}")
    if saved_image is None or saved_image.content_sha256 != selected_hash:
        if st.button(
            "Validate and save photo",
            type="primary",
            icon=":material/verified:",
            key="validate_room_photo",
        ):
            try:
                new_image = process_room_image(
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                )
            except ImageUploadError as exc:
                st.error(str(exc), title="Photo could not be accepted")
            except ImageSaveError as exc:
                st.error(str(exc), title="Photo could not be saved")
            else:
                previous_image: ImageUploadResult | None = st.session_state.get("room_upload")
                st.session_state["room_upload"] = new_image
                st.session_state.pop("room_analysis", None)
                st.session_state.pop("design_concept", None)
                st.session_state.pop("design_brief", None)
                st.session_state.pop("recommendations", None)
                st.session_state.pop("gemini_analysis_consent", None)
                st.session_state.pop("gemini_image_consent_1", None)
                st.session_state.pop("gemini_image_consent_2", None)
                saved_image = new_image
                if previous_image is not None:
                    try:
                        delete_room_image(previous_image)
                    except ImageStorageError:
                        st.warning(
                            "The new photo is saved, but an older local copy could not be removed. "
                            "Check the project’s data/uploads folder."
                        )
                st.success("The photo passed validation and was saved locally.")
    else:
        st.success("This selected photo is already validated and saved locally.")

saved_image = st.session_state.get("room_upload")
if saved_image is not None:
    is_selected_image = saved_image.content_sha256 == selected_hash
    heading = "Validated room photo" if is_selected_image else "Previously validated room photo"
    with st.container(border=True):
        st.subheader(heading)
        st.image(
            saved_image.preview_bytes,
            caption="Orientation-corrected local preview",
            alt="Validated room photograph prepared for future design processing",
            width="stretch",
        )
        st.caption(f"Upload ID: {saved_image.upload_id}")
        st.caption(
            f"Detected format: {saved_image.content_type} · "
            f"Original size: {saved_image.width} × {saved_image.height} px · "
            f"Prepared size: {saved_image.processed_width} × {saved_image.processed_height} px · "
            f"File size: {saved_image.size_bytes / 1024:.0f} KB"
        )
        if st.button(
            "Remove saved photo",
            icon=":material/delete:",
            key="remove_room_photo",
        ):
            try:
                delete_room_image(saved_image)
            except ImageStorageError as exc:
                st.error(str(exc), title="Photo could not be removed")
            else:
                del st.session_state["room_upload"]
                st.session_state.pop("room_analysis", None)
                st.session_state.pop("design_concept", None)
                st.session_state.pop("design_brief", None)
                st.session_state.pop("recommendations", None)
                st.session_state.pop("gemini_analysis_consent", None)
                st.session_state.pop("gemini_image_consent_1", None)
                st.session_state.pop("gemini_image_consent_2", None)
                saved_image = None
                st.success("The original and prepared local photo files were removed.")

st.divider()
with st.form("design_preferences"):
    st.subheader("Design preferences")
    room_notes = st.text_area(
        "Optional room observations",
        max_chars=1000,
        help="Describe the room or visible objects yourself. If you choose Gemini analysis, these notes are sent with the prepared photo.",
    )
    theme = st.selectbox(
        "Interior theme",
        options=["Modern", "Scandinavian", "Futuristic"],
        help="These are examples named in the SRS; the final supported list is still to be confirmed.",
    )
    budget = st.number_input(
        "Approximate budget (INR)",
        min_value=0,
        value=0,
        step=1000,
        help="Enter an approximate budget. Any future estimate will be indicative.",
    )
    prompt = st.text_area(
        "Optional design instructions",
        max_chars=1000,
        help="Optional instructions for the redesign, up to 1,000 characters.",
    )
    submitted = st.form_submit_button("Save draft preferences", icon=":material/save:")

if submitted:
    new_preferences = {
        "room_notes": room_notes,
        "theme": theme,
        "budget": budget,
        "currency": "INR",
        "prompt": prompt,
    }
    if st.session_state.get("draft_preferences") != new_preferences:
        st.session_state.pop("design_concept", None)
        st.session_state.pop("design_brief", None)
        st.session_state.pop("recommendations", None)
        st.session_state.pop("gemini_analysis_consent", None)
        st.session_state.pop("gemini_image_consent_1", None)
        st.session_state.pop("gemini_image_consent_2", None)
    st.session_state["draft_preferences"] = new_preferences
    st.success("Room notes and draft preferences are held in this browser session only.")

draft_preferences = st.session_state.get("draft_preferences")
saved_image = st.session_state.get("room_upload")
is_selected_image = saved_image is not None and saved_image.content_sha256 == selected_hash
if is_selected_image and draft_preferences is not None:
    st.divider()
    st.subheader("Room analysis")
    if settings.gemini_api_key is None:
        st.warning(
            "Gemini is selected, but no API key is configured. Add GEMINI_API_KEY to your local .env file, "
            "then restart Streamlit. The key stays on your computer and must not be pasted into chat.",
            title="Set up Gemini access",
        )
    else:
        st.info(
            "If you continue, Roomify AI sends the prepared, resized photo and the room observations you saved "
            "to Google Gemini. It does not send the original photo. Google states that free-tier content may be "
            "used to improve its products; paid-tier content is not used for that purpose. API usage may incur "
            "charges depending on your account and model. See [Gemini API data use and pricing](https://ai.google.dev/gemini-api/docs/pricing).",
            title="Before sending your room photo",
        )
        consent = st.checkbox(
            "I understand that the prepared photo and my saved room observations will be sent to Google Gemini for analysis.",
            key="gemini_analysis_consent",
        )
        if st.button(
            "Analyze room with Gemini",
            type="primary",
            icon=":material/visibility:",
            disabled=not consent,
            key="analyze_room_gemini",
        ):
            provider = GeminiVisionProvider(
                api_key=settings.gemini_api_key,
                model=settings.gemini_model,
                timeout_ms=settings.vision_timeout_ms,
            )
            try:
                with st.spinner("Gemini is reviewing the prepared room photo…"):
                    analysis = analyze_room(
                        provider,
                        saved_image.preview_bytes,
                        saved_image.content_type,
                        draft_preferences.get("room_notes"),
                    )
            except RoomAnalysisError as exc:
                st.error(str(exc), title="Room analysis could not be completed")
            else:
                st.session_state.pop("design_brief", None)
                st.session_state.pop("recommendations", None)
                st.session_state["room_analysis"] = {
                    "upload_id": saved_image.upload_id,
                    "result": analysis,
                }

    stored_analysis = st.session_state.get("room_analysis")
    if stored_analysis and stored_analysis.get("upload_id") == saved_image.upload_id:
        analysis = stored_analysis["result"]
        st.markdown("#### What Gemini observed")
        st.text(f"Room type: {analysis.room_type}")
        st.text("Visible objects")
        if analysis.visible_objects:
            for item in analysis.visible_objects:
                st.text(f"• {item}")
        else:
            st.caption("No specific objects were confidently identified.")
        st.text("Style observations")
        if analysis.style_observations:
            for item in analysis.style_observations:
                st.text(f"• {item}")
        else:
            st.caption("No clear style observations were returned.")
        if analysis.caveats:
            st.text("Limitations and uncertainty")
            for item in analysis.caveats:
                st.text(f"• {item}")
        st.caption(f"Provider: {analysis.provider} · Model: {analysis.model} · Stored in this session only")
        st.caption("These are visual observations, not verified measurements or architectural advice.")

    st.divider()
    st.info(
        "Gemini image generation is turned off because it requires paid API access. The text concept below is generated "
        "on this computer from a fixed template; it makes no additional Gemini request and has no image-generation charge.",
        title="Free local text concept",
    )
    if st.button(
        "Create free text concept",
        type="primary",
        icon=":material/auto_awesome:",
        key="create_local_design_brief",
    ):
        stored_analysis = st.session_state.get("room_analysis")
        analysis_for_brief = None
        if stored_analysis and stored_analysis.get("upload_id") == saved_image.upload_id:
            analysis_for_brief = stored_analysis["result"]
        brief = create_design_brief(
            theme=draft_preferences["theme"],
            budget=draft_preferences["budget"],
            currency=draft_preferences["currency"],
            room_notes=draft_preferences["room_notes"],
            design_instructions=draft_preferences["prompt"],
            room_analysis=analysis_for_brief,
        )
        st.session_state["design_brief"] = {
            "upload_id": saved_image.upload_id,
            "preferences": draft_preferences.copy(),
            "result": brief,
        }

    stored_brief = st.session_state.get("design_brief")
    if (
        stored_brief
        and stored_brief.get("upload_id") == saved_image.upload_id
        and stored_brief.get("preferences") == draft_preferences
    ):
        brief = stored_brief["result"]
        st.success("Your local text concept is ready.")
        st.markdown(f"### {brief.title}")
        st.caption(brief.room_context)
        st.markdown("**Design direction**")
        st.write(brief.design_direction)
        for heading, items in (
            ("Palette", brief.palette),
            ("Furniture and storage", brief.furniture),
            ("Lighting", brief.lighting),
            ("Finishes and decor", brief.finishes_and_decor),
        ):
            st.markdown(f"**{heading}**")
            for item in items:
                st.markdown(f"- {item}")
        st.markdown("**Budget note**")
        st.write(brief.budget_note)
        if brief.user_instructions:
            st.markdown("**Your instructions (included as written)**")
            st.write(brief.user_instructions)
        st.caption(" · ".join(brief.limitations))

if saved_image is not None and draft_preferences is not None:
    st.divider()
    st.subheader("Save this design")
    st.info(
        "Saving stores a copy of the prepared room preview, your preferences, and any current analysis or text results "
        "in this project’s local SQLite database. Nothing is sent to an AI provider. Delete the saved entry from History when you no longer need it.",
        title="Local design history",
    )
    if st.button("Save design to history", icon=":material/bookmark_add:", key="save_design_history"):
        stored_analysis = st.session_state.get("room_analysis")
        analysis_for_history = None
        if stored_analysis and stored_analysis.get("upload_id") == saved_image.upload_id:
            analysis_for_history = stored_analysis["result"]
        stored_brief = st.session_state.get("design_brief")
        brief_for_history = None
        if (
            stored_brief
            and stored_brief.get("upload_id") == saved_image.upload_id
            and stored_brief.get("preferences") == draft_preferences
        ):
            brief_for_history = stored_brief["result"]
        stored_recommendations = st.session_state.get("recommendations")
        recommendations_for_history = None
        if (
            stored_recommendations
            and stored_recommendations.get("upload_id") == saved_image.upload_id
            and stored_recommendations.get("preferences") == draft_preferences
        ):
            recommendations_for_history = stored_recommendations["result"]
        try:
            design_id = save_design(
                room_upload=saved_image,
                preferences=draft_preferences,
                room_analysis=analysis_for_history,
                design_brief=brief_for_history,
                recommendations=recommendations_for_history,
            )
        except DesignHistoryError as exc:
            st.error(str(exc), title="Design could not be saved")
        else:
            st.success(f"Design saved to local history (ID: {design_id}). Open History to review it.")

st.caption("INR is the SRS's initial currency assumption; confirm the final currency choices later.")
