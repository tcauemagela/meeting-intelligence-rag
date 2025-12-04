"""
Chat page - Main RAG interaction interface.
"""

import streamlit as st

from components.api_client import send_message, get_conversation_messages, get_suggestions
from components.source_card import render_sources_expander


def render_chat_page():
    """Render the main chat page."""
    st.markdown('<h1 class="main-header">💬 Chat com suas Reuniões</h1>', unsafe_allow_html=True)

    if not st.session_state.authenticated:
        st.warning("Por favor, faça login para continuar.")
        return

    # Load conversation messages if we have a conversation_id
    if st.session_state.conversation_id and not st.session_state.messages:
        load_conversation_messages()

    # Show suggestions if no messages
    if not st.session_state.messages:
        render_suggestions()

    # Display chat messages
    render_chat_messages()

    # Chat input
    render_chat_input()


def load_conversation_messages():
    """Load messages for the current conversation."""
    try:
        messages = get_conversation_messages(
            st.session_state.token,
            st.session_state.conversation_id,
        )
        st.session_state.messages = [
            {
                "role": msg["role"],
                "content": msg["content"],
                "sources": msg.get("sources", []),
            }
            for msg in messages
        ]
    except Exception as e:
        st.error(f"Erro ao carregar conversa: {e}")


def render_suggestions():
    """Render query suggestions."""
    st.markdown("### 💡 Sugestões de perguntas")

    try:
        suggestions = get_suggestions(st.session_state.token)

        cols = st.columns(2)
        for i, suggestion in enumerate(suggestions[:6]):
            with cols[i % 2]:
                if st.button(
                    f"🔍 {suggestion}",
                    key=f"suggestion_{i}",
                    use_container_width=True,
                ):
                    handle_user_message(suggestion)

    except Exception:
        # Show default suggestions if API fails
        default_suggestions = [
            "Quais foram as decisões da última reunião?",
            "O que foi discutido sobre o deploy?",
            "Quais são os action items pendentes?",
        ]
        cols = st.columns(2)
        for i, suggestion in enumerate(default_suggestions):
            with cols[i % 2]:
                if st.button(
                    f"🔍 {suggestion}",
                    key=f"suggestion_{i}",
                    use_container_width=True,
                ):
                    handle_user_message(suggestion)


def render_chat_messages():
    """Render chat message history."""
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

            # Show sources for assistant messages
            if msg["role"] == "assistant" and msg.get("sources"):
                render_sources_expander(msg["sources"])


def render_chat_input():
    """Render the chat input box."""
    if prompt := st.chat_input("Faça uma pergunta sobre suas reuniões..."):
        handle_user_message(prompt)


def handle_user_message(message: str):
    """
    Handle a user message.

    Args:
        message: User's message
    """
    # Add user message to chat
    st.session_state.messages.append({
        "role": "user",
        "content": message,
        "sources": [],
    })

    # Display user message
    with st.chat_message("user"):
        st.markdown(message)

    # Get AI response
    with st.chat_message("assistant"):
        with st.spinner("Buscando nas reuniões..."):
            try:
                response = send_message(
                    token=st.session_state.token,
                    message=message,
                    conversation_id=st.session_state.conversation_id,
                )

                # Update conversation ID
                st.session_state.conversation_id = response.get("conversation_id")

                # Display response
                st.markdown(response["response"])

                # Show sources
                sources = response.get("sources", [])
                if sources:
                    render_sources_expander(sources)

                # Add to message history
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response["response"],
                    "sources": sources,
                })

                # Show metrics
                col1, col2 = st.columns(2)
                with col1:
                    st.caption(f"⏱️ {response.get('latency_ms', 0)}ms")
                with col2:
                    st.caption(f"🔤 {response.get('tokens_used', 0)} tokens")

            except Exception as e:
                error_msg = f"Erro ao processar mensagem: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg,
                    "sources": [],
                })
