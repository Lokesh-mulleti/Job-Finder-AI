# Database Architecture & pgvector Strategy — CareerAgent AI

## 1. Database Architecture & ERD

The database runs on **PostgreSQL 16** with the **`pgvector`** extension enabled.

```
                    ┌────────────────────────┐
                    │         users          │
                    │ PK: id (UUID)          │
                    └───────────┬────────────┘
                                │ 1:1
                                ▼
                    ┌────────────────────────┐
                    │     user_profiles      │
                    │ PK: id (UUID)          │
                    │ FK: user_id            │
                    └───────────┬────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        │ 1:N                   │ 1:N                   │ 1:1
        ▼                       ▼                       ▼
┌───────────────┐       ┌───────────────┐       ┌───────────────────┐
│  user_skills  │       │    resumes    │       │  job_preferences  │
│ PK: id        │       │ PK: id        │       │ PK: id            │
│ FK: user_id   │       │ FK: user_id   │       │ FK: user_id       │
│ FK: skill_id  │       └───────┬───────┘       └───────────────────┘
└───────┬───────┘               │ 1:N
        │ N:1                   ▼
┌───────┴───────┐       ┌───────────────────┐
│    skills     │       │  resume_versions  │
│ PK: id (UUID) │       │ PK: id (UUID)     │
└───────────────┘       │ FK: resume_id     │
                        │ FK: job_id        │
                        └─────────┬─────────┘
                                  │ N:1
                        ┌─────────┴─────────┐
                        │       jobs        │◄──────────────┐ 1:N
                        │ PK: id (UUID)     │               │
                        └─────────┬─────────┘       ┌───────┴────────┐
                                  │                 │  job_sources   │
        ┌─────────────────────────┼─────────────────┤ PK: id (UUID)  │
        │ 1:1                     │ 1:N             └────────────────┘
        ▼                         ▼
┌──────────────────┐    ┌──────────────────┐
│  job_embeddings  │    │   job_matches    │
│ PK: id (UUID)    │    │ PK: id (UUID)    │
│ FK: job_id       │    │ FK: user_id      │
│ Vector(384) HNSW │    │ FK: job_id       │
└──────────────────┘    └─────────┬────────┘
                                  │
                                  ├────────────────────────┐
                                  │ 1:N                    │ 1:N
                                  ▼                        ▼
                        ┌──────────────────┐     ┌──────────────────┐
                        │   applications   │     │  notifications   │
                        │ PK: id (UUID)    │     │ PK: id (UUID)    │
                        │ FK: user_id      │     │ FK: user_id      │
                        │ FK: job_id       │     │ FK: job_id       │
                        └──────────────────┘     └──────────────────┘
```

---

## 2. Table Specifications & DDL

