"""Roomify AI Streamlit navigation entry point."""

import streamlit as st


st.set_page_config(page_icon="🛋️", layout="wide")

pages = {
    "": [
        st.Page(
            "app_pages/home.py",
            title="Home",
            icon=":material/home:",
            help="Project overview and the starting point for the design workflow.",
        ),
    ],
    "Design workflow": [
        st.Page(
            "app_pages/new_design.py",
            title="New design",
            icon=":material/add_photo_alternate:",
            help="Validate a room photo, save preferences, optionally analyze the room, and create local text or free hosted image concepts.",
        ),
        st.Page(
            "app_pages/processing.py",
            title="Processing",
            icon=":material/schedule:",
            help="Review the status of photo validation, optional analysis, text concept, and local recommendations.",
        ),
        st.Page(
            "app_pages/results.py",
            title="Comparison",
            icon=":material/compare:",
            help="Compare the room photo with text guidance and any generated redesign image variations.",
        ),
        st.Page(
            "app_pages/recommendations.py",
            title="Recommendations and budget",
            icon=":material/lightbulb:",
            help="Create local suggestions, a color palette, space guidance, and an illustrative budget allocation.",
        ),
    ],
    "Library": [
        st.Page(
            "app_pages/history.py",
            title="History",
            icon=":material/history:",
            help="Review and delete designs saved in the local SQLite database.",
        ),
        st.Page(
            "app_pages/report.py",
            title="Report",
            icon=":material/description:",
            help="Prepare and download a PDF report from a design saved in local history.",
        ),
    ],
}

page = st.navigation(pages, position="sidebar")
page.run()
