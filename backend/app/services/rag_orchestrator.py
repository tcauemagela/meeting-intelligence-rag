"""
RAG Orchestrator - Orchestrates the complete RAG pipeline.
Handles query processing, retrieval, and response generation.
"""

import logging
import time
from typing import List, Optional

import anthropic

from app.config import get_settings
from app.models.schemas import ChatResponse, SearchFilters, SearchResult, Source
from app.services.vector_store_service import VectorStoreService
from app.utils.prompts import CONTEXT_TEMPLATE, SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class RAGOrchestrator:
    """
    Orchestrator for the RAG pipeline.

    Follows Single Responsibility Principle - orchestrates RAG flow only.
    """

    def __init__(
        self,
        vector_store: Optional[VectorStoreService] = None,
        anthropic_api_key: Optional[str] = None,
    ):
        """
        Initialize RAGOrchestrator.

        Args:
            vector_store: VectorStoreService instance
            anthropic_api_key: Anthropic API key
        """
        settings = get_settings()
        self.vector_store = vector_store or VectorStoreService()
        self.anthropic_api_key = anthropic_api_key or settings.anthropic_api_key
        self.llm_model = settings.llm_model
        self.top_k = settings.retrieval_top_k
        self.rerank_top_k = settings.rerank_top_k

        if not self.anthropic_api_key:
            raise ValueError("Anthropic API key is required")

        self.client = anthropic.Anthropic(api_key=self.anthropic_api_key)

    def process_query(
        self,
        query: str,
        filters: Optional[SearchFilters] = None,
        conversation_history: Optional[List[dict]] = None,
    ) -> tuple[str, List[Source], int, int]:
        """
        Process a user query through the RAG pipeline.

        Args:
            query: User query
            filters: Optional search filters
            conversation_history: Optional conversation history for context

        Returns:
            Tuple of (response, sources, tokens_used, latency_ms)
        """
        start_time = time.time()

        # Step 1: Retrieve relevant chunks
        search_results = self.vector_store.search(
            query=query,
            top_k=self.top_k,
            filters=filters,
        )

        if not search_results:
            return (
                "Não encontrei informações relevantes nas reuniões indexadas para responder sua pergunta.",
                [],
                0,
                int((time.time() - start_time) * 1000),
            )

        # Step 2: Build context from search results
        context = self._build_context(search_results)

        # Step 3: Generate response with LLM
        response, tokens_used = self._generate_response(
            query=query,
            context=context,
            conversation_history=conversation_history,
        )

        # Step 4: Build sources
        sources = self._build_sources(search_results[: self.rerank_top_k])

        latency_ms = int((time.time() - start_time) * 1000)

        logger.info(
            f"Processed query in {latency_ms}ms, {len(sources)} sources, {tokens_used} tokens"
        )

        return response, sources, tokens_used, latency_ms

    def _build_context(self, results: List[SearchResult]) -> str:
        """
        Build context string from search results.

        Args:
            results: List of SearchResult

        Returns:
            Formatted context string
        """
        context_parts = []

        for i, result in enumerate(results, 1):
            # Build deep link
            deep_link = ""
            if result.video_url:
                deep_link = f"{result.video_url}#t={result.timestamp_seconds}"

            source_context = CONTEXT_TEMPLATE.format(
                source_number=i,
                video_title=result.video_title,
                meeting_date=result.meeting_date or "Data não disponível",
                timestamp_start=result.timestamp_start,
                deep_link=deep_link,
                participants=", ".join(result.participants) if result.participants else "Não especificado",
                content=result.content,
            )
            context_parts.append(source_context)

        return "\n\n---\n\n".join(context_parts)

    def _generate_response(
        self,
        query: str,
        context: str,
        conversation_history: Optional[List[dict]] = None,
    ) -> tuple[str, int]:
        """
        Generate response using LLM.

        Args:
            query: User query
            context: Context from search results
            conversation_history: Optional conversation history

        Returns:
            Tuple of (response_text, tokens_used)
        """
        # Build messages
        messages = []

        # Add conversation history if available
        if conversation_history:
            for msg in conversation_history[-10:]:  # Last 10 messages
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"],
                })

        # Add current query with context
        user_message = f"""## Contexto das Reuniões

{context}

---

## Pergunta do Usuário
{query}"""

        messages.append({
            "role": "user",
            "content": user_message,
        })

        # Call LLM
        response = self.client.messages.create(
            model=self.llm_model,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=messages,
        )

        response_text = response.content[0].text
        tokens_used = response.usage.input_tokens + response.usage.output_tokens

        return response_text, tokens_used

    def _build_sources(self, results: List[SearchResult]) -> List[Source]:
        """
        Build Source objects from search results.

        Args:
            results: List of SearchResult

        Returns:
            List of Source objects
        """
        sources = []

        for result in results:
            # Build deep link
            deep_link = ""
            if result.video_url:
                deep_link = f"{result.video_url}#t={result.timestamp_seconds}"

            # Extract excerpt (first 200 chars)
            excerpt = result.content[:200] + "..." if len(result.content) > 200 else result.content

            sources.append(
                Source(
                    video_title=result.video_title,
                    video_url=result.video_url,
                    timestamp=result.timestamp_start,
                    timestamp_seconds=result.timestamp_seconds,
                    deep_link=deep_link,
                    excerpt=excerpt,
                    relevance_score=result.score,
                )
            )

        return sources

    def extract_filters_from_query(self, query: str) -> tuple[str, SearchFilters]:
        """
        Extract implicit filters from query using LLM.

        Args:
            query: User query

        Returns:
            Tuple of (cleaned_query, filters)
        """
        # Simple extraction prompt
        extraction_prompt = """Analise a pergunta abaixo e extraia filtros implícitos.
Retorne um JSON com os campos encontrados:
- project: nome do projeto mencionado (ou null)
- participants: lista de nomes de pessoas mencionadas (ou [])
- date_reference: referência temporal como "última semana", "novembro" (ou null)

Pergunta: {query}

Responda apenas com o JSON, sem explicações."""

        try:
            response = self.client.messages.create(
                model=self.llm_model,
                max_tokens=256,
                messages=[{
                    "role": "user",
                    "content": extraction_prompt.format(query=query),
                }],
            )

            import json
            filters_dict = json.loads(response.content[0].text)

            filters = SearchFilters(
                project=filters_dict.get("project"),
                participants=filters_dict.get("participants", []),
            )

            # TODO: Parse date_reference into actual dates

            return query, filters

        except Exception as e:
            logger.warning(f"Failed to extract filters: {e}")
            return query, SearchFilters()
