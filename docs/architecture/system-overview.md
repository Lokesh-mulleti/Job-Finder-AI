# System Overview — CareerAgent AI

## 1. Executive Summary & Vision

**CareerAgent AI** is a production-grade, multi-agent AI career assistant designed to solve the asymmetric information problem in tech hiring. Rather than passively waiting for job seekers to search job boards, the system operates as an autonomous, 24/7 personal career agent that:

1. Ingests raw job listings across multiple ATS platforms and direct feeds.
2. Normalizes, deduplicates, and vectorizes job descriptions.
3. Performs a multi-criteria hybrid match (combining deterministic filtering, taxonomy-aware skill matching, and pgvector cosine semantic embeddings) against verified candidate profiles.
4. Executes specialized AI agent tasks (deep requirement analysis, ATS keyword gap detection, hallucination-free resume tailoring, and tailored cover letters).
5. Dispatches instant notifications for critical matches via FCM and transactional email.
6. Provides an assisted application workflow with full candidate sovereignty (human-in-the-loop).

---

## 2. High-Level Architecture

```
                                  ┌────────────────────────────────────────┐
                                  │               WEB CLIENT               │
                                  │   React.js 18+ / Vite / TS / Tailwind  │
                                  │         (PWA / Mobile-Ready)           │
                                  └───────────────────┬────────────────────┘
                                                      │ HTTPS / WSS
                                                      ▼
                                  ┌────────────────────────────────────────┐
                                  │               API LAYER                │
                                  │           FastAPI (Async Python)       │
                                  │  - Auth (JWT/Argon2)   - Job Feed API  │
                                  │  - Resume Studio API   - App Tracker   │
                                  └───────┬──────────────────────┬─────────┘
                                          │                      │
                   ┌──────────────────────┼──────────────────────┴──────────────────────┐
                   │                      │                                             │
                   ▼                      ▼                                             ▼
        ┌────────────────────┐ ┌────────────────────┐                        ┌────────────────────┐
        │   STORAGE LAYER    │ │    CACHE & QUEUE   │                        │   AI & EMBEDDING   │
        │ PostgreSQL 16      │ │ Redis 7            │                        │ Sentence Xformers  │
        │ + pgvector         │ │ - Celery Broker    │                        │ Provider-Agnostic  │
        │ - User & Resumes   │ │ - Result Backend   │                        │ LLM Client (OpenAI,│
        │ - Jobs & Embeddings│ │ - Session/Rate-Lim │                        │ Gemini, Ollama)    │
        │ - Matches & Apps   │ │ - Real-Time PubSub │                        └────────────────────┘
        └────────────────────┘ └─────────┬──────────┘
                                         │
                                         ▼
                               ┌────────────────────────────────────────┐
                               │           CELERY WORKER POOL           │
                               │  Queues: discovery | match | ai | push │
                               └─────────────────┬──────────────────────┘
                                                 │
                  ┌──────────────────────────────┼──────────────────────────────┐
                  ▼                              ▼                              ▼
        ┌──────────────────┐           ┌──────────────────┐           ┌──────────────────┐
        │  DISCOVERY AGENT │           │  MATCHING ENGINE │           │  NOTIFICATION    │
        │ - Greenhouse     │           │ - Skill Matching │           │ - Firebase FCM   │
        │ - Lever / Ashby  │           │ - pgvector HNSW  │           │ - Email (SES/    │
        │ - Public Feeds   │           │ - 6-Factor Score │           │   Resend)        │
        └──────────────────┘           └──────────────────┘           └──────────────────┘
```

---

## 3. Subsystem Breakdown

