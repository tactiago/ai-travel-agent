# Blis AI Travel Assistant

Assistente de viagem multi-agente com **FastAPI**, **LangGraph**, **GPT-4o-mini**, RAG (pgvector) e busca em tempo real (Tavily).

## Configuração e Execução

**Pré-requisitos:** Docker, Docker Compose, chaves de API OpenAI e Tavily.

```bash
git clone <repo-url>
cd blis-ai-tech-test

cp .env.example .env
# Edite .env e preencha OPENAI_API_KEY e TAVILY_API_KEY

docker compose up --build
```

Na primeira execução, a **ingestão dos documentos** da base de conhecimento (RAG) ocorre automaticamente no startup da aplicação. Documentos já ingeridos são ignorados nas próximas execuções.

**Acesse a aplicação em http://localhost:3000** para interagir com o chat.

---

## Arquitetura

O sistema usa um grafo de estados (LangGraph) com roteamento condicional:

```mermaid
graph TD
    Client["Cliente HTTP"] -->|POST /chat ou /chat/stream| API["FastAPI"]
    API --> Router["Router Node<br/>(GPT-4o-mini + Structured Output)"]

    Router -->|route = faq| FAQ["FAQ Agent<br/>(RAG + pgvector)"]
    Router -->|route = search| Search["Search Agent<br/>(Tavily)"]
    Router -->|route = both| FAQ
    Router -->|route = out_of_scope| OOS["Out of Scope"]

    FAQ -->|route = both| Search
    FAQ -->|route = faq| Synth["Synthesizer"]
    Search --> Synth

    Synth -->|AIMessage| API
    OOS -->|AIMessage| API
    API -->|JSON ou SSE| Client

    subgraph Infraestrutura
        PG["PostgreSQL + pgvector"]
        Redis["Redis"]
    end

    FAQ -.->|similarity_search| PG
    API -.->|checkpoint / sessão| Redis
```

| Rota | Quando | Agente(s) |
|------|--------|-----------|
| `faq` | Políticas de bagagem, check-in, documentação | FAQ Agent → Synthesizer |
| `search` | Preços, status de voos, promoções em tempo real | Search Agent → Synthesizer |
| `both` | Pergunta mista (políticas + dados atuais) | FAQ → Search → Synthesizer |
| `out_of_scope` | Pergunta fora do tema (ex.: matemática) | Resposta fixa explicando o escopo |

**Persistência:** Redis (`langgraph-checkpoint-redis`) mantém o estado da conversa por `session_id`.

### Limites de Escopo

O Router aplica boundaries na primeira interpretação. O assistente responde apenas sobre **viagens aéreas** (bagagem, check-in, documentação, preços, status de voos, regras de companhias). Perguntas claramente fora do escopo recebem uma mensagem explicando o que o assistente pode responder.

### Contexto de Conversa

Perguntas de acompanhamento ("E a bagagem?", "De onde para onde?") são tratadas com histórico: um módulo de **query rewriting** reescreve a pergunta com o contexto antes de buscar no RAG ou na web. Router, FAQ, Search e Synthesizer recebem as últimas 10 mensagens.

### Respostas em Markdown

Respostas longas ou estruturadas usam Markdown (listas, tabelas, negrito). O frontend renderiza com `react-markdown` e `remark-gfm`.

---

## Frontend

Interface de chat em **React 19**, **Vite**, **TypeScript** e **shadcn/ui**, servida por nginx no container `web`. O nginx faz proxy de `/api/*` para o FastAPI, eliminando CORS.

- Streaming token a token via SSE
- Chevron colapsável ao lado de "Blis" exibe as etapas do pipeline (Router → Agent → Synthesizer)
- Renderização de Markdown nas respostas

---

## API

- `POST /chat` — Resposta síncrona
- `POST /chat/stream` — Resposta em streaming (SSE)
- `GET /health` — Status dos serviços

Corpo da requisição: `{"session_id": "uuid", "message": "texto"}`. Ver exemplos com `curl` no código ou documentação OpenAPI em `/docs`.

---

## Ingestão de Documentos

A base RAG usa arquivos `.txt` em `knowledge_base/documents/` (LATAM, Gol, Azul). A ingestão é automática no startup. Para reingestão manual:

```bash
docker compose exec app python scripts/ingest_documents.py
```

---

## Testes

```bash
pip install -e ".[dev]"
pytest -v

# ou via Docker
docker compose exec app pytest -v
```

Testes cobrem: endpoints HTTP, router (faq/search/out_of_scope), FAQ agent, Search agent, out_of_scope node, pipeline RAG. Usam `MemorySaver` e mocks para rodar sem infraestrutura externa.

---

## Implementações em relação ao teste técnico (PDF)

O PDF especifica uma API REST multi-agent com LangGraph, onde um **Orchestrator** decide qual agente (ou ambos) responde e consolida a resposta. Abaixo, como cada requisito foi implementado.

### Arquitetura multi-agent (Orchestrator)

