# Multi-Agent Architecture & Contracts — CareerAgent AI

## 1. Agent Design Philosophy

In CareerAgent AI, agents are designed as **deterministic, composable, and bounded domain services**. We intentionally avoid unbounded autonomous loops or non-deterministic agent graphs. Each agent has:
1. A strict single responsibility.
2. Formally typed Pydantic input and output schemas.
3. Explicit guardrails against hallucinations.
4. Independent execution boundaries (callable via Celery background tasks or direct async service calls).

---

## 2. The 7 Specialized Agents

```
 ┌──────────────────────────┐             ┌──────────────────────────┐
 │ 1. Job Discovery Agent   │             │ 2. Job Analysis Agent    │
 │ (Crawlers, Normalizers)  │             │ (Structured LLM Parsing) │
 └─────────────┬────────────┘             └─────────────┬────────────┘
               │                                        │
               ▼                                        ▼
 ┌──────────────────────────────────────────────────────────────────┐
 │ 3. Matching Agent (Hybrid: Taxonomy, Cosine Vector, Heuristics)   │
 └─────────────────────────────┬────────────────────────────────────┘
                               │
            ┌──────────────────┴──────────────────┐
            ▼                                     ▼
 ┌──────────────────────────┐           ┌──────────────────────────┐
 │ 4. ATS Keyword Agent     │           │ 6. Notification Agent    │
 │ (Keyword Density & Gaps) │           │ (Priority Routing / FCM) │
 └──────────┬───────────────┘           └──────────────────────────┘
            │
            ▼
 ┌──────────────────────────┐           ┌──────────────────────────┐
 │ 5. Resume Rewriting      │           │ 7. Application Agent     │
 │    & Verification Agent  │           │ (Redirects, Trackers)    │
 └──────────────────────────┘           └──────────────────────────┘
```

---

### Agent 1: Job Discovery Agent
* **Role**: Ingests, sanitizes, and normalizes job postings from external feeds, webhooks, and public ATS endpoints (Greenhouse, Lever, Ashby, Workday).
* **Execution**: Scheduled Celery worker tasks (`beat`).
* **Input**: Raw provider JSON / XML / HTML payloads.
* **Output**: `NormalizedJob` schema.
* **Core Logic**: HTML stripping, salary range parsing, canonical role categorization, duplicate detection via unique hash keys.

```python
class NormalizedJob(BaseModel):
    source: str
    source_job_id: str
    title: str
    company: str
    location: str | None = None
    is_remote: bool = False
    employment_type: str | None = "Full-time"
    experience_level: str | None = "Mid-Level"
    salary_min: Decimal | None = None
    salary_max: Decimal | None = None
    currency: str = "USD"
    description: str
    requirements: list[str] = []
    skills: list[str] = []
    job_url: str
    posted_at: datetime | None = None
```

---

### Agent 2: Job Analysis Agent
* **Role**: Deconstructs raw job descriptions into structured intelligence, identifying hard skills, soft skills, seniority nuances, hidden qualifications, and candidate evaluation metrics.
* **Execution**: Async on-demand or queued post-discovery.
* **Input**: `JobAnalysisRequest(job_id, raw_description, raw_requirements)`.
* **Output**: `JobAnalysisResult` schema.

```python
class JobAnalysisResult(BaseModel):
    job_summary: str = Field(description="2-3 sentence executive summary of the role")
    key_responsibilities: list[str] = Field(description="Core day-to-day duties")
    required_skills: list[str] = Field(description="Must-have technical competencies")
    preferred_skills: list[str] = Field(description="Nice-to-have tools and frameworks")
    experience_requirement_years: int | None = Field(description="Minimum years of experience")
    important_keywords: list[str] = Field(description="Critical terms expected by ATS")
    candidate_strengths: list[str] = Field(description="Areas where user profile shines")
    candidate_gaps: list[str] = Field(description="Missing skills or experience flags")
    recommendation: str = Field(description="Actionable advice for the applicant")
```

---

### Agent 3: Matching Agent
* **Role**: Evaluates compatibility between candidate profiles and job descriptions using a 6-factor hybrid formula.
* **Execution**: Async batch worker on new job ingestion or user profile update.
* **Scoring Formula**:
  $$\text{Final Score} = 0.30 \cdot S_{\text{skill}} + 0.30 \cdot S_{\text{semantic}} + 0.15 \cdot S_{\text{experience}} + 0.10 \cdot S_{\text{location}} + 0.10 \cdot S_{\text{preference}} + 0.05 \cdot S_{\text{freshness}}$$
* **Explainability Output**: Generates human-readable bullet points explaining the exact drivers behind the score.

```python
class MatchExplanation(BaseModel):
    overall_score: float
    skill_score: float
    semantic_score: float
    experience_score: float
    location_score: float
    preference_score: float
    freshness_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    rationale_bullets: list[str]
```

---

### Agent 4: ATS Keyword Agent
* **Role**: Simulates standard corporate Applicant Tracking System (ATS) parsing behavior to identify keyword matches, missing terminology, and frequency density.
* **Input**: Candidate resume text + Target job description.
* **Output**: `ATSAnalysisResult` schema.

```python
class ATSAnalysisResult(BaseModel):
    ats_score: int = Field(ge=0, le=100, description="Heuristic ATS readiness score")
    matched_keywords: list[str]
    missing_keywords: list[str]
    critical_missing: list[str]
    keyword_density_warnings: list[str]
    recommendations: list[str]
```

---

### Agent 5: Resume Rewriting & Anti-Hallucination Agent
* **Role**: Generates a tailored version of a candidate's resume targeted at a specific job description. Reorganizes achievements, sharpens bullet points using action verbs and impact metrics, and aligns keywords.
* **Crucial Anti-Hallucination Guardrail**:
  1. **Grounding Phase**: The agent receives ONLY the candidate's verified skills, work history, and project portfolio.
  2. **Generation Phase**: Strict system prompt prohibiting the fabrication of any employer, metric, date, certification, or skill.
  3. **Verification & Audit Phase**: The generated text is parsed for all declared entities and skills. Any skill or claim not found in the candidate's verified profile is automatically flagged and stripped or marked for user review.

```python
class TailoredResumeVersion(BaseModel):
    version_name: str
    tailored_summary: str
    highlighted_skills: list[str]
    optimized_experience: list[OptimizedRole]
    optimized_projects: list[OptimizedProject]
    ats_projected_score: int
    modifications_made: list[str]
    hallucination_audit_passed: bool
```

---

### Agent 6: Notification Agent
* **Role**: Filters and dispatches real-time alerts according to candidate threshold preferences and quiet-hour rules.
* **Priority Tiers**:
  - **Tier 1 (Instant Alert - Score $\ge$ 90%)**: Immediate FCM push notification + High-priority transactional email.
  - **Tier 2 (High Priority - Score 80-89%)**: FCM push notification.
  - **Tier 3 (Standard - Score 70-79%)**: App inbox feed badge; batched into daily email digest.
  - **Tier 4 (Low - Score < 70%)**: Silently stored in job feed without interruptions.
* **Anti-Spam / Throttle**: Maximum 3 push notifications per user per hour; merges burst notifications into a rollup alert.

---

### Agent 7: Application Agent
* **Role**: Orchestrates the application journey, tracks application stage milestones, provides prep checklists, and redirects the candidate to the verified official career page.
* **Human-in-the-Loop Principle**: Never automates final submission without human interaction. Always presents the tailored materials to the candidate for one-click review before launching the verified career portal URL.
