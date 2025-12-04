"""
Meeting Intelligence RAG - Streamlit Frontend.
Main application entry point.
"""

import streamlit as st

from components.sidebar import render_sidebar
from pages.chat import render_chat_page
from pages.history import render_history_page
from pages.admin import render_admin_page

# Page configuration
st.set_page_config(
    page_title="Meeting Intelligence",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: bold;
        margin-bottom: 1rem;
    }
    .source-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 0.5rem;
    }
    .timestamp-link {
        color: #1f77b4;
        text-decoration: none;
    }
    .stChatMessage {
        padding: 1rem;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "user" not in st.session_state:
        st.session_state.user = None
    if "token" not in st.session_state:
        st.session_state.token = None
    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = None
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "current_page" not in st.session_state:
        st.session_state.current_page = "chat"


def main():
    """Main application function."""
    init_session_state()

    # Render sidebar
    render_sidebar()

    # Render current page
    if st.session_state.current_page == "chat":
        render_chat_page()
    elif st.session_state.current_page == "history":
        render_history_page()
    elif st.session_state.current_page == "admin":
        render_admin_page()


if __name__ == "__main__":
    main()