```sql
-- Enable vector and uuid-ossp extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- 1. USERS
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. USER PROFILES
CREATE TABLE user_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    headline VARCHAR(255),
    summary TEXT,
    location VARCHAR(255),
    years_of_experience NUMERIC(4,1) DEFAULT 0,
    linkedin_url VARCHAR(512),
    github_url VARCHAR(512),
    portfolio_url VARCHAR(512),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. SKILLS TAXONOMY
CREATE TABLE skills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL UNIQUE,
    normalized_name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. USER SKILLS (Many-to-Many with Metadata)
CREATE TABLE user_skills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    skill_id UUID NOT NULL REFERENCES skills(id) ON DELETE RESTRICT,
    proficiency VARCHAR(50) DEFAULT 'intermediate', -- beginner, intermediate, advanced, expert
    years_of_experience NUMERIC(4,1) DEFAULT 1.0,
    is_verified BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, skill_id)
);

-- 5. JOB PREFERENCES
CREATE TABLE job_preferences (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    minimum_match_score NUMERIC(5,2) NOT NULL DEFAULT 75.00,
    instant_alert_threshold NUMERIC(5,2) NOT NULL DEFAULT 90.00,
    preferred_locations JSONB NOT NULL DEFAULT '[]'::jsonb,
    preferred_roles JSONB NOT NULL DEFAULT '[]'::jsonb,
    remote_preference VARCHAR(50) NOT NULL DEFAULT 'any', -- remote_only, hybrid, onsite, any
    employment_types JSONB NOT NULL DEFAULT '["Full-time"]'::jsonb,
    minimum_salary NUMERIC(12,2),
    maximum_salary NUMERIC(12,2),
    currency VARCHAR(10) DEFAULT 'USD',
    experience_levels JSONB NOT NULL DEFAULT '[]'::jsonb,
    notification_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    daily_digest_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. RESUMES
CREATE TABLE resumes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(1024) NOT NULL,
    file_type VARCHAR(50) NOT NULL, -- application/pdf, application/vnd.openxmlformats-officedocument.wordprocessingml.document
    raw_text TEXT NOT NULL,
    parsed_content JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_primary BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. JOB SOURCES
CREATE TABLE job_sources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL UNIQUE,
    source_type VARCHAR(50) NOT NULL, -- greenhouse, lever, ashby, direct_api, rss
    base_url VARCHAR(512) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    polling_interval_minutes INT NOT NULL DEFAULT 30,
    last_checked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. JOBS
CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source VARCHAR(100) NOT NULL,
    source_job_id VARCHAR(255) NOT NULL,
    title VARCHAR(255) NOT NULL,
    company VARCHAR(255) NOT NULL,
    location VARCHAR(255),
    is_remote BOOLEAN NOT NULL DEFAULT FALSE,
    employment_type VARCHAR(100) DEFAULT 'Full-time',
    experience_level VARCHAR(100),
    salary_min NUMERIC(12,2),
    salary_max NUMERIC(12,2),
    currency VARCHAR(10) DEFAULT 'USD',
    description TEXT NOT NULL,
    requirements JSONB NOT NULL DEFAULT '[]'::jsonb,
    skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    job_url VARCHAR(1024) NOT NULL,
    posted_at TIMESTAMPTZ,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(source, source_job_id)
);

-- 9. JOB EMBEDDINGS (pgvector)
CREATE TABLE job_embeddings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL UNIQUE REFERENCES jobs(id) ON DELETE CASCADE,
    embedding vector(384) NOT NULL,
    model_name VARCHAR(100) NOT NULL DEFAULT 'all-MiniLM-L6-v2',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 10. USER PROFILE EMBEDDINGS
CREATE TABLE user_embeddings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    embedding vector(384) NOT NULL,
    model_name VARCHAR(100) NOT NULL DEFAULT 'all-MiniLM-L6-v2',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 11. JOB MATCHES
CREATE TABLE job_matches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    overall_score NUMERIC(5,2) NOT NULL,
    skill_score NUMERIC(5,2) NOT NULL,
    semantic_score NUMERIC(5,2) NOT NULL,
    experience_score NUMERIC(5,2) NOT NULL,
    location_score NUMERIC(5,2) NOT NULL,
    preference_score NUMERIC(5,2) NOT NULL,
    freshness_score NUMERIC(5,2) NOT NULL,
    matched_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    missing_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    explanation JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'unseen', -- unseen, viewed, dismissed, saved
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, job_id)
);

-- 12. RESUME VERSIONS
CREATE TABLE resume_versions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    resume_id UUID NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
    job_id UUID REFERENCES jobs(id) ON DELETE SET NULL,
    version_name VARCHAR(255) NOT NULL,
    tailored_summary TEXT,
    content JSONB NOT NULL,
    file_path VARCHAR(1024),
    ats_score INT NOT NULL DEFAULT 0,
    hallucination_audit_passed BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 13. APPLICATIONS
CREATE TABLE applications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    resume_version_id UUID REFERENCES resume_versions(id) ON DELETE SET NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'saved', -- saved, preparing, applied, interview, rejected, offer, withdrawn
    application_url VARCHAR(1024) NOT NULL,
    applied_at TIMESTAMPTZ,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, job_id)
);

-- 14. NOTIFICATIONS
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_id UUID REFERENCES jobs(id) ON DELETE SET NULL,
    type VARCHAR(50) NOT NULL, -- instant_match, daily_digest, application_update, system
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    priority VARCHAR(20) NOT NULL DEFAULT 'normal', -- critical, high, normal, low
    status VARCHAR(50) NOT NULL DEFAULT 'pending', -- pending, sent, delivered, failed, read
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    sent_at TIMESTAMPTZ,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 3. Indexing & Vector Search Optimization

### 3.1 pgvector HNSW Indexing
To achieve millisecond-level cosine similarity lookups over hundreds of thousands of job vectors, we construct **HNSW (Hierarchical Navigable Small World)** indexes on cosine distance operator (`<=>`):

```sql
CREATE INDEX idx_job_embeddings_hnsw 
ON job_embeddings 
USING hnsw (embedding vector_cosine_ops) 
WITH (m = 16, ef_construction = 64);

CREATE INDEX idx_user_embeddings_hnsw 
ON user_embeddings 
USING hnsw (embedding vector_cosine_ops) 
WITH (m = 16, ef_construction = 64);
```

### 3.2 Relational & Composite B-Tree Indexes
```sql
-- Job query optimization
CREATE INDEX idx_jobs_is_active_posted_at ON jobs (is_active, posted_at DESC);
CREATE INDEX idx_jobs_company ON jobs (company);
CREATE INDEX idx_jobs_skills_gin ON jobs USING gin (skills);

-- Match and Notification lookup optimization
CREATE INDEX idx_job_matches_user_score ON job_matches (user_id, overall_score DESC);
CREATE INDEX idx_notifications_user_status ON notifications (user_id, status, created_at DESC);
CREATE INDEX idx_applications_user_status ON applications (user_id, status);
```
