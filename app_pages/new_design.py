"""Room photo upload and design preferences screen."""

import hashlib

import streamlit as st

from roomify_ai.config import settings
from roomify_ai.models import (
    BudgetAllocation,
    DesignBrief,
    DesignConcept,
    DesignConceptBatch,
    DesignRecommendations,
    PaletteColor,
    RecommendationItem,
    RoomAnalysis,
)
from roomify_ai.providers import GeminiVisionProvider
from roomify_ai.providers import HuggingFaceSpaceImageProvider
from roomify_ai.services import (
    ImageSaveError,
    ImageUploadError,
    ImageUploadResult,
    RoomAnalysisError,
    analyze_room,
    delete_room_image,
    create_design_brief,
    generate_design_concepts,
    list_saved_designs,
    process_room_image,
    save_design,
    DesignHistoryError,
)
from roomify_ai.storage import ImageStorageError
from roomify_ai.ui.messages import show_phase_notice


def _restore_history_entry(design) -> None:
    """Restore a saved photo, preferences, text guidance, and image variations to this session."""
    payload = design.payload
    preferences = payload.get("preferences", {})
    for key in (
        "room_analysis",
        "design_brief",
        "recommendations",
        "room_redesigns",
        "design_concept",
        "gemini_analysis_consent",
        "huggingface_image_consent",
    ):
        st.session_state.pop(key, None)
    display_name = payload.get("display_name") or "saved-room.png"
    if "." not in display_name:
        extension = ".jpg" if design.photo_mime_type == "image/jpeg" else ".png"
        display_name += extension
    room_upload = process_room_image(display_name, design.photo_bytes)
    st.session_state["room_upload"] = room_upload
    st.session_state["draft_preferences"] = preferences
    st.session_state.pop("room_photo_upload", None)

    brief = payload.get("design_brief")
    if brief:
        for key in ("palette", "furniture", "lighting", "finishes_and_decor", "limitations"):
            brief[key] = tuple(brief.get(key, ()))
        st.session_state["design_brief"] = {
            "upload_id": room_upload.upload_id,
            "preferences": preferences.copy(),
            "result": DesignBrief(**brief),
        }

    analysis = payload.get("room_analysis")
    if analysis:
        for key in ("visible_objects", "style_observations", "caveats"):
            analysis[key] = tuple(analysis.get(key, ()))
        st.session_state["room_analysis"] = {
            "upload_id": room_upload.upload_id,
            "result": RoomAnalysis(**analysis),
        }

    recommendations = payload.get("recommendations")
    if recommendations:
        result = DesignRecommendations(
            items=tuple(RecommendationItem(**item) for item in recommendations.get("items", ())),
            palette=tuple(PaletteColor(**color) for color in recommendations.get("palette", ())),
            space_guidance=tuple(recommendations.get("space_guidance", ())),
            budget_allocations=tuple(
                BudgetAllocation(**allocation)
                for allocation in recommendations.get("budget_allocations", ())
            ),
            budget=recommendations.get("budget", design.budget),
            currency=recommendations.get("currency", design.currency),
            assumptions=tuple(recommendations.get("assumptions", ())),
        )
        st.session_state["recommendations"] = {
            "upload_id": room_upload.upload_id,
            "preferences": preferences.copy(),
            "result": result,
        }

    if design.generated_images:
        concepts = tuple(
            DesignConcept(
                image_bytes=image.image_bytes,
                content_type=image.mime_type,
                provider="Hugging Face Spaces",
                model=image.model,
            )
            for image in design.generated_images
        )
        st.session_state["room_redesigns"] = {
            "upload_id": room_upload.upload_id,
            "preferences": preferences.copy(),
            "result": DesignConceptBatch(concepts=concepts, errors=()),
        }


show_phase_notice()
st.session_state.pop("design_concept", None)  # Clear any concept from an earlier paid-image prototype.
st.title("New design")
st.write("Choose one room photo. It will be validated before being saved locally.")

st.info(
    "After validation, the photo is saved in this project’s local data folder and is not sent to an AI provider. "
    "Use the remove button below to delete the saved files. If you close the app first, remove them manually from data/uploads.",
    title="Local photo handling",
)

