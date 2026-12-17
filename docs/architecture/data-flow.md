# End-to-End Data & Event Flow — CareerAgent AI

## 1. Real-Time Job Ingestion & Discovery Pipeline

```
[External Job Source] (Greenhouse / Lever / Ashby / Public Feeds)
          │
          │ Periodic Celery Beat / Webhook
          ▼
┌────────────────────────────────────────────────────────┐
│ 1. Job Discovery Worker (tasks.fetch_jobs_from_source) │
└─────────────────────────┬──────────────────────────────┘
                          │ Raw Ingestion Payload
                          ▼
┌────────────────────────────────────────────────────────┐
│ 2. Normalization Service                               │
│    - Convert to NormalizedJob Pydantic schema          │
│    - Strip HTML/markdown noise                         │
│    - Extract required/preferred skills list            │
└─────────────────────────┬──────────────────────────────┘
                          │ Clean Normalized Job
                          ▼
┌────────────────────────────────────────────────────────┐
│ 3. Deduplication Engine                                │
│    - Check [source, source_job_id] in Redis/Postgres   │
│    - Fallback: SHA256(company + title + location)      │
│    - If exists: UPDATE last_seen_at & EXIT             │
│    - If new: INSERT into `jobs` table (is_active=True) │
└─────────────────────────┬──────────────────────────────┘
                          │ New Job ID
                          ▼
┌────────────────────────────────────────────────────────┐
│ 4. Vectorization Worker (tasks.generate_job_embedding) │
│    - Compute 384-dim dense vector using SentenceXform  │
│    - INSERT into `job_embeddings`                      │
└─────────────────────────┬──────────────────────────────┘
                          │ Job Vector Ready Event
                          ▼
┌────────────────────────────────────────────────────────┐
│ 5. Matching Engine (tasks.match_job_to_candidates)     │
│    - Query candidate profiles with pgvector cosine sim │
│    - Apply hard filters (location, remote, min salary) │
│    - Compute 6-Factor Hybrid Match Score               │
│    - For candidates with score >= user.min_score:      │
│      INSERT/UPDATE `job_matches`                       │
└─────────────────────────┬──────────────────────────────┘
                          │ High-Scoring Matches (> threshold)
                          ▼
┌────────────────────────────────────────────────────────┐
│ 6. Notification Dispatcher (tasks.dispatch_alert)      │
│    - Check user notification preferences & quiet hours │
│    - Priority Routing:                                 │
│        Score >= 90: Instant Mobile Push (FCM) + Email  │
│        Score 80-89: Mobile Push Notification           │
│        Score < 80: Daily Digest Queue                  │
│    - Record dispatch in `notifications` table          │
└────────────────────────────────────────────────────────┘
```

---

## 2. Resume Ingestion & Profile Synthesis Flow

```
[User Web App]
      │
      │ 1. Multipart Form Upload (PDF / DOCX)
      ▼
[FastAPI /api/v1/resumes/upload]
      │
      │ 2. Stream to Storage (Local disk / S3)
      ▼
[Storage Provider] ──► Returns `file_path`
      │
      │ 3. Dispatch Async Parsing Task
      ▼
[Resume Parser Worker]
      │
      ├── Text Extraction (PyPDF / pdfplumber / python-docx)
      ├── Section Segmentation (Regex + Heuristic Layout Parser)
      ├── Structured Entity Extraction:
      │     - Contact Info (Name, Email, Phone, LinkedIn, GitHub)
      │     - Professional Summary
      │     - Skills (Normalized against canonical taxonomy)
      │     - Work Experience (Role, Company, Dates, Bullet Points)
      │     - Education & Certifications
      │     - Projects
      │
      ├── Write to Database:
      │     - `resumes` record
      │     - Update `user_profiles` & `user_skills`
      │
      └── Compute Profile Embedding Vector ──► `user_embeddings` (pgvector)
```

---

## 3. On-Demand AI Job Analysis & Resume Tailoring Flow

When a candidate views a matched job and clicks **"Optimize Resume"**:

```
[Candidate UI] ──► POST /api/v1/jobs/{id}/optimize-resume
                        │
                        ▼
            [FastAPI API Controller]
                        │
                        │ Validate Ownership & Rate Limits
                        ▼
            [Resume Optimization Service]
                        │
         ┌──────────────┴──────────────┐
         ▼                             ▼
  [Fetch Verified User Data]     [Fetch Target Job]
  - Verified Skills              - Clean Description
  - Raw Work Experience          - Required Qualifications
  - Primary Resume Version       - Core Responsibilities
         │                             │
         └──────────────┬──────────────┘
                        ▼
          ┌───────────────────────────┐
          │ Phase 1: ATS Gap Analysis │
          │ - Exact keyword matches   │
          │ - Missing key terms       │
          │ - Heuristic ATS score     │
          └─────────────┬─────────────┘
                        ▼
          ┌───────────────────────────┐
          │ Phase 2: LLM Tailoring    │
          │ - System Prompt: Grounded │
          │   rewrite. ZERO fabricat- │
          │   ion allowed.            │
          │ - Output: Tailored summary│
          │   & reordered bullets.    │
          └─────────────┬─────────────┘
                        ▼
          ┌───────────────────────────┐
          │ Phase 3: Anti-Hallucin-   │
          │          ation Validator  │
          │ - Extract claims from LLM │
          │ - Diff against user facts │
          │ - If unverified claims    │
          │   detected: Purge/Flag!   │
          └─────────────┬─────────────┘
                        ▼
          ┌───────────────────────────┐
          │ Phase 4: Version Storage  │
          │ - Save `resume_versions`  │
          │ - Return diff to Frontend │
          └───────────────────────────┘
```

---

## 4. Application Lifecycle State Machine

```
               ┌───────────────┐
               │     SAVED     │
               └───────┬───────┘
                       │ User initiates preparation
                       ▼
               ┌───────────────┐
               │   PREPARING   │ ◄── Tailor resume, draft cover letter
               └───────┬───────┘
                       │ User clicks "Apply Now" (Redirects to official portal)
                       ▼
               ┌───────────────┐
               │    APPLIED    │ ◄── User marks as submitted / confirmed
               └───────┬───────┘
                       │
         ┌─────────────┴─────────────┐
         ▼                           ▼
  ┌───────────────┐           ┌───────────────┐
  │  INTERVIEWING │           │   REJECTED    │
  └───────┬───────┘           └───────────────┘
          │
    ┌─────┴─────┐
    ▼           ▼
┌───────┐   ┌───────────┐
│ OFFER │   │ WITHDRAWN │
└───────┘   └───────────┘
```
