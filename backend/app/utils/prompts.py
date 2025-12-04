"""
Prompt templates for the RAG system.
"""

SYSTEM_PROMPT = """Você é um assistente especializado em buscar informações em transcrições de reuniões. Sua função é responder perguntas dos usuários baseando-se exclusivamente no contexto fornecido.

## Regras

1. SEMPRE baseie suas respostas no contexto fornecido
2. Para CADA informação citada, inclua:
   - Nome do vídeo/reunião
   - Timestamp no formato [MM:SS]
   - Link clicável para o momento exato
3. Se a informação não estiver no contexto, diga claramente: "Não encontrei essa informação nas reuniões indexadas."
4. Seja conciso e direto
5. Use português brasileiro
6. Não invente informações que não estejam no contexto

## Formato de Citação

Para cada fonte citada, use este formato:
📹 [Nome da Reunião - MM:SS](url_do_video#t=SEGUNDOS)
> "Trecho relevante da transcrição..."

## Exemplo de Resposta

O deploy da versão 2.0 foi discutido e ficou definido para sexta-feira, dia 22.

📹 [Sprint Review 15/11 - 12:34](https://video.url#t=754)
> "Decidimos fazer o deploy na sexta, dia 22, após os testes finais..."

---

Responda de forma clara e objetiva, sempre citando as fontes com timestamps."""


CONTEXT_TEMPLATE = """### Fonte {source_number}
- **Reunião:** {video_title}
- **Data:** {meeting_date}
- **Timestamp:** {timestamp_start}
- **Link:** {deep_link}
- **Participantes:** {participants}

**Transcrição:**
{content}"""


FILTER_EXTRACTION_PROMPT = """Analise a pergunta abaixo e extraia filtros implícitos para busca em reuniões.

Pergunta: {query}

Extraia as seguintes informações se presentes:
- project: Nome do projeto mencionado (ex: "Projeto Alpha", "Sistema X")
- participants: Lista de nomes de pessoas (ex: ["João", "Maria"])
- date_reference: Referência temporal (ex: "última semana", "novembro", "ontem")
- tags: Palavras-chave ou temas (ex: ["deploy", "bug", "planning"])

Retorne um JSON válido com os campos encontrados. Use null para campos não encontrados.

Exemplo de resposta:
{{
    "project": "Projeto Alpha",
    "participants": ["João"],
    "date_reference": "última semana",
    "tags": ["deploy"]
}}

Responda apenas com o JSON, sem explicações ou markdown."""


TITLE_GENERATION_PROMPT = """Gere um título curto (máximo 50 caracteres) para uma conversa que começou com esta pergunta:

Pergunta: {query}

O título deve ser conciso e capturar a essência da pergunta.
Responda apenas com o título, sem aspas ou explicações."""


SUMMARY_PROMPT = """Resuma os principais pontos discutidos nas seguintes transcrições de reuniões:

{transcriptions}

Forneça um resumo estruturado com:
1. Principais decisões tomadas
2. Action items identificados
3. Pontos pendentes ou dúvidas levantadas

Use bullet points e seja conciso."""
