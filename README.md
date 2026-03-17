# Blis AI Travel Assistant

Assistente de viagem multi-agente construído com **FastAPI**, **LangGraph** e **GPT-4o-mini**, com RAG via **pgvector** e busca em tempo real via **Tavily**.

## Índice

- [Visão Geral](#visão-geral)
- [Arquitetura](#arquitetura)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Pré-requisitos](#pré-requisitos)
- [Configuração e Execução](#configuração-e-execução)
- [Variáveis de Ambiente](#variáveis-de-ambiente)
- [Endpoints da API](#endpoints-da-api)
- [Ingestão de Documentos](#ingestão-de-documentos)
- [Testes](#testes)
- [Como usei IA no desenvolvimento](#como-usei-ia-no-desenvolvimento)

---

## Visão Geral

Este projeto implementa uma API de assistente de viagem que utiliza múltiplos agentes especializados orquestrados pelo LangGraph. O sistema é capaz de:

- **Responder perguntas frequentes** sobre políticas de bagagem, check-in e documentação de viagem usando RAG (Retrieval-Augmented Generation) com base de conhecimento vetorizada no PostgreSQL (pgvector)
- **Buscar informações em tempo real** como preços de passagens, status de voos e promoções via Tavily Search
- **Combinar ambas as fontes** quando a pergunta exige conhecimento interno e dados atualizados
- **Manter contexto de sessão** com persistência de estado no Redis via `langgraph-checkpoint-redis`
- **Transmitir respostas em tempo real** token a token via Server-Sent Events (SSE)

## Arquitetura

O sistema segue uma arquitetura de orquestração baseada em grafo de estados (StateGraph do LangGraph):

```mermaid
graph TD
    Client["Cliente HTTP"] -->|POST /chat ou /chat/stream| API["FastAPI"]
    API --> Router["Router Node<br/>(GPT-4o-mini + Structured Output)"]

    Router -->|route = faq| FAQ["FAQ Agent<br/>(RAG + pgvector)"]
    Router -->|route = search| Search["Search Agent<br/>(Tavily)"]
    Router -->|route = both| FAQ

    FAQ -->|route = both| Search
    FAQ -->|route = faq| Synth["Synthesizer"]
    Search --> Synth

    Synth -->|AIMessage| API
    API -->|JSON ou SSE| Client

    subgraph Infraestrutura
        PG["PostgreSQL + pgvector"]
        Redis["Redis"]
    end

    FAQ -.->|similarity_search| PG
    API -.->|checkpoint / sessão| Redis
```

### Fluxo de Decisão do Router

O **Router Node** utiliza GPT-4o-mini com structured output (Pydantic) para classificar a intenção do usuário em três rotas:

| Rota | Quando é acionada | Agente(s) executado(s) |
|------|-------------------|----------------------|
| `faq` | Políticas de bagagem, check-in, documentação, regras de companhias aéreas | FAQ Agent → Synthesizer |
| `search` | Informações em tempo real, preços, voos, notícias | Search Agent → Synthesizer |
| `both` | Pergunta mista que se beneficia de ambas as fontes | FAQ Agent → Search Agent → Synthesizer |

### Persistência de Sessão

O estado do grafo (histórico de mensagens, rota escolhida, respostas parciais) é persistido no **Redis** via `AsyncRedisSaver`, permitindo que conversas sejam retomadas pelo `session_id`.

## Estrutura do Projeto

```
├── app/
│   ├── main.py                    # App FastAPI, lifespan e endpoints
│   ├── config.py                  # Configurações com pydantic-settings (lazy loading)
│   ├── models/
│   │   └── schemas.py             # Modelos Pydantic (request/response)
│   ├── agents/
│   │   ├── state.py               # AgentState (TypedDict do LangGraph)
│   │   ├── graph.py               # Definição do StateGraph e compilação
│   │   └── nodes/
│   │       ├── router.py          # Classificação de intenção
│   │       ├── faq.py             # RAG com pgvector
│   │       ├── search.py          # Busca web com Tavily
│   │       └── synthesizer.py     # Consolidação de respostas
│   ├── rag/
│   │   ├── vector_store.py        # Setup do PGVectorStore
│   │   └── ingest.py              # Carregamento e split de documentos
│   ├── tools/
│   │   └── web_search.py          # Wrapper do TavilySearchResults
│   └── core/
│       ├── logging.py             # Configuração do structlog
│       └── deps.py                # Dependências FastAPI (graph singleton)
├── knowledge_base/
│   └── documents/                 # Documentos de políticas de bagagem
│       ├── latam_bagagem.txt
│       ├── gol_bagagem.txt
│       └── azul_bagagem.txt
├── scripts/
│   └── ingest_documents.py        # Script de ingestão de documentos
├── tests/
│   ├── conftest.py                # Fixtures (mock vector store, graph, async client)
│   ├── test_api.py                # Testes dos endpoints HTTP
│   ├── test_router.py             # Testes do Router Node
│   ├── test_faq_agent.py          # Testes do FAQ Agent
│   ├── test_search_agent.py       # Testes do Search Agent
│   └── test_rag.py                # Testes do pipeline de ingestão
├── docker-compose.yml             # 3 serviços: app, redis, postgres
├── Dockerfile                     # Multi-stage build (Python 3.12-slim)
└── pyproject.toml                 # Dependências e configuração de ferramentas
```

## Pré-requisitos

- **Docker** e **Docker Compose** instalados
- Chave de API da **OpenAI** (`OPENAI_API_KEY`)
- Chave de API do **Tavily** (`TAVILY_API_KEY`)

## Configuração e Execução

### 1. Clonar o repositório

```bash
git clone <repo-url>
cd blis-ai-tech-test
```

### 2. Criar o arquivo `.env`

```bash
cp .env.example .env   # se existir, ou criar manualmente:
```

```dotenv
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...
```

### 3. Subir os serviços com Docker Compose

```bash
docker compose up --build
```

Isso irá iniciar três containers:

| Serviço | Porta | Descrição |
|---------|-------|-----------|
| `app` | 8000 | API FastAPI |
| `redis` | 6379 | Persistência de sessão (LangGraph checkpointer) |
| `postgres` | 5432 | Vector store pgvector (RAG) |

A API estará disponível em `http://localhost:8000`.

### 4. Ingerir documentos na base de conhecimento

Após os containers estarem rodando, execute o script de ingestão para vetorizar os documentos de FAQ:

```bash
docker compose exec app python scripts/ingest_documents.py
```

Este script carrega os arquivos `.txt` da pasta `knowledge_base/documents/`, divide em chunks e armazena os embeddings no PostgreSQL.

### 5. Verificar a saúde dos serviços

```bash
curl http://localhost:8000/health
```

Resposta esperada:

```json
{
  "status": "healthy",
  "redis": "ok",
  "postgres": "ok"
}
```

## Variáveis de Ambiente

| Variável | Obrigatória | Padrão | Descrição |
|----------|:-----------:|--------|-----------|
| `OPENAI_API_KEY` | Sim | — | Chave de API da OpenAI |
| `OPENAI_MODEL` | Não | `gpt-4o-mini` | Modelo LLM para geração de texto |
| `EMBEDDING_MODEL` | Não | `text-embedding-3-small` | Modelo de embeddings (dimensão 1536) |
| `TAVILY_API_KEY` | Sim | — | Chave de API do Tavily Search |
| `REDIS_URL` | Não | `redis://localhost:6379` | URL de conexão do Redis |
| `POSTGRES_URL` | Não | `postgresql+psycopg://blis:blis_secret@localhost:5432/blis_ai` | URL de conexão do PostgreSQL |
| `LOG_LEVEL` | Não | `INFO` | Nível de log (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `LOG_FORMAT` | Não | `console` | Formato de log (`console` ou `json`) |
| `RAG_CHUNK_SIZE` | Não | `800` | Tamanho dos chunks para split de documentos |
| `RAG_CHUNK_OVERLAP` | Não | `200` | Sobreposição entre chunks |
| `RAG_TOP_K` | Não | `4` | Número de documentos retornados na busca por similaridade |

> **Nota:** Ao rodar com Docker Compose, as URLs padrão do Redis e PostgreSQL apontam para os hostnames dos containers (`redis` e `postgres`). O arquivo `.env` é carregado automaticamente via `env_file` no `docker-compose.yml`.

## Endpoints da API

### `POST /chat` — Chat síncrono

Envia uma mensagem e recebe a resposta completa.

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "usuario-123",
    "message": "Qual o limite de bagagem de mão na LATAM?"
  }'
```

Resposta:

```json
{
  "session_id": "usuario-123",
  "message": "A LATAM permite uma bagagem de mão de até 10kg...",
  "agent_used": "faq"
}
```

### `POST /chat/stream` — Chat com streaming (SSE)

Envia uma mensagem e recebe a resposta token a token via Server-Sent Events.

```bash
curl -N -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "usuario-123",
    "message": "Quanto custa uma passagem para Lisboa?"
  }'
```

Eventos recebidos:

```
event: message
data: {"token": "Atualmente", "agent": "search_agent"}

event: message
data: {"token": ", os preços", "agent": "search_agent"}

...

event: done
data: {"status": "complete"}
```

### `GET /health` — Health check

Verifica a conectividade com Redis e PostgreSQL.

```bash
curl http://localhost:8000/health
```

## Ingestão de Documentos

A base de conhecimento (RAG) é alimentada por arquivos `.txt` na pasta `knowledge_base/documents/`. Atualmente contém políticas de bagagem de três companhias aéreas:

- `latam_bagagem.txt`
- `gol_bagagem.txt`
- `azul_bagagem.txt`

### Como funciona a ingestão

1. Os arquivos `.txt` são carregados como `Document` do LangChain
2. Cada documento é dividido em chunks com `RecursiveCharacterTextSplitter` (padrão: 800 caracteres com 200 de sobreposição)
3. Os chunks são vetorizados com `text-embedding-3-small` (dimensão 1536) e armazenados na tabela `faq_documents` do PostgreSQL via pgvector

### Executar a ingestão

```bash
docker compose exec app python scripts/ingest_documents.py
```

Para adicionar novos documentos, basta colocar arquivos `.txt` na pasta `knowledge_base/documents/` e executar o script novamente.

## Testes

O projeto utiliza **pytest** com **pytest-asyncio** para testes assíncronos. Os testes usam mocks para isolar a lógica dos agentes sem depender de APIs externas.

### Executar os testes

```bash
# Com o ambiente local configurado
pip install -e ".[dev]"
pytest -v

# Ou via Docker
docker compose exec app pytest -v
```

### Cobertura dos testes

| Arquivo de teste | O que testa |
|-----------------|-------------|
| `test_api.py` | Endpoints HTTP (POST /chat, GET /health, validação) |
| `test_router.py` | Classificação de intenção (faq, search, fallback) |
| `test_faq_agent.py` | Recuperação RAG e geração de resposta |
| `test_search_agent.py` | Busca web e sumarização de resultados |
| `test_rag.py` | Pipeline de ingestão (load, split, ingest) |

Os testes utilizam `MemorySaver` como checkpointer e `MagicMock` para o vector store, permitindo execução sem infraestrutura externa.

## Como usei IA no desenvolvimento

### Ferramenta utilizada

**Cursor IDE** com **Claude (Opus)** como modelo principal de assistência.

### MCPs configurados

- **Context7** — Consulta de documentação atualizada de bibliotecas (LangGraph, langchain-postgres, langgraph-checkpoint-redis). Fundamental para lidar com APIs que mudam frequentemente entre versões.
- **Playwright** — Testes e validação de comportamento no browser quando necessário.
- **GitLens** — Visualização e navegação no histórico de alterações durante o desenvolvimento.

### Exemplos concretos de como a IA ajudou

**Desenho da arquitetura multi-agente**
A IA ajudou a definir a estrutura do StateGraph do LangGraph — a separação entre Router, FAQ Agent, Search Agent e Synthesizer, incluindo as conditional edges para o roteamento condicional entre `faq`, `search` e `both`. O diagrama de fluxo foi iterado em conversa até chegar na versão final.

**Geração de código e estruturação do projeto**
O scaffolding inicial do projeto (estrutura de pastas, `pyproject.toml`, Dockerfile multi-stage, `docker-compose.yml`) foi gerado com assistência da IA, acelerando significativamente o setup. A configuração do `pydantic-settings` com lazy loading via proxy também foi sugerida pela IA para evitar erros de importação circular.

**Integração com langchain-postgres e pgvector**
A integração com `PGEngine` e `PGVectorStore` do `langchain-postgres` exigiu consultas ao Context7 para obter a API correta, já que a biblioteca mudou a interface entre versões. A IA ajudou a navegar essas mudanças e gerar o código compatível com a versão mais recente.

**Configuração do AsyncRedisSaver**
A persistência de sessão com `langgraph-checkpoint-redis` foi configurada com auxílio da IA, especialmente o pattern de async context manager no lifespan do FastAPI e a chamada ao `asetup()`.

**Streaming SSE**
A implementação do endpoint de streaming com `sse-starlette` e `astream(stream_mode="messages")` do LangGraph foi desenvolvida em conjunto com a IA, incluindo o tratamento de chunks (tuple unpacking de message + metadata) e os eventos de `done`/`error`.

**Testes com mocks assíncronos**
A estrutura de testes com `pytest-asyncio`, `AsyncMock`, `MagicMock` e `MemorySaver` como substituto do Redis checkpointer foi sugerida e refinada pela IA, garantindo que os testes rodem sem dependências externas.

### O que funcionou bem

- **Velocidade de prototipação** — A IA acelerou drasticamente a criação do boilerplate e das integrações
- **Consulta de APIs atualizadas via Context7** — Evitou erros causados por documentação desatualizada no treinamento do modelo
- **Debugging de integrações** — A IA ajudou a diagnosticar problemas de conexão entre serviços no Docker Compose e incompatibilidades de versões de bibliotecas
- **Refatoração iterativa** — Mudanças estruturais (como mover de `PGVector` para `PGVectorStore` com `PGEngine`) foram realizadas de forma segura com assistência da IA

### O que precisou de correção manual

- **Tipos e assinaturas de funções** — Em alguns casos, a IA gerou código com assinaturas de métodos que não correspondiam à versão exata da biblioteca instalada, exigindo ajustes manuais após consultar a documentação
- **Configuração do Docker Compose** — O healthcheck do PostgreSQL e a ordem de dependências (`depends_on` com `condition: service_healthy`) precisaram de ajuste fino manual
- **Structured output do LangGraph** — O formato exato de retorno dos nodes (dicts parciais do estado) e a interação com o `add_messages` reducer exigiram experimentação manual para funcionar corretamente
- **Tratamento de edge cases no streaming** — A filtragem de chunks válidos no SSE (verificar se é tuple, se tem content, etc.) precisou de iteração manual com testes reais