O **Router** atua como orquestrador: usa GPT-4o-mini com `with_structured_output(RouteDecision)` para classificar a intenção em `faq`, `search` ou `both`. O **Synthesizer** consolida as respostas quando há FAQ e/ou Search. O grafo é um `StateGraph(AgentState)` com `add_conditional_edges` para rotear dinamicamente. O estado (`AgentState`) inclui `messages` (com reducer `add_messages`), `route`, `faq_response` e `search_response`.

### FAQ Agent (RAG)

Base de conhecimento em **PostgreSQL + pgvector** (`langchain-postgres`). Documentos `.txt` (LATAM, Gol, Azul) são carregados, divididos com `RecursiveCharacterTextSplitter` (800 chars, 200 overlap) e vetorizados com `text-embedding-3-small`. O FAQ Agent faz `asimilarity_search` com top-k=4, monta um prompt com o contexto recuperado e gera a resposta com o LLM. A ingestão é automática no startup; `get_ingested_sources()` consulta a tabela para ignorar documentos já presentes.

### Search Agent (Web Search)

Usa **Tavily** (`TavilySearchResults` do `langchain-community`) como tool de busca. O agente invoca `tool.ainvoke({"query": ...})`, recebe os resultados e os sumariza com o LLM para responder em português. Ideal para preços, status de voos, promoções e notícias em tempo real.

### Persistência de sessão (Redis)

**Obrigatório no PDF:** `langgraph-checkpoint-redis`. O `AsyncRedisSaver` é instanciado no lifespan do FastAPI com `from_conn_string(redis_url)` e usado como `checkpointer` no `graph.compile()`. O `session_id` do request vira `thread_id` no config (`configurable: { thread_id }`), permitindo retomar conversas. O Redis sobe no Docker Compose junto da aplicação.

### Endpoints REST

- **POST /chat** — Recebe `{"session_id": "...", "message": "..."}`, retorna `{"session_id", "message", "agent_used"}`. Implementação síncrona com `graph.ainvoke()`.
- **POST /chat/stream** — Mesmo body, resposta via **SSE** (diferencial). Usa `sse-starlette`, `graph.astream(stream_mode=["updates", "messages"])` e emite eventos `step_start`, `step_complete`, `message`, `done`, `error` para o frontend acompanhar o pipeline em tempo real.

### Diferenciais implementados

- **Streaming SSE** — Resposta token a token, com visibilidade de qual nó está executando.
- **Testes** — pytest + pytest-asyncio, mocks para LLM/vector store/Tavily, `MemorySaver` no lugar do Redis para testes isolados.
- **Logging estruturado** — structlog com formato console ou JSON.
- **Tipagem forte** — Pydantic em schemas (ChatRequest, ChatResponse, HealthResponse), RouteDecision e modelos de estado.

### Extensões além do PDF

- **Rota `out_of_scope`** — Boundaries no Router para perguntas fora do tema; resposta fixa explicando o escopo.
- **Contexto de conversa** — Query rewriting e histórico nos prompts para perguntas de acompanhamento.
- **Respostas em Markdown** — Formatação estruturada nas respostas longas.
- **Frontend React** — Chat com streaming, pipeline colapsável e renderização de Markdown.

---

## Como usei IA no desenvolvimento

**Modelos e fluxo:** A **principal implementação** foi feita com **Claude Opus 4.6** — arquitetura, agentes, RAG, streaming, integrações e frontend. Usei a skill de **brainstorming** do plugin Superpowers para planejar o design antes de codar. Para tarefas menores (ajustes, refatoração, testes pontuais), usei **Composer 1.5** para equilibrar custo e velocidade.

**Context7 (MCP):** Consulta de documentação atualizada de LangGraph, langchain-postgres e langgraph-checkpoint-redis. Essencial para APIs em evolução (ex.: PGVectorStore + PGEngine, `ainit_vectorstore_table`, `AsyncRedisSaver.asetup()`).

**Exemplos técnicos de implementação com Opus 4.6:**
- **StateGraph e conditional edges** — Definição do grafo, `_route_after_router` e `_route_after_faq`, integração com `add_messages` reducer e retorno parcial dos nodes (`{"route": ...}`, `{"faq_response": ...}`).
- **Streaming SSE** — `astream(stream_mode=["updates", "messages"])`, unpacking de chunks `(message, metadata)`, filtragem por `langgraph_node`, eventos granulares para o frontend.
- **AsyncRedisSaver** — Pattern de async context manager no lifespan, `await checkpointer.asetup()`, injeção do checkpointer no `build_graph`.
- **RAG com pgvector** — `PGEngine.from_connection_string`, `ainit_vectorstore_table`, `PGVectorStore.create`, ingestão com skip de documentos já presentes.
- **Query rewriting** — Módulo `context.py` com `rewrite_query_with_context` (LLM reescreve a pergunta com histórico) antes de RAG e Search.
- **Frontend** — Scaffold React + Vite + shadcn/ui, hook `use-chat` com parsing SSE via `ReadableStream` e `TextDecoder`, nginx como proxy reverso.

**O que funcionou bem:** Velocidade de prototipação, Context7 para APIs atualizadas, debugging de integrações Docker e LangGraph.

**Ajustes manuais:** Tipos e assinaturas (versões de libs), healthcheck do Postgres, edge cases no streaming (chunks sem `content`, ordem de eventos).
