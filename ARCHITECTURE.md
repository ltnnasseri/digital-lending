# Architecture — LendIQ AI-Powered Digital Lending Platform

## System Overview

LendIQ is a cloud-native, full-stack lending platform that integrates LLM-powered AI at every stage of the loan lifecycle: application intake, credit decisioning, document intelligence, and applicant guidance.

---

## High-Level Architecture Diagram

```mermaid
flowchart TD
    subgraph client [Client Layer]
        A[React SPA\nVite + TypeScript]
    end

    subgraph api [API Layer — FastAPI]
        B[Auth Router\nJWT + RBAC]
        C[Applications Router]
        D[Decisions Router]
        E[Documents Router]
        F[Chat Router\nSSE Streaming]
    end

    subgraph ai [AI Services Layer]
        G[Credit Scorer\nLangChain LLMChain]
        H[Document Extractor\nOpenAI Vision]
        I[Chat Agent\nLangChain AgentExecutor]
        J[Prompt Templates\nVersioned Registry]
        K[Safety Layer\nInjection Detection]
    end

    subgraph data [Data Layer]
        L[(PostgreSQL\nApplications + Users)]
        M[(Redis\nConversation Memory\nLLM Cache)]
    end

    subgraph llm [LLM Providers]
        N[OpenAI\nGPT-4o]
        O[Anthropic\nClaude 3.5]
        P[Rules Engine\nFallback]
    end

    A -->|HTTPS + JWT| B
    A --> C
    A --> D
    A --> E
    A -->|SSE stream| F

    C --> L
    D --> G
    E --> H
    F --> I

    G --> J
    G --> K
    H --> K
    I --> J
    I --> K

    G -->|Primary| N
    G -->|Fallback| O
    G -->|Last resort| P

    H --> N
    I --> N
    I -->|History| M
    G -->|Cache| M

    C --> L
    B --> L
```

---

## Component Descriptions

### API Layer (FastAPI)

- **Auth Router** — OAuth2 password flow, JWT issuance, refresh, RBAC (applicant / officer / admin)
- **Applications Router** — CRUD for loan applications, status transitions, officer queue
- **Decisions Router** — Triggers AI credit scoring, stores results, returns explanations
- **Documents Router** — Handles multipart file upload, delegates to Document Extractor
- **Chat Router** — Manages conversation sessions, proxies to Chat Agent, streams SSE tokens

### AI Services Layer

| Service | File | Responsibility |
|---|---|---|
| Credit Scorer | `services/ai/credit_scorer.py` | LangChain LLMChain → structured credit score + explanation |
| Document Extractor | `services/ai/document_extractor.py` | OpenAI vision → structured field extraction |
| Chat Agent | `services/ai/chat_agent.py` | LangChain AgentExecutor + tools + Redis memory |
| Prompt Templates | `services/ai/prompt_templates.py` | Versioned, tested prompt registry |
| Safety Layer | `services/ai/safety.py` | Injection detection, PII guard, output validation |

### Data Layer

- **PostgreSQL** — Source of truth for users, applications, decisions, documents
- **Redis** — Conversation memory windows (LangChain `ConversationBufferWindowMemory`), LLM response cache (TTL-based), rate-limit counters

---

## AI Credit Scoring Flow

```mermaid
sequenceDiagram
    participant Officer
    participant API
    participant CreditScorer
    participant LangChain
    participant OpenAI
    participant Fallback

    Officer->>API: POST /decisions/{id}/score
    API->>CreditScorer: score(application_data)
    CreditScorer->>CreditScorer: Build PromptTemplate v2.1
    CreditScorer->>LangChain: LLMChain.invoke(inputs)
    LangChain->>OpenAI: GPT-4o request
    OpenAI-->>LangChain: Structured JSON response
    LangChain-->>CreditScorer: Parsed CreditScore output
    alt OpenAI unavailable
        LangChain->>Fallback: Anthropic Claude
        alt Anthropic also down
            Fallback-->>CreditScorer: Rules-based score
        end
    end
    CreditScorer-->>API: CreditDecision object
    API-->>Officer: decision + explanation
```

---

## AI Safety Architecture