if st.session_state.get("room_upload") is None:
    try:
        saved_designs = list_saved_designs()
    except DesignHistoryError as exc:
        st.warning(str(exc), title="Saved designs could not be checked")
    else:
        if saved_designs:
            with st.expander("Continue a saved design"):
                design_by_id = {design.design_id: design for design in saved_designs}
                selected_design_id = st.selectbox(
                    "Choose a design from local history",
                    options=list(design_by_id),
                    format_func=lambda design_id: (
                        f"{design_by_id[design_id].title} · "
                        f"{design_by_id[design_id].created_at.strftime('%Y-%m-%d %H:%M')}"
                    ),
                    key="resume_history_choice",
                )
                if st.button("Continue this design", key="resume_saved_design"):
                    try:
                        _restore_history_entry(design_by_id[selected_design_id])
                    except (ImageUploadError, ImageSaveError) as exc:
                        st.error(str(exc), title="Saved design could not be reopened")
                    else:
                        st.success("Saved photo, preferences, text results, and any variations are restored.")
                        st.rerun()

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
                st.session_state.pop("room_redesigns", None)
                st.session_state.pop("design_brief", None)
                st.session_state.pop("recommendations", None)
                st.session_state.pop("gemini_analysis_consent", None)
                st.session_state.pop("gemini_image_consent_1", None)
                st.session_state.pop("gemini_image_consent_2", None)
                st.session_state.pop("huggingface_image_consent", None)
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
    is_selected_image = uploaded_file is not None and saved_image.content_sha256 == selected_hash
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
                st.session_state.pop("room_redesigns", None)
                st.session_state.pop("design_brief", None)
                st.session_state.pop("recommendations", None)
                st.session_state.pop("gemini_analysis_consent", None)
                st.session_state.pop("gemini_image_consent_1", None)
                st.session_state.pop("gemini_image_consent_2", None)
                st.session_state.pop("huggingface_image_consent", None)
                saved_image = None
                st.success("The original and prepared local photo files were removed.")

