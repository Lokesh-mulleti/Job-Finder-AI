# Job Finder 🚀
**Production-Level Multi-Agent AI Job Discovery and Career Copilot Platform**

[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111.0-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18%2B%20(Vite)-61DAFB.svg)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-336791.svg)](https://github.com/pgvector/pgvector)
[![Redis](https://img.shields.io/badge/Redis-7-red.svg)](https://redis.io/)
[![CI Status](https://img.shields.io/badge/CI-Passing%20(35%2F35)-success.svg)](.github/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

---

## 1. Executive Summary & Capabilities

**JobFinder AI** is a production-grade autonomous job intelligence platform. It continuously crawls official applicant tracking systems (Greenhouse, Lever, etc.), deduplicates job postings via SHA-256 composite fingerprinting, computes a **6-Factor Hybrid Compatibility Score** (Dense Cosine Similarity + Hard Skills Intersection + Experience Alignment + Location + Preferences + Freshness), orchestrates **5 Specialized AI Agents**, provides a visual **Kanban Application Tracker**, and dispatches multi-channel notifications.

```mermaid
flowchart TD
    subgraph Client["Web Client (React 18 + Vite + TypeScript)"]
        Dashboard["Dashboard & Stats"]
        Radar["Job Radar & Search"]
        Studio["Resume Studio & Ingestion"]
        AI["5-Agent AI Studio"]
        Kanban["Application Kanban Tracker"]
        Profile["Verified Skills Manager"]
    end

    subgraph Backend["FastAPI Core (Python 3.12)"]
        Gateway["REST API Gateway (/api/v1)"]
        AuthSvc["Authentication & Security"]
        IngestSvc["Job Ingestion & Deduplication"]
        MatchSvc["6-Factor Hybrid Compatibility Engine"]
        AISvc["Multi-Agent LLM Orchestrator"]
        NotifSvc["Notification Dispatcher"]
        AppSvc["Application Tracker & Analytics"]
    end

    subgraph AI_Agents["5 Specialized Multi-Agent System"]
        A1["Agent 1: Deep Job Intelligence"]
        A2["Agent 2: ATS Keyword Compatibility"]
        A3["Agent 3: STAR Resume Tailoring (Anti-Hallucination)"]
        A4["Agent 4: Targeted Cover Letter"]
        A5["Agent 5: Salary Benchmark & Negotiation"]
    end

    subgraph Infrastructure["Persistence & Task Workers"]
        DB[("PostgreSQL 16 + pgvector")]
        Redis[("Redis 7 (Broker & Cache)")]
        CeleryWorker["Celery Worker (discovery, matching, notifications)"]
        CeleryBeat["Celery Beat Periodic Scheduler"]
    end

    Client <-->|JWT Bearer REST| Gateway
    Gateway --> AuthSvc & IngestSvc & MatchSvc & AISvc & NotifSvc & AppSvc
    AISvc --> AI_Agents
    MatchSvc & IngestSvc --> DB
    MatchSvc & IngestSvc --> Redis --> CeleryWorker
    CeleryBeat --> CeleryWorker
```

---

## 2. 6-Factor Hybrid Compatibility Engine

$$S_{\text{overall}} = 0.30 S_{\text{skill}} + 0.30 S_{\text{semantic}} + 0.15 S_{\text{experience}} + 0.10 S_{\text{location}} + 0.10 S_{\text{preference}} + 0.05 S_{\text{freshness}}$$

| Dimension | Weight | Mathematical Formulation / Logic |
| :--- | :---: | :--- |
| **Skill Score** | **30%** | Exact taxonomy intersection: $\frac{\|\text{Matched Skills}\|}{\|\text{Required Skills}\|} \times 100$ |
| **Semantic Score** | **30%** | Normalized cosine similarity: $\frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2}$ with 384-dimensional dense vectors |
| **Experience Score** | **15%** | Seniority requirement alignment vs candidate years of experience |
| **Location Score** | **10%** | Remote match, exact city match, or preferred location match |
| **Preference Score** | **10%** | Role title similarity, employment type alignment, and target compensation |
| **Freshness Score** | **5%** | Exponential decay curve based on job posting age |

---

## 3. Specialized Multi-Agent AI System

1. **Agent 1: Deep Job Intelligence & Scope Analyzer** (`app/ai/agents/job_analysis_agent.py`)
   - Role breakdown, Seniority level, Core Competencies, Must-Haves vs Nice-To-Haves, Red/Green Flags, and Candidate Gap Analysis.
2. **Agent 2: ATS Keyword Compatibility Optimizer** (`app/ai/agents/ats_keyword_agent.py`)
   - Computes ATS match score (0-100%), missing high-yield keywords, formatting risk audit, and action verb strength.
3. **Agent 3: Grounded Anti-Hallucination Resume Tailoring** (`app/ai/agents/resume_tailor_agent.py`)
   - Rewrites summary and experience bullet points using the **STAR method** (Situation, Task, Action, Result) with quantifiable impact metrics. Strictly grounded in verified candidate facts without fabricating unlisted claims.
4. **Agent 4: Targeted Cover Letter Generator** (`app/ai/agents/cover_letter_agent.py`)
   - Generates high-converting 3-paragraph company letters customized by tone (Confident & Technical, Executive, Collaborative).
5. **Agent 5: Salary Benchmark & Negotiation Intelligence** (`app/ai/agents/salary_agent.py`)
   - Computes base salary percentiles (25th, Median, 90th), equity/RSU estimates, market percentiles, and personalized leverage points.

---

## 4. Quickstart & Local Development

### Option A: Run Full Stack with Docker Compose (Recommended)
```bash
# Clone the repository
git clone https://github.com/your-username/jobfinder-ai.git
cd jobfinder-ai

# Start all 6 containers (FastAPI, Celery Worker, Celery Beat, React/Nginx Web, Postgres+pgvector, Redis)
docker compose up --build -d

# Open Web Dashboard
http://localhost:3000

# Open FastAPI Swagger Docs
http://localhost:8000/docs
```

---

### Option B: Run Locally on Host System

#### 1. Start Backend API
```powershell
cd "backend"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements/base.txt
pip install pytest pytest-asyncio httpx

# Run FastAPI Server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. Start React.js Web Frontend
```powershell
cd "apps/web"
npm.cmd install
npm.cmd run dev
```

#### 3. Seed Realistic Demo Data (1-Click Setup)
```powershell
cd "backend"
python scripts/seed_demo_data.py
```
*Demo Candidate Credentials: `alex@jobfinder.ai` / `SecurePassword123!`*

---

## 5. Automated Test Suite

Run the full pytest suite (all 35 unit and integration tests):
```powershell
python -m pytest backend/tests -v
```

```text
============================= test session starts =============================
platform win32 -- Python 3.14.7, pytest-9.1.1, pluggy-1.6.0
collected 35 items

backend\tests\test_advanced_intelligence.py ...                          [  8%]
backend\tests\test_ai_agents.py .....                                    [ 22%]
backend\tests\test_auth.py .....                                         [ 37%]
backend\tests\test_health.py ....                                        [ 48%]
backend\tests\test_jobs.py .....                                         [ 62%]
backend\tests\test_matching.py ...                                       [ 71%]
backend\tests\test_notifications_applications.py ..                      [ 77%]
backend\tests\test_resumes.py ...                                        [ 85%]
backend\tests\test_users.py .....                                        [100%]

============================= 35 passed in 11.08s =============================
```

Build the React.js web client:
```powershell
cd "apps/web"
npm.cmd run build
```
```text
✓ 1519 modules transformed.
✓ built in 4.05s (0 errors)
```

---

## 6. API Route Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Create candidate account |
| `POST` | `/api/v1/auth/login` | JWT OAuth2 token login |
| `GET` | `/api/v1/users/me` | Fetch candidate profile, preferences & verified skills |
| `POST` | `/api/v1/resumes/upload` | Upload & parse PDF/DOCX master resume |
| `GET` | `/api/v1/jobs` | Search discovered jobs with remote & salary filters |
| `GET` | `/api/v1/matches` | Ranked 6-factor compatibility feed |
| `POST` | `/api/v1/matches/{id}/feedback` | Candidate match feedback loop (`thumbs_up` / `thumbs_down`) |
| `POST` | `/api/v1/ai/analyze-job` | Agent 1: Deep scope & red/green flags |
| `POST` | `/api/v1/ai/ats-score` | Agent 2: ATS keyword audit & formatting risks |
| `POST` | `/api/v1/ai/tailor-resume` | Agent 3: STAR bullet point tailoring (Anti-Hallucination) |
| `POST` | `/api/v1/ai/cover-letter` | Agent 4: Targeted 3-paragraph cover letter |
| `POST` | `/api/v1/ai/salary-insights` | Agent 5: Compensation percentiles & negotiation leverage |
| `GET` | `/api/v1/applications/stats` | Kanban pipeline counts & interview conversion rate |
| `GET` | `/api/v1/notifications` | In-app notification center with priority badges |

---

## 7. License
MIT © 2026 JobFinder AI

