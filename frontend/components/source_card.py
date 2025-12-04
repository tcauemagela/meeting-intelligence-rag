"""
Source card component for displaying citations.
"""

import streamlit as st
from typing import Dict, Any


def render_source_card(source: Dict[str, Any], index: int):
    """
    Render a source citation card.

    Args:
        source: Source data
        index: Source index
    """
    with st.container():
        st.markdown(f"""
        <div class="source-card">
            <strong>📹 Fonte {index + 1}: {source.get('video_title', 'Vídeo')}</strong><br>
            <small>⏱️ Timestamp: {source.get('timestamp', '00:00')}</small>
            {f'<br><a href="{source.get("deep_link")}" target="_blank" class="timestamp-link">🔗 Ir para o momento</a>' if source.get('deep_link') else ''}
            <br><br>
            <em>"{source.get('excerpt', '')}"</em>
            <br><small>Relevância: {source.get('relevance_score', 0):.2%}</small>
        </div>
        """, unsafe_allow_html=True)


def render_sources_expander(sources: list):
    """
    Render an expander with all sources.

    Args:
        sources: List of source dictionaries
    """
    if not sources:
        return

    with st.expander(f"📚 Ver {len(sources)} fonte(s) citada(s)"):
        for i, source in enumerate(sources):
            render_source_card(source, i)
            if i < len(sources) - 1:
                st.markdown("---")
