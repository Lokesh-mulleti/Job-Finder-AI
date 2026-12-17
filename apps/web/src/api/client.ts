import {
  Application,
  ApplicationStats,
  ATSScoreResult,
  CoverLetterResult,
  Job,
  JobAnalysisResult,
  JobMatch,
  Notification,
  Resume,
  ResumeTailorResult,
  SalaryBenchmarkResult,
  User,
} from '../types';

const API_BASE_URL = '/api/v1';

class APIClient {
  private token: string | null = null;

  constructor() {
    const stored = localStorage.getItem('jobfinder_token') || localStorage.getItem('careeragent_token');
    this.token = stored && stored !== 'undefined' && stored !== 'null' ? stored : null;
  }

  setToken(token: string) {
    if (!token || token === 'undefined' || token === 'null') {
      this.clearToken();
      return;
    }
    this.token = token;
    localStorage.setItem('jobfinder_token', token);
  }

  setCachedUser(user: User | null) {
    if (user) {
      localStorage.setItem('jobfinder_user', JSON.stringify(user));
    } else {
      localStorage.removeItem('jobfinder_user');
      localStorage.removeItem('careeragent_user');
    }
  }

  getCachedUser(): User | null {
    try {
      const u = localStorage.getItem('jobfinder_user') || localStorage.getItem('careeragent_user');
      return u ? JSON.parse(u) : null;
    } catch {
      return null;
    }
  }

  clearToken() {
    this.token = null;
    localStorage.removeItem('jobfinder_token');
    localStorage.removeItem('jobfinder_user');
    localStorage.removeItem('careeragent_token');
    localStorage.removeItem('careeragent_user');
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(options.headers as Record<string, string>),
    };