```mermaid
flowchart LR
    userInput[User Message] --> inputSanitizer[Input Sanitizer\nStrip HTML/scripts]
    inputSanitizer --> injectionDetector[Injection Detector\nPattern matching + LLM check]
    injectionDetector -->|Clean| systemPrompt[Hardened System Prompt\nRole boundaries + scope]
    injectionDetector -->|Threat detected| reject[HTTP 400\nPROMPT_INJECTION_DETECTED]
    systemPrompt --> llm[LLM Call]
    llm --> outputValidator[Output Validator\nPII check + scope check]
    outputValidator -->|Safe| userResponse[Response to User]
    outputValidator -->|Unsafe| sanitizedResponse[Sanitized/Redacted Response]
```

### Injection Prevention Strategies

1. **Input sanitization** — strip HTML, JavaScript, and known injection keywords
2. **Pattern matching** — regex detection of `ignore previous instructions`, role-play escape attempts, system prompt extraction
3. **LLM-based detection** — secondary classification call for subtle attacks
4. **System prompt hardening** — explicit role restrictions, refusal instructions, scope boundaries
5. **Output validation** — scan responses for PII patterns (SSN, credit card) before returning
6. **Conversation isolation** — each session has its own memory; no cross-session data leakage

---

## Architecture Decision Records

### ADR-001: FastAPI over Django REST Framework

**Decision:** Use FastAPI.  
**Rationale:** Native async support (required for non-blocking LLM calls + SSE streaming), automatic OpenAPI generation, Pydantic v2 validation, excellent performance.  
**Trade-off:** Less mature ecosystem than Django for admin panels (mitigated by officer dashboard in React).

---

### ADR-002: LangChain for LLM Orchestration

**Decision:** Use LangChain 0.3 (LCEL — LangChain Expression Language).  
**Rationale:** Abstracts provider switching (OpenAI ↔ Anthropic), provides `AgentExecutor` with tool calling, built-in `ConversationBufferWindowMemory`, structured output parsing.  
**Trade-off:** Adds abstraction overhead; for simple calls, raw SDK is faster. Mitigated by using raw SDK for high-volume document extraction.

---

### ADR-003: PostgreSQL + SQLAlchemy 2 async

**Decision:** Use async SQLAlchemy with `asyncpg` driver.  
**Rationale:** Non-blocking DB queries allow FastAPI to handle many concurrent LLM-streaming requests without thread exhaustion.  
**Trade-off:** Slightly more complex session management (must use `AsyncSession`).

---

### ADR-004: Redis for Conversation Memory

**Decision:** Persist LangChain conversation memory in Redis.  
**Rationale:** Stateless API servers can scale horizontally; users retain conversation context across server restarts.  
**Trade-off:** Requires Redis deployment; TTL strategy needed to manage memory growth.

---

### ADR-005: Vite + shadcn/ui over Create React App

**Decision:** Vite 5 + shadcn/ui + Tailwind CSS.  
**Rationale:** Vite provides fast HMR and build times; shadcn/ui gives accessible, customizable components without runtime CSS-in-JS overhead; Tailwind enables rapid utility-first styling.  
**Trade-off:** shadcn/ui copies components into the source tree (not a traditional dependency), giving full ownership but requiring manual updates.

---

## Security Model

| Layer | Controls |
|---|---|
| Transport | HTTPS enforced in production (nginx TLS termination) |
| Authentication | JWT (HS256), configurable expiry, refresh token rotation |
| Authorization | RBAC: `applicant`, `officer`, `admin` — enforced via FastAPI dependency injection |
| Rate Limiting | Redis-backed per-user rate limiting (configurable, default 60 req/min) |
| AI Input | Injection detection, input sanitization, scope-bounded system prompts |
| AI Output | PII pattern detection, content filtering before response delivery |
| Database | Parameterized queries via SQLAlchemy (no raw SQL interpolation) |
| Secrets | Environment variables only — never committed to source control |
| Container | Non-root user in Docker; read-only filesystem in production |
| CORS | Allowlist-based (configured via `CORS_ORIGINS` env var) |

---

## Scalability Notes

- **Horizontal API scaling** — Stateless FastAPI servers behind a load balancer; session state in Redis
- **LLM response caching** — Redis TTL cache for identical credit scoring inputs (hash of applicant data) reduces API costs and latency
- **Async throughout** — All I/O (DB, Redis, HTTP to LLM APIs) is non-blocking; one Uvicorn worker handles hundreds of concurrent SSE streams
- **Background tasks** — Document extraction runs as a FastAPI `BackgroundTask`; long-running jobs can be moved to Celery + Redis queue
- **Database** — Read replicas supported via separate `DATABASE_URL_READ` env var (connection pool via SQLAlchemy `AsyncEngine`)

