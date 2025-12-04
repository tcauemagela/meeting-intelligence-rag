"""
History page - View and manage conversation history.
"""

import streamlit as st
from datetime import datetime

from components.api_client import get_conversations, get_conversation_messages, delete_conversation


def render_history_page():
    """Render the history page."""
    st.markdown('<h1 class="main-header">📜 Histórico de Conversas</h1>', unsafe_allow_html=True)

    if not st.session_state.authenticated:
        st.warning("Por favor, faça login para continuar.")
        return

    try:
        conversations = get_conversations(st.session_state.token)

        if not conversations:
            st.info("Você ainda não tem conversas. Comece uma no Chat!")
            return

        # Stats
        st.markdown(f"**Total de conversas:** {len(conversations)}")
        st.markdown("---")

        # List conversations
        for conv in conversations:
            render_conversation_card(conv)

    except Exception as e:
        st.error(f"Erro ao carregar histórico: {e}")


def render_conversation_card(conv: dict):
    """
    Render a conversation card.

    Args:
        conv: Conversation dictionary
    """
    with st.container():
        col1, col2, col3 = st.columns([4, 2, 1])

        with col1:
            title = conv.get("title") or "Conversa sem título"
            st.markdown(f"**{title}**")

        with col2:
            created_at = conv.get("created_at", "")
            if created_at:
                try:
                    dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                    st.caption(dt.strftime("%d/%m/%Y %H:%M"))
                except:
                    st.caption(created_at)

        with col3:
            col_view, col_delete = st.columns(2)
            with col_view:
                if st.button("👁️", key=f"view_{conv['id']}", help="Ver conversa"):
                    st.session_state.conversation_id = conv["id"]
                    st.session_state.messages = []
                    st.session_state.current_page = "chat"
                    st.rerun()

            with col_delete:
                if st.button("🗑️", key=f"delete_{conv['id']}", help="Excluir"):
                    if delete_conv(conv["id"]):
                        st.rerun()

        # Expandable preview
        with st.expander("Ver prévia"):
            try:
                messages = get_conversation_messages(
                    st.session_state.token,
                    conv["id"],
                )
                for msg in messages[:4]:  # Show first 4 messages
                    role_icon = "👤" if msg["role"] == "user" else "🤖"
                    content = msg["content"][:200] + "..." if len(msg["content"]) > 200 else msg["content"]
                    st.markdown(f"{role_icon} {content}")

                if len(messages) > 4:
                    st.caption(f"... e mais {len(messages) - 4} mensagens")

            except Exception as e:
                st.caption("Erro ao carregar prévia")

        st.markdown("---")


def delete_conv(conversation_id: str) -> bool:
    """
    Delete a conversation.

    Args:
        conversation_id: Conversation ID

    Returns:
        True if deleted
    """
    try:
        delete_conversation(st.session_state.token, conversation_id)
        st.success("Conversa excluída!")
        return True
    except Exception as e:
        st.error(f"Erro ao excluir: {e}")
        return False
