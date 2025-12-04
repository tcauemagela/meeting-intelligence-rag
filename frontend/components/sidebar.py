"""
Sidebar component.
"""

import streamlit as st

from components.api_client import login, get_conversations


def render_sidebar():
    """Render the sidebar with navigation and auth."""
    with st.sidebar:
        st.title("🎬 Meeting Intelligence")
        st.markdown("---")

        # Authentication section
        if not st.session_state.authenticated:
            render_login_form()
        else:
            render_user_info()
            st.markdown("---")
            render_navigation()
            st.markdown("---")
            render_conversation_list()

            if st.button("🚪 Logout", use_container_width=True):
                logout()


def render_login_form():
    """Render the login form."""
    st.subheader("Login")

    with st.form("login_form"):
        email = st.text_input("Email")
        name = st.text_input("Nome (opcional)")

        if st.form_submit_button("Entrar", use_container_width=True):
            if email:
                try:
                    result = login(email, name)
                    st.session_state.authenticated = True
                    st.session_state.token = result["access_token"]
                    st.session_state.user = {"email": email, "name": name}
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao fazer login: {e}")
            else:
                st.warning("Por favor, insira seu email")


def render_user_info():
    """Render user info section."""
    user = st.session_state.user
    if user:
        st.markdown(f"👤 **{user.get('name') or user.get('email')}**")
        st.caption(user.get("email", ""))


def render_navigation():
    """Render navigation menu."""
    st.subheader("Navegação")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("💬", help="Chat"):
            st.session_state.current_page = "chat"
            st.rerun()

    with col2:
        if st.button("📜", help="Histórico"):
            st.session_state.current_page = "history"
            st.rerun()

    with col3:
        if st.button("⚙️", help="Admin"):
            st.session_state.current_page = "admin"
            st.rerun()

    # Show current page
    pages = {"chat": "💬 Chat", "history": "📜 Histórico", "admin": "⚙️ Admin"}
    st.caption(f"Página atual: {pages.get(st.session_state.current_page, 'Chat')}")


def render_conversation_list():
    """Render list of recent conversations."""
    st.subheader("Conversas Recentes")

    if st.button("➕ Nova Conversa", use_container_width=True):
        st.session_state.conversation_id = None
        st.session_state.messages = []
        st.session_state.current_page = "chat"
        st.rerun()

    try:
        conversations = get_conversations(st.session_state.token)

        if conversations:
            for conv in conversations[:10]:  # Show last 10
                title = conv.get("title") or "Conversa sem título"
                if len(title) > 30:
                    title = title[:30] + "..."

                if st.button(
                    f"💬 {title}",
                    key=f"conv_{conv['id']}",
                    use_container_width=True,
                ):
                    st.session_state.conversation_id = conv["id"]
                    st.session_state.current_page = "chat"
                    st.rerun()
        else:
            st.caption("Nenhuma conversa ainda")

    except Exception as e:
        st.caption("Erro ao carregar conversas")


def logout():
    """Clear session state and logout."""
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.token = None
    st.session_state.conversation_id = None
    st.session_state.messages = []
    st.rerun()
