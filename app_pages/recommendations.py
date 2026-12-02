"""Local, rule-based design suggestions and budget planning guidance."""

import streamlit as st

from roomify_ai.services import create_recommendations
from roomify_ai.ui.messages import show_phase_notice


show_phase_notice()
st.title("Recommendations and budget")
st.write("Create practical theme-based suggestions and an illustrative budget allocation guide.")
st.info(
    "This page uses a fixed local ruleset. It does not call Gemini, search shops, or provide verified product prices.",
    title="No paid API calls",
)

room_upload = st.session_state.get("room_upload")
preferences = st.session_state.get("draft_preferences")
if room_upload is None or preferences is None:
    st.info("First validate a room photo and save your design preferences on the New design page.")
else:
    if st.button(
        "Create local recommendations",
        type="primary",
        icon=":material/lightbulb:",
        key="create_local_recommendations",
    ):
        stored_analysis = st.session_state.get("room_analysis")
        analysis = None
        if stored_analysis and stored_analysis.get("upload_id") == room_upload.upload_id:
            analysis = stored_analysis["result"]
        result = create_recommendations(
            theme=preferences["theme"],
            budget=int(preferences["budget"]),
            currency=preferences["currency"],
            room_notes=preferences["room_notes"],
            room_analysis=analysis,
        )
        st.session_state["recommendations"] = {
            "upload_id": room_upload.upload_id,
            "preferences": preferences.copy(),
            "result": result,
        }

    saved = st.session_state.get("recommendations")
    is_current = bool(
        saved
        and saved.get("upload_id") == room_upload.upload_id
        and saved.get("preferences") == preferences
    )
    if not is_current:
        st.caption("Save or update your preferences, then create the recommendations.")
    else:
        result = saved["result"]
        st.markdown(f"### {preferences['theme']} theme")

        st.subheader("Shopping suggestions")
        by_category: dict[str, list] = {}
        for item in result.items:
            by_category.setdefault(item.category, []).append(item)
        for category, items in by_category.items():
            with st.container(border=True):
                st.markdown(f"**{category}**")
                for item in items:
                    st.write(item.suggestion)
                    st.caption(item.reason)

        st.subheader("Color palette")
        color_columns = st.columns(len(result.palette))
        for column, color in zip(color_columns, result.palette):
            with column:
                with st.container(border=True):
                    st.markdown(f"**{color.name}**")
                    st.color_picker(
                        "Palette value",
                        value=color.hex_value,
                        disabled=True,
                        key=f"palette_{color.name.lower().replace(' ', '_')}",
                    )
                    st.caption(color.suggested_use)

        st.subheader("Space guidance")
        for tip in result.space_guidance:
            st.markdown(f"- {tip}")

        st.subheader("Illustrative budget allocation")
        st.write(
            f"Entered budget ceiling: **{result.currency} {result.budget:,.0f}**. "
            "The percentages below are a planning example only; they are not item prices or a cost estimate."
        )
        rows = []
        for allocation in result.budget_allocations:
            amount = (
                f"{result.currency} {allocation.amount:,.0f}"
                if allocation.amount is not None
                else "Enter a budget to see an example amount"
            )
            rows.append({
                "Area": allocation.category,
                "Suggested share": f"{allocation.percentage}%",
                "Example allocation": amount,
            })
        st.table(rows)

        st.subheader("Assumptions and limits")
        for assumption in result.assumptions:
            st.markdown(f"- {assumption}")

st.caption("A qualified professional should review electrical, structural, and other safety-related changes.")