### 3.1 Web Client (`apps/web`)
- **Framework**: React.js 18+ with Vite and TypeScript.
- **Routing & Navigation**: React Router v6.
- **Styling & Components**: Tailwind CSS, Radix UI primitives, Lucide React Icons, Framer Motion for micro-interactions.
- **State Management**: TanStack Query (React Query) for server state caching, optimistic UI updates, and real-time invalidation; Zustand for client-only UI states (modals, filters).
- **Key Views**:
  - *Candidate Dashboard*: Real-time overview of active job matches, match score trends, and quick actions.
  - *Job Radar & Feed*: Filterable, searchable opportunity board with drill-down match breakdown.
  - *Resume Studio*: Dual-pane resume comparison (Original vs. AI-Tailored), ATS score breakdown, and verified claim inspector.
  - *Application Kanban Tracker*: Visual pipeline (Saved → Preparing → Applied → Interviewing → Offer → Rejected).
  - *Settings & Preferences*: Strict threshold dials, location/salary/remote constraints, and notification preferences.

### 3.2 Backend Core (`backend/app`)
- **Framework**: FastAPI with async route handlers and dependency injection.
- **Architecture Pattern**: Clean Layered Architecture (**API Layer → Service Layer → Repository Layer → Database Models**).
- **Validation**: Pydantic v2 schemas for request validation, response serialization, and structured LLM tool outputs.
- **ORM & Migrations**: SQLAlchemy 2.0 (Asyncpg driver) + Alembic for deterministic schema versioning.

### 3.3 Data Layer (PostgreSQL + pgvector)
- **Relational Integrity**: Foreign keys, unique constraints (e.g., compound `[source, source_job_id]` for deduplication), and cascade deletion rules.
- **Vector Operations**: Native vector columns (`vector(384)` or `vector(768)`) with HNSW (Hierarchical Navigable Small World) indexes for sub-10ms nearest-neighbor similarity searches.

### 3.4 Asynchronous Worker Infrastructure (Celery + Redis)
- **Task Broker**: Redis 7 managing isolated priority queues:
  - `discovery`: Periodic job crawling and feed fetching.
  - `matching`: Real-time candidate evaluation upon job insertion.
  - `ai_tasks`: LLM resume rewriting, ATS keyword analysis, cover letter generation.
  - `notifications`: Push notifications and transactional emails with exponential backoff.
- **Scheduler**: Celery Beat executing cron-like source polling intervals.

### 3.5 AI & LLM Engine (`backend/app/ai`)
- **LLM Abstraction Layer**: Generic interface `BaseLLMProvider` enabling zero-friction switching between OpenAI (GPT-4o), Google Gemini 1.5/2.0, Anthropic Claude 3.5, and local Ollama models.
- **Embedding Pipeline**: Local lightweight Sentence Transformers (e.g., `all-MiniLM-L6-v2` or `bge-small-en-v1.5`) running inside workers or dedicated micro-embeddings to maintain low latency and zero embedding API costs.
- **Strict Anti-Hallucination Guardrails**: Deterministic claim extraction + set intersection validation against candidate-verified experience profiles.

### 3.6 Notification Subsystem (`backend/app/notifications`)
- **Push Engine**: Firebase Cloud Messaging (FCM) sending mobile/web push alerts.
- **Email Engine**: Transactional SMTP/API (Resend or AWS SES).
- **Rule Engine**: Priority thresholds (Critical: 90+, High: 80-89, Digest: <80) with per-user cooldowns to prevent alert fatigue.

---

## 4. Non-Functional Requirements & Production Standards

| Dimension | Target Specification | Enforcement Mechanism |
| :--- | :--- | :--- |
| **API Latency** | P95 < 120ms (read), P95 < 250ms (write) | Redis caching, async DB pooling, DB indexing |
| **Matching Latency** | < 1.5s per 10,000 user profiles / new job | pgvector HNSW indexing + batch processing |
| **Scalability** | Horizontal worker auto-scaling | Stateless FastAPI app + stateless Celery workers |
| **Security** | OWASP Top 10 compliance, zero unauthorized access | Argon2 password hashing, scoped JWTs, strict tenant isolation |
| **Reliability** | 99.9% uptime | Health probes, graceful shutdown, Celery dead-letter queues |
| **Observability** | Structured JSON logs + Distributed Tracing | Request correlation ID propagation, Prometheus metrics |
