import re
from typing import Any
from app.schemas.resume import (
    CertificationItem,
    ContactInfo,
    EducationItem,
    ProjectItem,
    StructuredResumeContent,
    WorkExperienceItem,
)

# Canonical skill taxonomy dictionary for deterministic normalization
CANONICAL_SKILLS: dict[str, str] = {
    "python": "Python",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "react": "React",
    "react.js": "React",
    "reactjs": "React",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "typescript": "TypeScript",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "ts": "TypeScript",
    "node": "Node.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "aws": "AWS",
    "gcp": "GCP",
    "azure": "Azure",
    "git": "Git",
    "github": "GitHub",
    "ci/cd": "CI/CD",
    "graphql": "GraphQL",
    "rest": "REST APIs",
    "restful": "REST APIs",
    "celery": "Celery",
    "pgvector": "pgvector",
    "rag": "RAG",
    "llm": "LLMs",
    "llms": "LLMs",
    "langchain": "LangChain",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scikit-learn": "Scikit-Learn",
    "sql": "SQL",
    "nosql": "NoSQL",
    "linux": "Linux",
    "golang": "Go",
    "go": "Go",
    "rust": "Rust",
    "java": "Java",
    "c++": "C++",
    "tailwind": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
}

# Regex patterns for contact information
EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_REGEX = re.compile(
    r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}"
)
LINKEDIN_REGEX = re.compile(
    r"(?:https?:\/\/)?(?:www\.)?linkedin\.com\/(?:in|profile)\/([a-zA-Z0-9_-]+)",
    re.IGNORECASE,
)
GITHUB_REGEX = re.compile(
    r"(?:https?:\/\/)?(?:www\.)?github\.com\/([a-zA-Z0-9_-]+)", re.IGNORECASE
)

# Section Header regex definitions
SECTION_HEADERS = {
    "summary": re.compile(
        r"^(?:professional\s+)?(?:summary|about\s+me|profile|objective|overview)\b",
        re.IGNORECASE,
    ),
    "skills": re.compile(
        r"^(?:technical\s+|core\s+)?(?:skills|competencies|technologies|expertise|tools)\b",
        re.IGNORECASE,
    ),
    "experience": re.compile(
        r"^(?:work\s+|professional\s+|employment\s+)?(?:experience|history|employment)\b",
        re.IGNORECASE,
    ),
    "education": re.compile(
        r"^(?:education|academic\s+background|degrees|academic\s+history)\b",
        re.IGNORECASE,
    ),
    "projects": re.compile(
        r"^(?:personal\s+|key\s+|selected\s+)?(?:projects|portfolio)\b",
        re.IGNORECASE,
    ),
    "certifications": re.compile(
        r"^(?:certifications|licenses(?:\s+&\s+certifications)?|courses|credentials)\b",
        re.IGNORECASE,
    ),
}

DATE_RANGE_REGEX = re.compile(
    r"(?P<start>(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?|\d{4}))\s*(?:-|–|to)\s*(?P<end>(?:Present|Current|Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?|\d{4}))",
    re.IGNORECASE,
)