---

## CI/CD Pipeline

```mermaid
flowchart LR
    subgraph pr [Pull Request]
        A[Push/PR] --> B[Lint\nruff + mypy]
        A --> C[Backend Tests\npytest 156 tests]
        A --> D[Frontend Tests\nNode test runner]
        A --> E[Docker Build\nbackend + frontend]
        B --> F{All Pass?}
        C --> F
        D --> F
        E --> F
    end

    subgraph main [Merge to main]
        F -->|Yes| G[Build & Push\nGHCR Images]
        G --> H[Deploy Staging]
        H --> I[Smoke Tests]
        I --> J{Healthy?}
        J -->|Yes| K[Production Deploy]
        J -->|No| L[Rollback]
    end
```

### Pipeline Jobs

| Job | Trigger | Actions |
|---|---|---|
| `backend-lint` | Every PR | `ruff check`, `mypy` type check |
| `backend-test` | Every PR | `pytest` with PostgreSQL + Redis services, coverage report |
| `backend-docker` | Every PR | Multi-stage Docker build (production target) |
| `frontend-test` | Every PR | Node.js built-in test runner (96 tests) |
| `frontend-build` | Every PR | `tsc` + `vite build` — TypeScript errors fail the build |
| `frontend-docker` | Every PR | Multi-stage Docker build (nginx production target) |
| `build-and-push` | Merge to `main` | Push backend + frontend images to GHCR |
| `deploy-staging` | After push | Deploy `sha`-tagged images to staging environment |

### Docker Image Strategy

- **Multi-stage builds** — `base → dependencies → development/test/production` for minimal final image size
- **Non-root user** — Backend production image runs as `appuser` (not root)
- **Layer caching** — `COPY requirements.txt` before `COPY .` ensures pip dependencies cache across code-only changes
- **Healthchecks** — Both images include `HEALTHCHECK` directives for container orchestrators
- **Image tags** — `latest` (main branch), `sha-<short>` (per commit), `v1.2.3` (release tags)

---

## Project Structure Summary

```
digital-lending-ai/
├── backend/                          # Python 3.12 / FastAPI
│   ├── app/
│   │   ├── api/routes/               # auth, applications, decisions, documents, chat
│   │   ├── core/                     # config, database, security, redis, dependencies
│   │   ├── models/                   # SQLAlchemy ORM: User, LoanApplication, CreditDecision, Document
│   │   ├── schemas/                  # Pydantic v2: auth, application, decision
│   │   ├── services/ai/              # credit_scorer, document_extractor, chat_agent, prompt_templates, safety
│   │   ├── services/lending/         # application_service (business logic)
│   │   └── scripts/                  # seed_demo_data.py
│   ├── tests/
│   │   ├── unit/                     # test_config, test_security, test_prompt_templates
│   │   ├── unit/test_ai_services/    # test_credit_scorer, test_document_extractor, test_chat_agent
│   │   └── integration/              # test_api_auth, _applications, _decisions, _documents, _chat
│   ├── alembic/                      # Database migrations
│   ├── Dockerfile                    # Multi-stage: base/dependencies/development/test/production
│   └── requirements.txt
├── frontend/                         # React 18 / TypeScript / Vite
│   ├── src/
│   │   ├── components/ui/            # Button, Badge, Card, Input (shadcn/ui style)
│   │   ├── context/                  # AuthContext (JWT + user state)
│   │   ├── hooks/                    # useLoanApplication, useChat, useDocumentUpload
│   │   ├── lib/                      # api.ts (typed Axios client), utils.ts
│   │   ├── pages/                    # LoanApplicationWizard, OfficerDashboard, AIAssistant, DocumentUpload
│   │   └── types/                    # Shared TypeScript interfaces
│   ├── __tests__/unit/               # Node.js built-in test runner (96 tests)
│   ├── Dockerfile                    # Multi-stage: base/dependencies/development/builder/production
│   └── nginx.conf                    # SPA routing + security headers + gzip
├── .github/workflows/
│   ├── ci.yml                        # PR checks: lint + test + build
│   └── cd.yml                        # Main merge: build + push GHCR + deploy staging
├── docker-compose.yml                # Local dev: backend + frontend + postgres + redis
├── docker-compose.prod.yml           # Production overrides: nginx, no bind mounts
├── ARCHITECTURE.md                   # This document
└── README.md                         # Full setup + manual test walkthrough
```