    const token = this.getToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    let res: Response;
    try {
      res = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers,
      });
    } catch (fetchErr: any) {
      throw new Error(
        'Unable to connect to the backend. Please ensure the Docker services are running.'
      );
    }

    if (!res.ok) {
      let errMessage = `Request failed (${res.status})`;
      try {
        const errJson = await res.json();
        errMessage =
          errJson.detail ||
          errJson.error?.message ||
          errJson.message ||
          errMessage;
      } catch {
        // Fallback
      }

      if (res.status === 401) {
        if (endpoint.includes('/auth/login')) {
          throw new Error(
            errMessage ||
              'Incorrect email or password. Please verify your credentials or use 1-Click Demo Login.'
          );
        }
        if (endpoint.includes('/auth/register')) {
          throw new Error(
            errMessage ||
              'Registration failed. Please check your credentials and try again.'
          );
        }
        this.clearToken();
        throw new Error(
          errMessage ||
            'Session expired. Please click Sign In in the top right to continue.'
        );
      }

      throw new Error(errMessage);
    }

    try {
      return await res.json();
    } catch {
      return {} as T;
    }
  }

  getToken(): string | null {
    const t = this.token || localStorage.getItem('jobfinder_token') || localStorage.getItem('careeragent_token');
    if (!t || t === 'undefined' || t === 'null') {
      return null;
    }
    return t;
  }

  // --- Auth & User Profile ---
  async getCurrentUser(): Promise<User> {
    const u = await this.request<User>('/users/me');
    this.setCachedUser(u);
    return u;
  }

  async login(email: string, password: string): Promise<{ access_token: string; user: User }> {
    const res = await this.request<{ user: User; tokens?: { access_token: string }; access_token?: string }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    const token = res.tokens?.access_token || res.access_token || '';
    if (token) {
      this.setToken(token);
    }
    if (res.user) {
      this.setCachedUser(res.user);
    }
    return { access_token: token, user: res.user };
  }

  async register(email: string, password: string, full_name: string): Promise<{ access_token: string; user: User }> {
    const res = await this.request<{ user: User; tokens?: { access_token: string }; access_token?: string }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password, full_name }),
    });
    const token = res.tokens?.access_token || res.access_token || '';
    if (token) {
      this.setToken(token);
    }
    if (res.user) {
      this.setCachedUser(res.user);
    }
    return { access_token: token, user: res.user };
  }

  async updateProfile(data: Partial<User['profile']>): Promise<any> {
    return this.request('/users/me/profile', {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async updatePreferences(data: Partial<User['preferences']>): Promise<any> {
    return this.request('/users/me/preferences', {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async addSkill(skill_name: string, proficiency: string = 'expert', years_of_experience: number = 3.0): Promise<any> {
    return this.request('/users/me/skills', {
      method: 'POST',
      body: JSON.stringify({ skill_name, proficiency, years_of_experience }),
    });
  }

  async removeSkill(skill_id: string): Promise<any> {
    return this.request(`/users/me/skills/${skill_id}`, { method: 'DELETE' });
  }

  // --- Jobs ---
  async getJobs(params: { query?: string; is_remote?: boolean; min_salary?: number; company?: string; page?: number; size?: number } = {}): Promise<{ items: Job[]; total: number }> {
    const query = new URLSearchParams();
    if (params.query) query.append('query', params.query);
    if (params.is_remote !== undefined) query.append('is_remote', String(params.is_remote));
    if (params.min_salary) query.append('min_salary', String(params.min_salary));
    if (params.company) query.append('company', params.company);
    if (params.page) query.append('page', String(params.page));
    if (params.size) query.append('size', String(params.size));

    return this.request<{ items: Job[]; total: number }>(`/jobs?${query.toString()}`);
  }

  async getJob(job_id: string): Promise<Job> {
    return this.request<Job>(`/jobs/${job_id}`);
  }

  async syncLivePortals(): Promise<{ status: string; total_fetched: number; inserted: number; updated: number; duration_ms: number; expired_deleted?: number }> {
    return this.request('/jobs/sync-live-portals', { method: 'POST' });
  }

  async cleanupExpiredJobs(maxAgeDays: number = 30): Promise<{ status: string; deleted_jobs: number; max_age_days: number }> {
    return this.request(`/jobs/cleanup-expired?max_age_days=${maxAgeDays}`, { method: 'DELETE' });
  }

  // --- Matches ---
  async getMatches(params: { min_score?: number; status?: string; page?: number; size?: number } = {}): Promise<{ items: JobMatch[]; total: number }> {
    const query = new URLSearchParams();
    if (params.min_score) query.append('min_score', String(params.min_score));
    if (params.status) query.append('status', params.status);
    if (params.page) query.append('page', String(params.page));
    if (params.size) query.append('size', String(params.size));

    return this.request<{ items: JobMatch[]; total: number }>(`/matches?${query.toString()}`);
  }

  async getMatchDetail(job_id: string): Promise<JobMatch> {
    return this.request<JobMatch>(`/matches/${job_id}`);
  }

  async updateMatchStatus(job_id: string, status: string): Promise<JobMatch> {
    return this.request<JobMatch>(`/matches/${job_id}/status`, {
      method: 'PUT',
      body: JSON.stringify({ status }),
    });
  }

  async recalculateMatches(): Promise<{ evaluated_jobs: number; matches_found: number }> {
    return this.request('/matches/recalculate', { method: 'POST' });
  }

  // --- Resumes ---
  async getResumes(): Promise<Resume[]> {
    return this.request<Resume[]>('/resumes');
  }

  async getResume(resume_id: string): Promise<Resume> {
    return this.request<Resume>(`/resumes/${resume_id}`);
  }

  async uploadResume(file: File, set_as_primary: boolean = true): Promise<{ resume: Resume; parsed_content: any }> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('set_as_primary', String(set_as_primary));

    const token = this.getToken();
    if (!token) {
      throw new Error('Please sign in or use the 1-Click Demo Login before uploading resumes.');
    }

    const headers: Record<string, string> = {
      'Authorization': `Bearer ${token}`,
    };

    let response: Response;
    try {
      response = await fetch(`${API_BASE_URL}/resumes/upload`, {
        method: 'POST',
        headers,
        body: formData,
      });
    } catch (fetchErr: any) {
      throw new Error(
        'Unable to connect to the backend. Please ensure the Docker services are running.'
      );
    }

    if (response.status === 401) {
      this.clearToken();
      throw new Error('Session expired. Please click Sign In in the top right to continue.');
    }

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err?.error?.message || err?.detail || err?.message || 'Failed to upload resume');
    }

    return response.json();
  }

  async setPrimaryResume(resume_id: string): Promise<Resume> {
    return this.request<Resume>(`/resumes/${resume_id}/primary`, { method: 'PUT' });
  }

  async deleteResume(resume_id: string): Promise<void> {
    return this.request(`/resumes/${resume_id}`, { method: 'DELETE' });
  }

  // --- AI Agents ---
  async analyzeJob(params: { job_id?: string; job_title?: string; company?: string; job_description?: string }): Promise<JobAnalysisResult> {
    return this.request<JobAnalysisResult>('/ai/analyze-job', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  async evaluateATS(params: { job_id?: string; resume_id?: string; custom_job_text?: string; custom_resume_text?: string }): Promise<ATSScoreResult> {
    return this.request<ATSScoreResult>('/ai/ats-score', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  async tailorResume(params: { resume_id?: string; job_id?: string; target_role?: string; target_company?: string; save_as_version?: boolean }): Promise<ResumeTailorResult> {
    return this.request<ResumeTailorResult>('/ai/tailor-resume', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  async generateCoverLetter(params: { job_id?: string; resume_id?: string; tone?: string; custom_instructions?: string }): Promise<CoverLetterResult> {
    return this.request<CoverLetterResult>('/ai/cover-letter', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  async getSalaryBenchmark(params: {
    job_id?: string;
    role_title: string;
    company: string;
    location?: string;
    years_of_experience?: number;
    skills?: string[];
  }): Promise<SalaryBenchmarkResult> {
    return this.request<SalaryBenchmarkResult>('/ai/salary-insights', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  async benchmarkSalary(params: {
    job_id?: string;
    role_title: string;
    company: string;
    location?: string;
    years_of_experience?: number;
    skills?: string[];
  }): Promise<SalaryBenchmarkResult> {
    return this.getSalaryBenchmark(params);
  }

  async submitMatchFeedback(
    job_id: string,
    rating: 'thumbs_up' | 'thumbs_down',
    reasons: string[] = [],
    comments?: string
  ): Promise<any> {
    return this.request(`/matches/${job_id}/feedback`, {
      method: 'POST',
      body: JSON.stringify({ rating, reasons, comments }),
    });
  }

  // --- Applications ---
  async getApplications(status?: string): Promise<{ items: Application[]; total: number }> {
    const q = status ? `?status=${status}` : '';
    return this.request<{ items: Application[]; total: number }>(`/applications${q}`);
  }

  async getApplicationStats(): Promise<ApplicationStats> {
    return this.request<ApplicationStats>('/applications/stats');
  }

  async createApplication(params: { job_id: string; status?: string; notes?: string }): Promise<Application> {
    return this.request<Application>('/applications', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  async updateApplication(id: string, params: { status?: string; notes?: string }): Promise<Application> {
    return this.request<Application>(`/applications/${id}`, {
      method: 'PUT',
      body: JSON.stringify(params),
    });
  }

  async deleteApplication(id: string): Promise<void> {
    return this.request(`/applications/${id}`, { method: 'DELETE' });
  }

  // --- Notifications ---
  async getNotifications(unread_only: boolean = false): Promise<{ items: Notification[]; total: number; unread_count: number }> {
    const q = unread_only ? '?unread_only=true' : '';
    return this.request<{ items: Notification[]; total: number; unread_count: number }>(`/notifications${q}`);
  }

  async getUnreadCount(): Promise<{ unread_count: number }> {
    if (!this.token) {
      return { unread_count: 0 };
    }
    return this.request<{ unread_count: number }>('/notifications/unread-count');
  }

  async markNotificationAsRead(id: string): Promise<Notification> {
    return this.request<Notification>(`/notifications/${id}/read`, { method: 'PUT' });
  }

  async markAllNotificationsAsRead(): Promise<{ updated: number }> {
    return this.request<{ updated: number }>('/notifications/read-all', { method: 'PUT' });
  }
}

export const api = new APIClient();