class ResumeParser:
    """
    Heuristic rule-based structured resume parser.
    Extracts contact info, segments sections, normalizes skills, and extracts work experience and education.
    """

    def parse(self, raw_text: str) -> StructuredResumeContent:
        contact_info = self._extract_contact_info(raw_text)
        sections = self._segment_sections(raw_text)

        summary = self._extract_summary(sections.get("summary", ""))
        skills = self._extract_skills(sections.get("skills", ""), raw_text)
        work_experience = self._extract_experience(sections.get("experience", ""))
        education = self._extract_education(sections.get("education", ""))
        projects = self._extract_projects(sections.get("projects", ""))
        certifications = self._extract_certifications(sections.get("certifications", ""))

        return StructuredResumeContent(
            contact_info=contact_info,
            summary=summary,
            skills=skills,
            work_experience=work_experience,
            education=education,
            projects=projects,
            certifications=certifications,
        )

    def _extract_contact_info(self, text: str) -> ContactInfo:
        # 1. Email
        email_match = EMAIL_REGEX.search(text)
        email = email_match.group(0) if email_match else None

        # 2. Phone
        phone_match = PHONE_REGEX.search(text)
        phone = phone_match.group(0).strip() if phone_match else None

        # 3. LinkedIn
        linkedin_match = LINKEDIN_REGEX.search(text)
        linkedin_url = (
            f"https://linkedin.com/in/{linkedin_match.group(1)}"
            if linkedin_match
            else None
        )

        # 4. GitHub
        github_match = GITHUB_REGEX.search(text)
        github_url = (
            f"https://github.com/{github_match.group(1)}"
            if github_match
            else None
        )

        # 5. Name (Heuristic: first non-empty line of the resume text)
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        name = lines[0] if lines and len(lines[0].split()) <= 4 else None

        return ContactInfo(
            name=name,
            email=email,
            phone=phone,
            linkedin_url=linkedin_url,
            github_url=github_url,
        )

    def _segment_sections(self, text: str) -> dict[str, str]:
        sections: dict[str, list[str]] = {}
        current_section = "header"
        sections[current_section] = []

        for line in text.splitlines():
            cleaned_line = line.strip()
            if not cleaned_line:
                continue

            # Check if this line matches a section header
            matched_section = None
            if len(cleaned_line.split()) <= 4:
                for section_name, pattern in SECTION_HEADERS.items():
                    if pattern.match(cleaned_line.strip(":")):
                        matched_section = section_name
                        break

            if matched_section:
                current_section = matched_section
                if current_section not in sections:
                    sections[current_section] = []
            else:
                sections[current_section].append(cleaned_line)

        return {k: "\n".join(v) for k, v in sections.items()}

    def _extract_summary(self, summary_text: str) -> str | None:
        cleaned = summary_text.strip()
        return cleaned if cleaned else None

    def _extract_skills(self, skills_section: str, full_text: str) -> list[str]:
        found_skills: set[str] = set()

        # 1. Search in skills section explicitly
        target_text = f"{skills_section}\n{full_text}"
        
        # Word boundary search for each canonical skill
        for term, canonical in CANONICAL_SKILLS.items():
            pattern = rf"\b{re.escape(term)}\b"
            if re.search(pattern, target_text, re.IGNORECASE):
                found_skills.add(canonical)

        # Also extract comma/bullet separated tokens from skills section
        if skills_section:
            for item in re.split(r"[,•|\n]+", skills_section):
                token = item.strip().strip("- ")
                if token and len(token) <= 30 and not token.startswith("http"):
                    norm = token.lower()
                    if norm in CANONICAL_SKILLS:
                        found_skills.add(CANONICAL_SKILLS[norm])
                    elif len(token) > 2:
                        found_skills.add(token.title())

        return sorted(list(found_skills))

    def _extract_experience(self, exp_text: str) -> list[WorkExperienceItem]:
        if not exp_text.strip():
            return []

        experiences: list[WorkExperienceItem] = []
        lines = [l.strip() for l in exp_text.splitlines() if l.strip()]

        current_item: dict[str, Any] | None = None

        for line in lines:
            # Detect date range indicating a new job entry
            date_match = DATE_RANGE_REGEX.search(line)
            is_bullet = line.startswith(("-", "*", "•", "–"))

            if date_match and not is_bullet:
                if current_item:
                    experiences.append(WorkExperienceItem(**current_item))
                
                # Split line to extract company/title and dates
                parts = [p.strip() for p in re.split(r"[-–|•,]", line) if p.strip()]
                role = parts[0] if parts else "Software Engineer"
                company = parts[1] if len(parts) > 1 else "Company"

                start_date = date_match.group("start")
                end_date = date_match.group("end")
                is_current = "present" in end_date.lower() or "current" in end_date.lower()

                current_item = {
                    "company": company,
                    "role": role,
                    "start_date": start_date,
                    "end_date": end_date,
                    "is_current": is_current,
                    "bullet_points": [],
                }
            elif current_item:
                if is_bullet:
                    clean_bullet = line.lstrip("-*•– ").strip()
                    if clean_bullet:
                        current_item["bullet_points"].append(clean_bullet)
                else:
                    if not current_item["bullet_points"]:
                        current_item["bullet_points"].append(line)
                    else:
                        current_item["bullet_points"].append(line)
            else:
                # First non-dated header line
                current_item = {
                    "company": "Company",
                    "role": line,
                    "start_date": None,
                    "end_date": None,
                    "is_current": False,
                    "bullet_points": [],
                }

        if current_item:
            experiences.append(WorkExperienceItem(**current_item))

        return experiences

    def _extract_education(self, edu_text: str) -> list[EducationItem]:
        if not edu_text.strip():
            return []

        education_items: list[EducationItem] = []
        lines = [l.strip() for l in edu_text.splitlines() if l.strip()]

        for line in lines:
            if any(
                deg in line.lower()
                for deg in ["bachelor", "master", "ph.d", "b.s", "m.s", "b.tech", "degree", "university", "college"]
            ):
                education_items.append(
                    EducationItem(
                        institution=line,
                        degree="Bachelor of Science" if "bachelor" in line.lower() or "b.s" in line.lower() else "Degree",
                        field_of_study="Computer Science" if "computer" in line.lower() else None,
                    )
                )

        return education_items

    def _extract_projects(self, proj_text: str) -> list[ProjectItem]:
        if not proj_text.strip():
            return []

        projects: list[ProjectItem] = []
        lines = [l.strip() for l in proj_text.splitlines() if l.strip()]

        for line in lines:
            if not line.startswith(("-", "*", "•")):
                projects.append(ProjectItem(name=line, description=None))
            elif projects:
                clean_bullet = line.lstrip("-*•– ").strip()
                if projects[-1].description:
                    projects[-1].description += f" {clean_bullet}"
                else:
                    projects[-1].description = clean_bullet

        return projects

    def _extract_certifications(self, cert_text: str) -> list[CertificationItem]:
        if not cert_text.strip():
            return []

        certs: list[CertificationItem] = []
        for line in cert_text.splitlines():
            clean = line.strip().lstrip("-*•– ")
            if clean:
                certs.append(CertificationItem(name=clean))
        return certs


resume_parser = ResumeParser()
