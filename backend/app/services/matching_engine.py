import math
from datetime import datetime, timezone
from typing import Any
from app.ai.embeddings import embedding_engine
from app.models.job import Job
from app.models.preference import JobPreference
from app.models.profile import UserProfile
from app.models.skill import UserSkill
from app.schemas.match import MatchExplanation


class MatchingEngine:
    """
    Production 6-Factor Hybrid Job Matching Engine.
    Combines deterministic rules, taxonomy skill intersections, pgvector semantic similarity,
    experience requirements, location/remote constraints, salary preferences, and freshness decay.
    """

    WEIGHT_SKILL = 0.30
    WEIGHT_SEMANTIC = 0.30
    WEIGHT_EXPERIENCE = 0.15
    WEIGHT_LOCATION = 0.10
    WEIGHT_PREFERENCE = 0.10
    WEIGHT_FRESHNESS = 0.05

    def calculate_match(
        self,
        job: Job,
        job_embedding: list[float] | None,
        profile: UserProfile | None,
        preferences: JobPreference | None,
        user_skills: list[UserSkill],
        user_embedding: list[float] | None,
    ) -> dict[str, Any]:
        """
        Evaluates a candidate profile against a job and returns component scores and explainable rationale.
        """
        # 1. Skill Score
        candidate_skill_names = {
            s.skill.name.lower() if s.skill else "" for s in user_skills if s.skill
        }
        candidate_skill_map = {
            s.skill.name.lower(): s.skill.name for s in user_skills if s.skill
        }

        # If user has no skills in user_skills, check profile text
        if not candidate_skill_names and profile and profile.summary:
            from app.services.resume_parser import CANONICAL_SKILLS
            import re
            for term, canonical in CANONICAL_SKILLS.items():
                if re.search(rf"\b{re.escape(term)}\b", f"{profile.headline or ''} {profile.summary}", re.IGNORECASE):
                    candidate_skill_names.add(canonical.lower())
                    candidate_skill_map[canonical.lower()] = canonical

        job_skills_raw = job.skills or []
        job_skill_names = {sk.lower() for sk in job_skills_raw}

        matched_names = candidate_skill_names.intersection(job_skill_names)
        missing_names = job_skill_names.difference(candidate_skill_names)

        matched_skills = [
            candidate_skill_map.get(m, m.title()) for m in matched_names
        ]
        missing_skills = [
            sk for sk in job_skills_raw if sk.lower() in missing_names
        ]

        if job_skill_names:
            skill_score = (len(matched_names) / len(job_skill_names)) * 100.0
        else:
            skill_score = 75.0

        skill_score = min(100.0, max(0.0, skill_score))

        # 2. Semantic Score
        if user_embedding and job_embedding:
            sim = embedding_engine.calculate_cosine_similarity(
                user_embedding, job_embedding
            )
            semantic_score = sim * 100.0
        else:
            semantic_score = skill_score

        semantic_score = min(100.0, max(0.0, semantic_score))

        # 3. Experience Score
        candidate_yoe = float(profile.years_of_experience) if profile and profile.years_of_experience is not None else 1.0
        experience_score = self._compute_experience_score(job, candidate_yoe)

        # 4. Location Score
        location_score = self._compute_location_score(job, preferences, profile)

        # 5. Preference Score
        preference_score = self._compute_preference_score(job, preferences)

        # 6. Freshness Score
        freshness_score = self._compute_freshness_score(job.posted_at or job.first_seen_at)

        # 7. Final Weighted Overall Score
        overall_score = (
            (skill_score * self.WEIGHT_SKILL)
            + (semantic_score * self.WEIGHT_SEMANTIC)
            + (experience_score * self.WEIGHT_EXPERIENCE)
            + (location_score * self.WEIGHT_LOCATION)
            + (preference_score * self.WEIGHT_PREFERENCE)
            + (freshness_score * self.WEIGHT_FRESHNESS)
        )
        overall_score = round(min(100.0, max(0.0, overall_score)), 2)

        # 8. Generate Explainable Rationales
        explanation = self._build_explanation(
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            skill_score=skill_score,
            semantic_score=semantic_score,
            experience_score=experience_score,
            location_score=location_score,
            preference_score=preference_score,
            job=job,
            preferences=preferences,
            candidate_yoe=candidate_yoe,
        )

        return {
            "overall_score": overall_score,
            "skill_score": round(skill_score, 2),
            "semantic_score": round(semantic_score, 2),
            "experience_score": round(experience_score, 2),
            "location_score": round(location_score, 2),
            "preference_score": round(preference_score, 2),
            "freshness_score": round(freshness_score, 2),
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "explanation": explanation.model_dump(),
        }

    def _compute_experience_score(self, job: Job, candidate_yoe: float | Any) -> float:
        title_lower = job.title.lower()
        required_yoe = 2.0
        if any(w in title_lower for w in ["junior", "associate", "entry", "intern"]):
            required_yoe = 0.5
        elif any(w in title_lower for w in ["senior", "sr.", "lead"]):
            required_yoe = 5.0
        elif any(w in title_lower for w in ["staff", "principal", "director", "head"]):
            required_yoe = 8.0

        cand_yoe = float(candidate_yoe) if candidate_yoe is not None else 1.0
        if cand_yoe >= required_yoe:
            return 100.0
        diff = required_yoe - cand_yoe
        if diff <= 1.0:
            return 85.0
        elif diff <= 2.0:
            return 70.0
        elif diff <= 3.0:
            return 50.0
        else:
            return 30.0

    def _compute_location_score(
        self,
        job: Job,
        preferences: JobPreference | None,
        profile: UserProfile | None,
    ) -> float:
        pref_remote = preferences.remote_preference if preferences and preferences.remote_preference else "any"
        user_loc = (profile.location or "").lower() if profile else ""
        pref_locations = (
            [l.lower() for l in (preferences.preferred_locations or [])]
            if preferences
            else []
        )

        job_loc = (job.location or "").lower()

        # Check if remote
        if job.is_remote or "remote" in job_loc or "work from home" in job_loc:
            if pref_remote in ["remote_only", "any", "hybrid"]:
                return 100.0
            return 85.0

        def _loc_match(target: str, candidate: str) -> bool:
            if not target or not candidate:
                return False
            t = target.strip().lower()
            c = candidate.strip().lower()
            if t in c or c in t:
                return True
            # Split tokens by comma, slash, dash
            import re
            t_toks = [tok.strip() for tok in re.split(r"[,/\-]", t) if len(tok.strip()) >= 3]
            c_toks = [tok.strip() for tok in re.split(r"[,/\-]", c) if len(tok.strip()) >= 3]
            return any(tok in c or any(tok == ctok for ctok in c_toks) for tok in t_toks)

        # Direct match against candidate profile location
        if user_loc and _loc_match(user_loc, job_loc):
            return 100.0

        # Match against any preferred location
        for ploc in pref_locations:
            if _loc_match(ploc, job_loc):
                return 100.0

        if pref_remote == "remote_only" and not job.is_remote:
            return 30.0

        # Broad country / continent matching (e.g. India, Europe, US)
        if any(ind in user_loc for ind in ["india", "bangalore", "hyderabad", "pune", "delhi", "mumbai", "chennai"]):
            if any(ind in job_loc for ind in ["india", "bangalore", "hyderabad", "pune", "delhi", "mumbai", "chennai", "noida", "gurgaon"]):
                return 95.0

        return 70.0

    def _compute_preference_score(
        self, job: Job, preferences: JobPreference | None
    ) -> float:
        if not preferences:
            return 80.0

        score = 80.0
        title_lower = job.title.lower()

        pref_roles = preferences.preferred_roles or []
        if pref_roles:
            has_role_match = any(
                r.lower() in title_lower for r in pref_roles
            )
            score = 100.0 if has_role_match else 60.0

        if preferences.minimum_salary is not None and job.salary_max is not None:
            if float(job.salary_max) >= float(preferences.minimum_salary):
                score = min(100.0, score + 10.0)
            else:
                score = max(20.0, score - 30.0)

        return score

    def _compute_freshness_score(self, posted_at: datetime | None) -> float:
        if not posted_at:
            return 75.0

        now = datetime.now(timezone.utc)
        if posted_at.tzinfo is None:
            posted_at = posted_at.replace(tzinfo=timezone.utc)

        age_hours = (now - posted_at).total_seconds() / 3600.0

        if age_hours <= 24:
            return 100.0
        elif age_hours <= 72:
            return 90.0
        elif age_hours <= 168:
            return 75.0
        elif age_hours <= 336:
            return 50.0
        else:
            return 30.0

    def _build_explanation(
        self,
        matched_skills: list[str],
        missing_skills: list[str],
        skill_score: float,
        semantic_score: float,
        experience_score: float,
        location_score: float,
        preference_score: float,
        job: Job,
        preferences: JobPreference | None,
        candidate_yoe: float,
    ) -> MatchExplanation:
        bullets: list[str] = []

        if matched_skills:
            top_matched = ", ".join(matched_skills[:4])
            bullets.append(f"Strong skill alignment: Matched {top_matched}")
        if missing_skills:
            top_missing = ", ".join(missing_skills[:3])
            bullets.append(f"Opportunity to highlight: Missing {top_missing}")

        if job.is_remote:
            bullets.append("Matches your remote work preference")
        elif job.location:
            bullets.append(f"Located in {job.location}")

        if experience_score >= 85.0:
            bullets.append(
                f"Your experience ({candidate_yoe:.0f} yrs) fits the seniority requirements"
            )

        if job.salary_min and job.salary_max:
            curr = (job.currency or "USD").upper()
            if curr == "INR":
                sal_min_str = f"₹{job.salary_min/100000:.1f} LPA" if job.salary_min >= 100000 else f"₹{job.salary_min:,.0f}"
                sal_max_str = f"₹{job.salary_max/100000:.1f} LPA" if job.salary_max >= 100000 else f"₹{job.salary_max:,.0f}"
                bullets.append(f"Compensation package: {sal_min_str} - {sal_max_str}")
            elif curr == "EUR":
                bullets.append(f"Compensation package: €{job.salary_min:,.0f} - €{job.salary_max:,.0f}")
            elif curr == "GBP":
                bullets.append(f"Compensation package: £{job.salary_min:,.0f} - £{job.salary_max:,.0f}")
            else:
                bullets.append(f"Compensation package: ${job.salary_min:,.0f} - ${job.salary_max:,.0f} {curr}")

        return MatchExplanation(
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            rationale_bullets=bullets,
            skill_breakdown=f"Matched {len(matched_skills)} of {len(matched_skills) + len(missing_skills)} identified technical competencies ({skill_score:.0f}%)",
        )


matching_engine = MatchingEngine()
