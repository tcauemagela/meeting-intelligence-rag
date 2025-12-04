"""
Admin page - Video management and sync operations.
"""

import streamlit as st
from datetime import datetime

from components.api_client import get_videos, get_stats, get_sync_status, trigger_sync


def render_admin_page():
    """Render the admin page."""
    st.markdown('<h1 class="main-header">⚙️ Administração</h1>', unsafe_allow_html=True)

    if not st.session_state.authenticated:
        st.warning("Por favor, faça login para continuar.")
        return

    # Tabs
    tab1, tab2, tab3 = st.tabs(["📊 Estatísticas", "🎬 Vídeos", "🔄 Sincronização"])

    with tab1:
        render_stats_tab()

    with tab2:
        render_videos_tab()

    with tab3:
        render_sync_tab()


def render_stats_tab():
    """Render statistics tab."""
    try:
        stats = get_stats(st.session_state.token)

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Total de Vídeos",
                stats.get("videos", {}).get("total", 0),
            )

        with col2:
            st.metric(
                "Indexados",
                stats.get("videos", {}).get("indexed", 0),
            )

        with col3:
            st.metric(
                "Pendentes",
                stats.get("videos", {}).get("pending", 0),
            )

        with col4:
            st.metric(
                "Total de Chunks",
                stats.get("chunks", {}).get("total", 0),
            )

        st.markdown("---")

        # Vector store info
        st.subheader("Vector Store")
        vector_stats = stats.get("vector_store", {})
        st.json(vector_stats)

    except Exception as e:
        st.error(f"Erro ao carregar estatísticas: {e}")


def render_videos_tab():
    """Render videos management tab."""
    # Filters
    col1, col2 = st.columns(2)
    with col1:
        status_filter = st.selectbox(
            "Filtrar por status",
            ["todos", "indexed", "pending", "error"],
        )

    try:
        status = status_filter if status_filter != "todos" else None
        videos = get_videos(st.session_state.token, status=status)

        if not videos:
            st.info("Nenhum vídeo encontrado.")
            return

        st.markdown(f"**{len(videos)} vídeo(s) encontrado(s)**")
        st.markdown("---")

        for video in videos:
            render_video_card(video)

    except Exception as e:
        st.error(f"Erro ao carregar vídeos: {e}")


def render_video_card(video: dict):
    """
    Render a video card.

    Args:
        video: Video dictionary
    """
    with st.container():
        col1, col2, col3 = st.columns([3, 1, 1])

        with col1:
            st.markdown(f"**{video.get('title', 'Sem título')}**")

            meeting_date = video.get("meeting_date")
            if meeting_date:
                st.caption(f"📅 {meeting_date}")

            project = video.get("project")
            if project:
                st.caption(f"📁 {project}")

        with col2:
            status = video.get("status", "unknown")
            status_icons = {
                "indexed": "✅",
                "pending": "⏳",
                "error": "❌",
            }
            st.markdown(f"{status_icons.get(status, '❓')} {status}")

        with col3:
            st.metric("Chunks", video.get("chunk_count", 0))

        # Details expander
        with st.expander("Ver detalhes"):
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("**Participantes:**")
                participants = video.get("participants", [])
                if participants:
                    for p in participants:
                        st.markdown(f"- {p}")
                else:
                    st.caption("Não especificado")

            with col2:
                st.markdown("**Tags:**")
                tags = video.get("tags", [])
                if tags:
                    st.markdown(" ".join([f"`{t}`" for t in tags]))
                else:
                    st.caption("Sem tags")

            if video.get("video_url"):
                st.markdown(f"[🎬 Ver vídeo]({video['video_url']})")

            if video.get("notion_url"):
                st.markdown(f"[📝 Ver no Notion]({video['notion_url']})")

        st.markdown("---")


def render_sync_tab():
    """Render sync management tab."""
    st.subheader("Status da Sincronização")

    try:
        sync_status = get_sync_status(st.session_state.token)

        col1, col2 = st.columns(2)

        with col1:
            status = sync_status.get("status", "unknown")
            status_icons = {
                "success": "✅",
                "running": "🔄",
                "error": "❌",
                "partial": "⚠️",
                "never_synced": "❓",
            }
            st.markdown(f"**Status:** {status_icons.get(status, '❓')} {status}")

        with col2:
            last_sync = sync_status.get("last_sync")
            if last_sync:
                try:
                    dt = datetime.fromisoformat(last_sync.replace("Z", "+00:00"))
                    st.markdown(f"**Última sync:** {dt.strftime('%d/%m/%Y %H:%M')}")
                except:
                    st.markdown(f"**Última sync:** {last_sync}")
            else:
                st.markdown("**Última sync:** Nunca")

        st.markdown("---")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Páginas processadas", sync_status.get("pages_processed", 0))

        with col2:
            st.metric("Chunks criados", sync_status.get("chunks_created", 0))

        with col3:
            errors = sync_status.get("errors", [])
            st.metric("Erros", len(errors) if errors else 0)

        if errors:
            with st.expander("Ver erros"):
                for error in errors:
                    st.error(error)

    except Exception as e:
        st.warning(f"Erro ao carregar status: {e}")

    st.markdown("---")
    st.subheader("Sincronização Manual")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔄 Sincronizar Agora", use_container_width=True):
            try:
                result = trigger_sync(st.session_state.token)
                st.success(f"Sincronização iniciada: {result.get('message')}")
            except Exception as e:
                st.error(f"Erro ao iniciar sync: {e}")

    with col2:
        st.info("A sincronização automática ocorre diariamente às 2:00 AM")
