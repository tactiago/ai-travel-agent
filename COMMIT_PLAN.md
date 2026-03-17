# Plano de Commits por Escopo

## Escopos identificados

| # | Escopo | Arquivos | Descrição |
|---|--------|----------|-----------|
| 1 | Auto-ingest | `app/rag/ingest.py`, `app/rag/vector_store.py`, `scripts/ingest_documents.py`, `app/main.py` (parcial) | Ingestão automática na inicialização, skip de docs já ingeridos |
| 2 | SSE + CORS | `app/main.py` (resto) | CORS middleware, streaming com step_start/step_complete/message |
| 3 | Context + out-of-scope + markdown | `app/agents/nodes/context.py`, `app/agents/nodes/out_of_scope.py`, `app/agents/nodes/router.py`, `app/agents/nodes/faq.py`, `app/agents/nodes/search.py`, `app/agents/nodes/synthesizer.py`, `app/agents/graph.py`, `tests/*` | Contexto de conversação, limites de escopo, respostas em Markdown |
| 4 | Frontend | `web/`, `docker-compose.yml` | React chat UI, Docker |
| 5 | Config e docs | `.env.example`, `.gitignore`, `README.md` | Configuração e documentação |

**Nota:** `app/main.py` tem alterações mistas (auto-ingest + CORS + SSE). Serão feitos 2 commits: primeiro auto-ingest (com `git add -p`), depois SSE+CORS.
