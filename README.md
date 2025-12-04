# 🎬 Meeting Intelligence RAG System

Sistema de busca inteligente em transcrições de reuniões com timestamps.

## ✨ Stack Simplificada

- **SQLite** - Banco de dados local (arquivo)
- **ChromaDB** - Vector store local (pasta)
- **FastAPI** - Backend API
- **Streamlit** - Frontend

**Sem servidores externos!** Tudo roda local.

---

## 🔑 Configuração (3 API Keys)

Você só precisa de:

| Serviço | Para quê | Onde pegar |
|---------|----------|------------|
| **Notion** | Ler suas reuniões | [notion.so/my-integrations](https://notion.so/my-integrations) |
| **OpenAI** | Gerar embeddings | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| **Anthropic** | Claude responder | [console.anthropic.com](https://console.anthropic.com) |

---

## 🚀 Como Rodar

### Opção 1: Sem Docker (mais simples)

```bash
# 1. Clone e entre na pasta
cd meeting-intelligence-rag

# 2. Crie o .env
cp .env.example .env
# Edite o .env com suas API keys

# 3. Instale dependências
cd backend
pip install -r requirements.txt

# 4. Rode o backend
python -m uvicorn app.main:app --reload

# 5. Em outro terminal, rode o frontend
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

### Opção 2: Com Docker

```bash
# 1. Configure o .env
cp .env.example .env
# Edite com suas API keys

# 2. Suba tudo
docker-compose up -d
```

---

## 🌐 Acessos

- **Frontend:** http://localhost:8501
- **API:** http://localhost:8000
- **Docs:** http://localhost:8000/docs

---

## 📁 Onde ficam os dados

```
meeting-intelligence-rag/
└── data/
    ├── database.sqlite    ← Usuários, conversas, histórico
    └── chroma_data/       ← Vetores dos chunks
```

---

## 📋 Configuração do Notion

1. Vá em [notion.so/my-integrations](https://notion.so/my-integrations)
2. Crie uma nova integration
3. Copie a API key para o `.env`
4. No seu database de reuniões, clique em "..." → "Add connections" → selecione sua integration
5. Copie o Database ID (está na URL do database) para o `.env`

### Propriedades recomendadas no Database:

| Propriedade | Tipo | Descrição |
|-------------|------|-----------|
| Título | Title | Nome da reunião |
| Data | Date | Data da reunião |
| Participantes | Multi-select | Quem participou |
| Projeto | Select | Projeto relacionado |
| Link do Vídeo | URL | Link para o vídeo gravado |
| Tags | Multi-select | Tags/categorias |

---

## 💡 Como funciona

1. **Ingestão:** Sistema busca reuniões no Notion, divide em chunks de 60s, gera embeddings
2. **Pergunta:** Você pergunta algo no chat
3. **Busca:** Sistema encontra chunks similares à pergunta
4. **Resposta:** Claude responde baseado nos chunks, citando fontes com timestamps

---

## 📝 Licença

MIT