st.divider()
theme_options = ["Modern", "Scandinavian", "Futuristic"]
stored_theme = st.session_state.get("draft_preferences", {}).get("theme", "Modern")
theme_index = theme_options.index(stored_theme) if stored_theme in theme_options else 0
with st.form("design_preferences"):
    st.subheader("Design preferences")
    room_notes = st.text_area(
        "Optional room observations",
        value=st.session_state.get("draft_preferences", {}).get("room_notes", ""),
        max_chars=1000,
        help="Describe the room or visible objects yourself. If you choose Gemini analysis, these notes are sent with the prepared photo.",
    )
    theme = st.selectbox(
        "Interior theme",
        options=theme_options,
        index=theme_index,
        help="These are examples named in the SRS; the final supported list is still to be confirmed.",
    )
    budget = st.number_input(
        "Approximate budget (INR)",
        min_value=0,
        value=int(st.session_state.get("draft_preferences", {}).get("budget", 0)),
        step=1000,
        help="Enter an approximate budget. Any future estimate will be indicative.",
    )
    prompt = st.text_area(
        "Optional design instructions",
        value=st.session_state.get("draft_preferences", {}).get("prompt", ""),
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
        st.session_state.pop("room_redesigns", None)
        st.session_state.pop("design_brief", None)
        st.session_state.pop("recommendations", None)
        st.session_state.pop("gemini_analysis_consent", None)
        st.session_state.pop("gemini_image_consent_1", None)
        st.session_state.pop("gemini_image_consent_2", None)
        st.session_state.pop("huggingface_image_consent", None)
    st.session_state["draft_preferences"] = new_preferences
    st.success("Room notes and draft preferences are held in this browser session only.")

draft_preferences = st.session_state.get("draft_preferences")
saved_image = st.session_state.get("room_upload")
if saved_image is not None and draft_preferences is not None:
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

    st.divider()
    st.subheader("AI redesign images and variations")
    st.info(
        "This uses the public Qwen Image 2.1 Studio on Hugging Face ZeroGPU. It has a small shared free quota; "
        "when that quota is busy or exhausted, generation stops and no paid fallback is used. The photo and design "
        "prompt are sent over the internet to this hosted service. Its project notes say uploaded and generated files "
        "are temporary and cached files expire after 24 hours. Avoid photos you consider private. "
        "[Open the model Space](https://huggingface.co/spaces/devalenya/qwen-image-2-1-studio) · "
        "[See free quota details](https://huggingface.co/docs/hub/spaces-zerogpu).",
        title="Free hosted image generation",
    )
    image_consent = st.checkbox(
        "I agree to send this room photo and design prompt to the Hugging Face image service for generation.",
        key="huggingface_image_consent",
    )
    variation_count = st.select_slider(
        "Number of image variations",
        options=[1, 2],
        value=1,
        help="Each variation uses a different seed and uses more of the shared free quota.",
        key="room_redesign_count",
    )
    if st.button(
        "Generate free redesign image(s)",
        type="primary",
        icon=":material/auto_awesome:",
        disabled=not image_consent,
        key="generate_hosted_room_redesigns",
    ):
        current_analysis = st.session_state.get("room_analysis")
        analysis_for_prompt = None
        if current_analysis and current_analysis.get("upload_id") == saved_image.upload_id:
            analysis_for_prompt = current_analysis["result"]
        provider = HuggingFaceSpaceImageProvider(timeout_seconds=300)
        with st.spinner(
            "The free image service is preparing your redesign. This can take a few minutes…"
        ):
            batch = generate_design_concepts(
                provider,
                count=variation_count,
                image_bytes=saved_image.preview_bytes,
                mime_type=saved_image.content_type,
                theme=draft_preferences["theme"],
                budget=draft_preferences["budget"],
                currency=draft_preferences["currency"],
                room_notes=draft_preferences["room_notes"],
                design_instructions=draft_preferences["prompt"],
                room_analysis=analysis_for_prompt,
            )
        st.session_state["room_redesigns"] = {
            "upload_id": saved_image.upload_id,
            "preferences": draft_preferences.copy(),
            "result": batch,
        }
        if batch.concepts:
            st.success(f"Created {len(batch.concepts)} image variation(s).")
        for error in batch.errors:
            st.warning(error)

    saved_redesigns = st.session_state.get("room_redesigns")
    if (
        saved_redesigns
        and saved_redesigns.get("upload_id") == saved_image.upload_id
        and saved_redesigns.get("preferences") == draft_preferences
    ):
        batch = saved_redesigns["result"]
        if batch.concepts:
            columns = st.columns(len(batch.concepts))
            for index, (column, concept) in enumerate(zip(columns, batch.concepts), start=1):
                with column:
                    st.image(
                        concept.image_bytes,
                        caption=f"Variation {index} · {concept.model}",
                        alt=f"AI generated room redesign variation {index}",
                        width="stretch",
                    )
                    st.download_button(
                        f"Download variation {index}",
                        data=concept.image_bytes,
                        file_name=f"roomify_variation_{index}.png",
                        mime=concept.content_type,
                        key=f"download_room_redesign_{index}",
                    )
            st.caption(
                "Images are visual concepts and may alter room details. Choose Save design to history below to keep them locally. "
                "They are not architectural plans or verified product previews."
            )

if saved_image is not None and draft_preferences is not None:
    st.divider()
    st.subheader("Save this design")
    st.info(
        "Saving stores the room photo, preferences, local text results, and any current generated variations in this project’s SQLite history. "
        "If you saved before generating images, save again to create a history entry that includes them.",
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
        stored_redesigns = st.session_state.get("room_redesigns")
        images_for_history = ()
        if (
            stored_redesigns
            and stored_redesigns.get("upload_id") == saved_image.upload_id
            and stored_redesigns.get("preferences") == draft_preferences
        ):
            images_for_history = stored_redesigns["result"].concepts
        try:
            design_id = save_design(
                room_upload=saved_image,
                preferences=draft_preferences,
                room_analysis=analysis_for_history,
                design_brief=brief_for_history,
                recommendations=recommendations_for_history,
                generated_images=images_for_history,
            )
        except DesignHistoryError as exc:
            st.error(str(exc), title="Design could not be saved")
        else:
            saved_image_count = len(images_for_history)
            details = (
                f" with {saved_image_count} generated image variation(s)"
                if saved_image_count
                else ""
            )
            st.success(
                f"Design saved to local history{details} (ID: {design_id}). Open History to compare it."
            )

st.caption("INR is the SRS's initial currency assumption; confirm the final currency choices later.")
