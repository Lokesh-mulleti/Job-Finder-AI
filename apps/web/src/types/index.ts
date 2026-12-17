export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  updated_at: string;
  profile?: UserProfile;
  preferences?: JobPreference;
  skills?: UserSkill[];
}

export interface UserProfile {
  id: string;
  user_id: string;
  headline?: string;
  summary?: string;
  location?: string;
  years_of_experience: number;
  github_url?: string;
  linkedin_url?: string;
}

export interface JobPreference {
  id: string;
  user_id: string;
  preferred_roles: string[];
  preferred_locations: string[];
  remote_preference: 'remote_only' | 'hybrid' | 'onsite' | 'any';
  minimum_salary?: number;
  maximum_salary?: number;
  currency?: string;
  minimum_match_score: number;
  instant_alert_threshold: number;
}

export interface Skill {
  id: string;
  name: string;
  normalized_name: string;
  category: string;
}

export interface UserSkill {
  id: string;
  user_id: string;
  skill_id: string;
  proficiency: 'beginner' | 'intermediate' | 'advanced' | 'expert';
  years_of_experience: number;
  is_verified: boolean;
  skill: Skill;
}

export interface Job {
  id: string;
  source: string;
  source_job_id: string;
  title: string;
  company: string;
  location?: string;
  is_remote: boolean;
  employment_type: string;
  experience_level?: string;
  salary_min?: number;
  salary_max?: number;
  currency: string;
  description: string;
  requirements: string[];
  skills: string[];
  job_url: string;
  posted_at?: string;
  is_active: boolean;
  created_at: string;
}

export interface MatchExplanation {
  matched_skills: string[];
  missing_skills: string[];
  rationale_bullets: string[];
  skill_breakdown?: string;
}

export interface JobMatch {
  id: string;
  user_id: string;
  job_id: string;
  overall_score: number;
  skill_score: number;
  semantic_score: number;
  experience_score: number;
  location_score: number;
  preference_score: number;
  freshness_score: number;
  matched_skills: string[];
  missing_skills: string[];
  explanation: MatchExplanation;
  status: 'unseen' | 'viewed' | 'saved' | 'dismissed';
  job: Job;
  created_at: string;
  updated_at: string;
}

export interface Resume {
  id: string;
  user_id: string;
  file_name: string;
  file_path: string;
  file_type: string;
  raw_text?: string;
  parsed_content?: StructuredResume;
  is_primary: boolean;
  created_at: string;
  updated_at: string;
}

export interface StructuredResume {
  contact_info: {
    name?: string;
    email?: string;
    phone?: string;
    location?: string;
    linkedin_url?: string;
    github_url?: string;
  };
  summary?: string;
  skills: string[];
  work_experience: Array<{
    company: string;
    role: string;
    location?: string;
    start_date?: string;
    end_date?: string;
    is_current: boolean;
    bullet_points: string[];
  }>;
  education: Array<{
    institution: string;
    degree?: string;
    field_of_study?: string;
    graduation_year?: string;
  }>;
  projects: Array<{
    name: string;
    description?: string;
    technologies: string[];
  }>;
  certifications: Array<{
    name: string;
  }>;
}

export interface Application {
  id: string;
  user_id: string;
  job_id: string;
  resume_version_id?: string;
  status: 'saved' | 'preparing' | 'applied' | 'interview' | 'offer' | 'rejected' | 'withdrawn';
  application_url?: string;
  applied_at?: string;
  notes?: string;
  job: Job;
  created_at: string;
  updated_at: string;
}

export interface ApplicationStats {
  total_applications: number;
  saved: number;
  preparing: number;
  applied: number;
  interview: number;
  offer: number;
  rejected: number;
  withdrawn: number;
  conversion_rate_pct: number;
}

export interface Notification {
  id: string;
  user_id: string;
  job_id?: string;
  type: string;
  title: string;
  message: string;
  priority: 'critical' | 'high' | 'normal' | 'low';
  status: 'pending' | 'sent' | 'delivered' | 'failed' | 'read';
  payload: Record<string, any>;
  created_at: string;
  sent_at?: string;
  read_at?: string;
}

export interface JobAnalysisResult {
  role_summary: string;
  seniority_level: string;
  core_competencies: string[];
  must_have_skills: string[];
  nice_to_have_skills: string[];
  compensation_insights: string;
  red_flags: string[];
  green_flags: string[];
  candidate_gap_analysis: string;
}

export interface ATSScoreResult {
  ats_score_pct: number;
  hard_skills_found: string[];
  missing_critical_skills: string[];
  missing_skills_integration_guide?: string[];
  action_verbs_score: number;
  weak_phrases_detected?: string[];
  formatting_risks: string[];
  optimization_tips: string[];
  detailed_summary?: string;
}

export interface ResumeTailorResult {
  tailored_summary: string;
  tailored_bullet_points: string[];
  added_keywords: string[];
  avoided_hallucinations_note: string;
  diff_summary: string;
  full_tailored_resume_markdown?: string;
  full_tailored_resume_text?: string;
  version_id?: string;
}

export interface CoverLetterResult {
  recipient_title: string;
  opening_hook: string;
  core_narrative: string;
  key_achievements_bullet_points?: string[];
  closing_call_to_action: string;
  full_text: string;
}

export interface SalaryBenchmarkResult {
  role_title: string;
  location: string;
  estimated_base_min: number;
  estimated_base_median: number;
  estimated_base_max: number;
  currency: string;
  equity_grant_estimate: string;
  market_percentile: string;
  negotiation_leverage_points: string[];
  compensation_factors: string[];
}

