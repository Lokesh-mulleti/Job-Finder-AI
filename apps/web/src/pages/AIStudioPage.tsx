import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  CheckCircle,
  Copy,
  Download,
  FileCheck,
  FileText,
  IndianRupee,
  Layers,
  Search,
  Sparkles,
  Zap,
} from 'lucide-react';
import { api } from '../api/client';
import { ScoreGauge } from '../components/common/ScoreGauge';
import { SkillBadge } from '../components/common/SkillBadge';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import {
  ATSScoreResult,
  CoverLetterResult,
  Job,
  JobAnalysisResult,
  ResumeTailorResult,
  SalaryBenchmarkResult,
} from '../types';
import { CacheService } from '../utils/cache';
import { formatINR } from '../utils/format';

export const AIStudioPage: React.FC = () => {
  const { user, openAuthModal } = useAuth();
  const { showToast } = useToast();
  const [searchParams] = useSearchParams();
  const initialJobId = searchParams.get('jobId') || '';
  const initialTab = searchParams.get('tab') || 'analysis';

  const [activeTab, setActiveTab] = useState<'analysis' | 'ats' | 'tailor' | 'coverLetter' | 'salary'>(
    initialTab as any
  );
  const [jobId, setJobId] = useState(initialJobId);
  const [jobsList, setJobsList] = useState<Job[]>([]);

  const [isLoading, setIsLoading] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<JobAnalysisResult | null>(
    CacheService.get('ai_analysis')
  );
  const [atsResult, setAtsResult] = useState<ATSScoreResult | null>(
    CacheService.get('ai_ats')
  );
  const [tailorResult, setTailorResult] = useState<ResumeTailorResult | null>(
    CacheService.get('ai_tailor')
  );
  const [coverLetterResult, setCoverLetterResult] = useState<CoverLetterResult | null>(
    CacheService.get('ai_cover_letter')
  );
  const [salaryResult, setSalaryResult] = useState<SalaryBenchmarkResult | null>(
    CacheService.get('ai_salary')
  );

  // Form inputs
  const [jobTitle, setJobTitle] = useState('Senior AI / ML Systems Engineer');
  const [company, setCompany] = useState('Swiggy');
  const [jobDesc, setJobDesc] = useState(
    'Looking for a Senior AI & Backend Engineer with Python, FastAPI, Docker, and pgvector to build autonomous multi-agent pipelines and GenAI recommendation models. Salary: ₹28 - ₹42 LPA.'
  );
  const [coverLetterTone, setCoverLetterTone] = useState('Confident & Technical');
  const [resumeViewMode, setResumeViewMode] = useState<'bullets' | 'full'>('full');

  useEffect(() => {
    const loadJobs = async () => {
      try {
        const cached = CacheService.get<Job[]>('radar_jobs');
        if (cached && cached.length > 0) {
          setJobsList(cached);
        }
        const res = await api.getJobs({ size: 50 });
        const items = res.items || [];
        setJobsList(items);
        CacheService.set('radar_jobs', items, 300000);
        if (initialJobId) {
          const selected = items.find((j) => j.id === initialJobId);
          if (selected) {
            setJobTitle(selected.title);
            setCompany(selected.company);
            setJobDesc(selected.description);
          }
        }
      } catch {
        // Ignore
      }
    };
    loadJobs();
  }, [initialJobId]);

  const handleSelectJob = (id: string) => {
    setJobId(id);
    const selected = jobsList.find((j) => j.id === id);
    if (selected) {
      setJobTitle(selected.title);
      setCompany(selected.company);
      setJobDesc(selected.description);
    }
  };

  const ensureAuth = () => {
    if (!user) {
      openAuthModal();
      showToast('Please sign in first to run AI agents.', 'info');
      return false;
    }
    return true;
  };

  // Agent 1: Deep Job Intelligence
  const runJobAnalysis = async () => {
    if (!ensureAuth()) return;
    setIsLoading(true);
    try {
      const res = await api.analyzeJob({
        job_id: jobId || undefined,
        job_title: jobTitle,
        company,
        job_description: jobDesc,
      });
      setAnalysisResult(res);
      CacheService.set('ai_analysis', res, 600000);
      showToast('Job Intelligence analysis completed.');
    } catch (e: any) {
      showToast(e.message || 'Analysis failed', 'error');
    } finally {
      setIsLoading(false);
    }
  };

  // Agent 2: Elaborate ATS Keyword Audit
  const runATSAudit = async () => {
    if (!ensureAuth()) return;
    setIsLoading(true);
    try {
      const res = await api.evaluateATS({
        job_id: jobId || undefined,
        custom_job_text: `${jobTitle} at ${company}\n\n${jobDesc}`,
      });
      setAtsResult(res);
      CacheService.set('ai_ats', res, 600000);
      showToast('ATS Keyword Audit completed.');
    } catch (e: any) {
      showToast(e.message || 'ATS Audit failed', 'error');
    } finally {
      setIsLoading(false);
    }
  };

  // Agent 3: Grounded Resume Tailoring & Generation
  const runResumeTailoring = async () => {
    if (!ensureAuth()) return;
    setIsLoading(true);
    try {
      const res = await api.tailorResume({
        job_id: jobId || undefined,
        target_role: jobTitle,
        target_company: company,
        save_as_version: true,
      });
      setTailorResult(res);
      CacheService.set('ai_tailor', res, 600000);
      showToast('Tailored resume generated and grounded in your profile.');
    } catch (e: any) {
      showToast(e.message || 'Resume tailoring failed', 'error');
    } finally {
      setIsLoading(false);
    }
  };

  // Agent 4: Elaborate Cover Letter Generation
  const runCoverLetterGen = async () => {
    if (!ensureAuth()) return;
    setIsLoading(true);
    try {
      const res = await api.generateCoverLetter({
        job_id: jobId || undefined,
        tone: coverLetterTone,
        custom_instructions: `Tailor specifically for ${jobTitle} at ${company}. Include STAR highlights.`,
      });
      setCoverLetterResult(res);
      CacheService.set('ai_cover_letter', res, 600000);
      showToast('Cover letter generated.');
    } catch (e: any) {
      showToast(e.message || 'Cover letter generation failed', 'error');
    } finally {
      setIsLoading(false);
    }
  };

  // Agent 5: Salary Intelligence (INR & Global)
  const runSalaryBenchmark = async () => {
    if (!ensureAuth()) return;
    setIsLoading(true);
    try {
      const userSkills = (user?.skills?.map((s) => s.skill?.name).filter(Boolean) as string[]) || [];
      const userYoe = user?.profile?.years_of_experience || 4.0;
      const selectedJob = jobsList.find((j) => j.id === jobId);
      const loc = selectedJob?.location || user?.profile?.location || 'Bangalore, India';

      const res = await api.benchmarkSalary({
        job_id: jobId || undefined,
        role_title: jobTitle,
        company,
        location: loc,
        years_of_experience: userYoe,
        skills: userSkills.length > 0 ? userSkills : ['Python', 'FastAPI', 'PostgreSQL', 'Docker'],
      });
      setSalaryResult(res);
      CacheService.set('ai_salary', res, 600000);
      showToast('Salary intelligence benchmarked.');
    } catch (e: any) {
      showToast(e.message || 'Salary benchmark failed', 'error');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDownloadFile = (content: string, filename: string, mimeType: string) => {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showToast(`Downloaded ${filename}`);
  };

  const formatCompensation = (amount: number, currency: string) => {
    if (!currency || currency.toUpperCase() === 'INR') {
      return formatINR(amount);
    }
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: currency.toUpperCase(),
      maximumFractionDigits: 0,
    }).format(amount);
  };

  const agentTabs = [
    { id: 'analysis', label: '1. Scope & Gap', icon: Search },
    { id: 'ats', label: '2. ATS Audit', icon: FileCheck },
    { id: 'tailor', label: '3. Resume Tailor', icon: Zap },
    { id: 'coverLetter', label: '4. Cover Letter', icon: FileText },
    { id: 'salary', label: '5. Salary Intel', icon: IndianRupee },
  ] as const;

  return (
    <div className="space-y-6 w-full animate-in fade-in duration-200">
      {/* Header */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center gap-2.5">
          <Bot className="w-6 h-6 text-brand-400 shrink-0" />
          AI Multi-Agent Studio
        </h1>
        <p className="text-sm text-slate-300 mt-1">
          Five specialized career agents for scope intelligence, ATS keyword audits, grounded STAR resume tailoring, cover letters, and market salary benchmarks
        </p>
      </div>

      {/* Full-Scale 12-Column Responsive Split Workspace */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* Left Column: Opportunity Context Panel */}
        <div className="xl:col-span-4 xl:sticky xl:top-20 glass-panel p-5 rounded-2xl space-y-4">
          <div className="flex items-center justify-between gap-2 pb-3 border-b border-slate-800">
            <span className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <Layers className="w-4 h-4 text-brand-400" />
              Target Job Context
            </span>
            <span className="text-[11px] font-semibold text-slate-400">
              {jobsList.length} jobs loaded
            </span>
          </div>

          {jobsList.length > 0 && (
            <div>
              <label className="text-xs font-semibold text-slate-300 block mb-1.5">
                Load From Active Radar
              </label>
              <select
                value={jobId}
                onChange={(e) => handleSelectJob(e.target.value)}
                className="w-full h-10 bg-[#121418] text-slate-200 text-xs sm:text-sm font-semibold rounded-xl px-3 border border-slate-700 focus:outline-none focus:border-brand-500 truncate"
              >
                <option value="">-- Custom Opportunity / Manual Input --</option>
                {jobsList.map((j) => (
                  <option key={j.id} value={j.id}>
                    {j.title} ({j.company}) — {j.source.toUpperCase()}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-1 gap-3">
            <div>
              <label className="text-xs font-semibold text-slate-300 block mb-1.5">Target Role Title</label>
              <input
                type="text"
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                className="w-full h-10 bg-[#121418] border border-slate-700 rounded-xl px-3 text-sm text-slate-100 focus:outline-none focus:border-brand-500"
              />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-300 block mb-1.5">Company / Organization</label>
              <input
                type="text"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                className="w-full h-10 bg-[#121418] border border-slate-700 rounded-xl px-3 text-sm text-slate-100 focus:outline-none focus:border-brand-500"
              />
            </div>
          </div>

          <div>
            <label className="text-xs font-semibold text-slate-300 block mb-1.5">Job Description & Requirements</label>
            <textarea
              rows={6}
              value={jobDesc}
              onChange={(e) => setJobDesc(e.target.value)}
              className="w-full bg-[#121418] border border-slate-700 rounded-xl p-3 text-xs sm:text-sm text-slate-200 focus:outline-none focus:border-brand-500 leading-relaxed"
            />
          </div>
        </div>

        {/* Right Column: Agent Workspace */}
        <div className="xl:col-span-8 space-y-5 min-w-0">
          {/* Agents Tab Navigation */}
          <div className="flex items-center gap-1.5 p-1.5 glass-panel rounded-2xl overflow-x-auto no-scrollbar">
            {agentTabs.map((t) => {
              const Icon = t.icon;
              const isActive = activeTab === t.id;
              return (
                <button
                  key={t.id}
                  onClick={() => setActiveTab(t.id)}
                  className={`flex-1 min-w-[130px] px-3.5 py-2.5 rounded-xl text-xs sm:text-sm font-bold transition flex items-center justify-center gap-2 shrink-0 ${
                    isActive
                      ? 'bg-brand-600 text-white shadow-sm'
                      : 'text-slate-300 hover:text-white hover:bg-slate-800/80'
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span>{t.label}</span>
                </button>
              );
            })}
          </div>

          {/* Tab 1: Deep Job Intelligence */}
          {activeTab === 'analysis' && (
            <div className="space-y-5 animate-in fade-in duration-150">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <h3 className="text-base font-bold text-white">
                  Scope, Seniority & Technical Gap Intelligence
                </h3>
                <button
                  onClick={runJobAnalysis}
                  disabled={isLoading}
                  className="px-5 py-2.5 bg-brand-600 hover:bg-brand-500 text-white text-sm font-bold rounded-xl transition flex items-center justify-center gap-2 shadow-sm"
                >
                  <Sparkles className="w-4 h-4" />
                  {isLoading ? 'Analyzing Scope...' : 'Run Job Analysis'}
                </button>
              </div>

              {analysisResult ? (
                <div className="glass-panel p-5 sm:p-6 rounded-2xl space-y-5">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 rounded-xl bg-[#121418] border border-slate-800">
                      <span className="text-[11px] font-bold text-brand-400 uppercase tracking-wider">Role Summary</span>
                      <p className="text-sm text-slate-200 mt-1.5 leading-relaxed">{analysisResult.role_summary}</p>
                    </div>
                    <div className="p-4 rounded-xl bg-[#121418] border border-slate-800 space-y-2">
                      <div>
                        <span className="text-[11px] font-bold text-brand-400 uppercase tracking-wider">Seniority Level</span>
                        <p className="text-sm text-white font-semibold mt-1">{analysisResult.seniority_level}</p>
                      </div>
                      <div>
                        <span className="text-[11px] font-bold text-amber-400 uppercase tracking-wider">Compensation Signal</span>
                        <p className="text-sm text-slate-200 mt-1">{analysisResult.compensation_insights}</p>
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div className="space-y-2.5 p-4 rounded-xl bg-[#121418] border border-slate-800">
                      <h4 className="text-xs font-bold text-brand-400 uppercase tracking-wider">Must-Have Core Competencies</h4>
                      <div className="flex flex-wrap gap-1.5">
                        {analysisResult.must_have_skills.map((sk) => (
                          <SkillBadge key={sk} name={sk} matched />
                        ))}
                      </div>
                    </div>
                    <div className="space-y-2.5 p-4 rounded-xl bg-[#121418] border border-slate-800">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Nice-To-Have Skills</h4>
                      <div className="flex flex-wrap gap-1.5">
                        {analysisResult.nice_to_have_skills.map((sk) => (
                          <SkillBadge key={sk} name={sk} />
                        ))}
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div className="p-4 rounded-xl bg-emerald-500/5 border border-emerald-500/20 space-y-2">
                      <span className="text-xs font-bold text-emerald-400 flex items-center gap-1.5 uppercase tracking-wider">
                        <CheckCircle className="w-4 h-4" /> Green Flags
                      </span>
                      <ul className="text-xs sm:text-sm text-slate-200 list-disc list-inside space-y-1.5">
                        {analysisResult.green_flags.map((gf, idx) => (
                          <li key={idx}>{gf}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="p-4 rounded-xl bg-rose-500/5 border border-rose-500/20 space-y-2">
                      <span className="text-xs font-bold text-rose-400 flex items-center gap-1.5 uppercase tracking-wider">
                        <AlertTriangle className="w-4 h-4" /> Considerations & Risks
                      </span>
                      <ul className="text-xs sm:text-sm text-slate-200 list-disc list-inside space-y-1.5">
                        {analysisResult.red_flags.length > 0 ? (
                          analysisResult.red_flags.map((rf, idx) => <li key={idx}>{rf}</li>)
                        ) : (
                          <li>No concerning red flags detected in posting.</li>
                        )}
                      </ul>
                    </div>
                  </div>

                  <div className="p-4 rounded-xl bg-brand-500/10 border border-brand-500/25 space-y-1">
                    <span className="text-xs font-bold text-brand-300 uppercase tracking-wider">Candidate Gap Analysis</span>
                    <p className="text-sm text-slate-100 leading-relaxed">
                      {analysisResult.candidate_gap_analysis}
                    </p>
                  </div>
                </div>
              ) : (
                <div className="glass-panel p-12 rounded-2xl text-center text-slate-400">
                  <Bot className="w-10 h-10 mx-auto text-slate-500 mb-3" />
                  <p className="text-base font-bold text-white">Job Intelligence Agent Ready</p>
                  <p className="text-sm text-slate-400 mt-1">Click "Run Job Analysis" to inspect must-have skills, flags, and gap alignment.</p>
                </div>
              )}
            </div>
          )}

          {/* Tab 2: Elaborate ATS Keyword Audit */}
          {activeTab === 'ats' && (
            <div className="space-y-5 animate-in fade-in duration-150">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <h3 className="text-base font-bold text-white">
                  ATS Keyword Audit & Parser Risk Detector
                </h3>
                <button
                  onClick={runATSAudit}
                  disabled={isLoading}
                  className="px-5 py-2.5 bg-brand-600 hover:bg-brand-500 text-white text-sm font-bold rounded-xl transition flex items-center justify-center gap-2 shadow-sm"
                >
                  <FileCheck className="w-4 h-4" />
                  {isLoading ? 'Auditing Keywords...' : 'Audit ATS Match'}
                </button>
              </div>

              {atsResult ? (
                <div className="glass-panel p-5 sm:p-6 rounded-2xl space-y-5">
                  <div className="flex flex-col sm:flex-row items-center gap-6 p-5 rounded-xl bg-[#121418] border border-slate-800">
                    <ScoreGauge score={atsResult.ats_score_pct} size="lg" label="ATS Score" />
                    <div className="space-y-1.5 text-center sm:text-left">
                      <h4 className="text-base sm:text-lg font-bold text-white">
                        {atsResult.ats_score_pct >= 80 ? 'Strong ATS Screening Readiness' : 'Optimization Recommended for ATS Filters'}
                      </h4>
                      <p className="text-sm text-slate-300 leading-relaxed">
                        {atsResult.detailed_summary}
                      </p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 rounded-xl bg-[#121418] border border-slate-800 space-y-3">
                      <h4 className="text-xs font-bold text-rose-400 uppercase tracking-wider">
                        Missing High-Yield Keywords
                      </h4>
                      <div className="flex flex-wrap gap-1.5">
                        {atsResult.missing_critical_skills.map((sk) => (
                          <SkillBadge key={sk} name={sk} missing />
                        ))}
                      </div>
                    </div>

                    <div className="p-4 rounded-xl bg-[#121418] border border-slate-800 space-y-3">
                      <h4 className="text-xs font-bold text-emerald-400 uppercase tracking-wider">
                        Recognized Hard Skills
                      </h4>
                      <div className="flex flex-wrap gap-1.5">
                        {atsResult.hard_skills_found.map((sk) => (
                          <SkillBadge key={sk} name={sk} matched />
                        ))}
                      </div>
                    </div>
                  </div>

                  {atsResult.missing_skills_integration_guide && atsResult.missing_skills_integration_guide.length > 0 && (
                    <div className="p-5 rounded-xl bg-brand-500/10 border border-brand-500/25 space-y-2.5">
                      <h4 className="text-xs font-bold text-brand-300 uppercase tracking-wider flex items-center gap-2">
                        <Sparkles className="w-4 h-4 text-brand-400" />
                        Keyword Integration Guide
                      </h4>
                      <div className="space-y-2">
                        {atsResult.missing_skills_integration_guide.map((guide, idx) => (
                          <div key={idx} className="flex items-start gap-2.5 text-sm text-slate-200 leading-relaxed">
                            <ArrowRight className="w-4 h-4 text-brand-400 shrink-0 mt-1" />
                            <span>{guide}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {atsResult.weak_phrases_detected && atsResult.weak_phrases_detected.length > 0 && (
                    <div className="p-5 rounded-xl bg-amber-500/10 border border-amber-500/25 space-y-2.5">
                      <h4 className="text-xs font-bold text-amber-300 uppercase tracking-wider flex items-center gap-2">
                        <Zap className="w-4 h-4 text-amber-400" />
                        Action Verb & Impact Upgrades
                      </h4>
                      <div className="space-y-2">
                        {atsResult.weak_phrases_detected.map((phrase, idx) => (
                          <div key={idx} className="flex items-start gap-2.5 text-sm text-slate-200 leading-relaxed">
                            <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-1" />
                            <span>{phrase}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="space-y-2.5 p-5 rounded-xl bg-[#121418] border border-slate-800">
                    <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
                      Optimization Roadmap
                    </h4>
                    <div className="space-y-2">
                      {atsResult.optimization_tips.map((tip, idx) => (
                        <div key={idx} className="flex items-start gap-3 text-sm text-slate-300">
                          <span className="w-5 h-5 rounded-full bg-brand-500/20 text-brand-400 text-xs font-bold flex items-center justify-center shrink-0 mt-0.5 tabular-nums">
                            {idx + 1}
                          </span>
                          <span>{tip}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="glass-panel p-12 rounded-2xl text-center text-slate-400">
                  <FileCheck className="w-10 h-10 mx-auto text-slate-500 mb-3" />
                  <p className="text-base font-bold text-white">ATS Keyword Agent Ready</p>
                  <p className="text-sm text-slate-400 mt-1">Scan keyword density and get targeted integration guidance.</p>
                </div>
              )}
            </div>
          )}

          {/* Tab 3: Grounded Resume Tailoring */}
          {activeTab === 'tailor' && (
            <div className="space-y-5 animate-in fade-in duration-150">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <h3 className="text-base font-bold text-white">
                    Grounded STAR Resume Tailor & Generator
                  </h3>
                  <p className="text-xs sm:text-sm text-slate-400 mt-0.5">
                    Quantified STAR bullet points strictly grounded in your verified experience
                  </p>
                </div>

                <button
                  onClick={runResumeTailoring}
                  disabled={isLoading}
                  className="px-5 py-2.5 bg-brand-600 hover:bg-brand-500 text-white text-sm font-bold rounded-xl transition flex items-center justify-center gap-2 shadow-sm shrink-0"
                >
                  <Zap className="w-4 h-4" />
                  {isLoading ? 'Generating Resume...' : 'Tailor Resume'}
                </button>
              </div>

              {tailorResult ? (
                <div className="glass-panel p-5 sm:p-6 rounded-2xl space-y-5">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-4 border-b border-slate-800">
                    <div className="px-3 py-2 rounded-xl bg-emerald-500/10 border border-emerald-500/25 flex items-center gap-2 text-xs font-semibold text-emerald-300">
                      <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0" />
                      <span>{tailorResult.avoided_hallucinations_note}</span>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <button
                        onClick={() => setResumeViewMode('full')}
                        className={`px-3 py-1.5 rounded-xl text-xs font-bold transition ${
                          resumeViewMode === 'full'
                            ? 'bg-brand-600 text-white'
                            : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                        }`}
                      >
                        Full Document
                      </button>
                      <button
                        onClick={() => setResumeViewMode('bullets')}
                        className={`px-3 py-1.5 rounded-xl text-xs font-bold transition ${
                          resumeViewMode === 'bullets'
                            ? 'bg-brand-600 text-white'
                            : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                        }`}
                      >
                        STAR Bullets
                      </button>
                    </div>
                  </div>

                  {resumeViewMode === 'full' && (tailorResult.full_tailored_resume_markdown || tailorResult.full_tailored_resume_text) ? (
                    <div className="space-y-4">
                      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#121418] p-3.5 rounded-xl border border-slate-800">
                        <span className="text-xs sm:text-sm font-bold text-slate-200">
                          Export Tailored Resume
                        </span>
                        <div className="flex flex-wrap items-center gap-2">
                          <button
                            onClick={() => {
                              navigator.clipboard.writeText(tailorResult.full_tailored_resume_text || tailorResult.full_tailored_resume_markdown || '');
                              showToast('Full resume copied to clipboard.');
                            }}
                            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 transition flex items-center gap-1.5 border border-slate-700"
                          >
                            <Copy className="w-3.5 h-3.5 text-brand-400" />
                            Copy
                          </button>
                          <button
                            onClick={() => handleDownloadFile(tailorResult.full_tailored_resume_markdown || '', `${company.toLowerCase()}_tailored_resume.md`, 'text/markdown')}
                            className="px-3 py-1.5 rounded-lg bg-brand-600/20 hover:bg-brand-600/30 text-xs font-semibold text-brand-300 transition flex items-center gap-1.5 border border-brand-500/30"
                          >
                            <Download className="w-3.5 h-3.5 text-brand-400" />
                            .md
                          </button>
                          <button
                            onClick={() => handleDownloadFile(tailorResult.full_tailored_resume_text || '', `${company.toLowerCase()}_tailored_resume.txt`, 'text/plain')}
                            className="px-3 py-1.5 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/30 text-xs font-semibold text-emerald-300 transition flex items-center gap-1.5 border border-emerald-500/30"
                          >
                            <Download className="w-3.5 h-3.5 text-emerald-400" />
                            .txt
                          </button>
                        </div>
                      </div>

                      <div className="p-5 sm:p-6 rounded-xl bg-[#121418] border border-slate-800 text-xs sm:text-sm text-slate-200 leading-relaxed font-mono whitespace-pre-wrap overflow-x-auto">
                        {tailorResult.full_tailored_resume_text || tailorResult.full_tailored_resume_markdown}
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-5">
                      <div className="space-y-2">
                        <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Targeted Summary</h4>
                        <p className="text-sm text-slate-200 leading-relaxed bg-[#121418] p-4 rounded-xl border border-slate-800">
                          {tailorResult.tailored_summary}
                        </p>
                      </div>

                      <div className="space-y-2">
                        <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                          STAR Impact Bullet Points
                        </h4>
                        <div className="space-y-2.5">
                          {tailorResult.tailored_bullet_points.map((bp, idx) => (
                            <div key={idx} className="p-4 rounded-xl bg-[#121418] border border-slate-800 text-sm text-slate-200 leading-relaxed flex items-start gap-3">
                              <span className="w-5 h-5 rounded-full bg-brand-500/20 text-brand-400 text-xs font-bold flex items-center justify-center shrink-0 mt-0.5 tabular-nums">
                                {idx + 1}
                              </span>
                              <span>{bp}</span>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="space-y-2">
                        <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Emphasized Keywords</h4>
                        <div className="flex flex-wrap gap-1.5">
                          {tailorResult.added_keywords.map((kw) => (
                            <SkillBadge key={kw} name={kw} matched />
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="glass-panel p-12 rounded-2xl text-center text-slate-400">
                  <Zap className="w-10 h-10 mx-auto text-slate-500 mb-3" />
                  <p className="text-base font-bold text-white">Resume Tailor Agent Ready</p>
                  <p className="text-sm text-slate-400 mt-1">Generate a tailored resume with grounded STAR accomplishments.</p>
                </div>
              )}
            </div>
          )}

          {/* Tab 4: Narrative Cover Letter */}
          {activeTab === 'coverLetter' && (
            <div className="space-y-5 animate-in fade-in duration-150">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <span className="text-xs font-bold text-slate-300 uppercase tracking-wider">Tone:</span>
                  <select
                    value={coverLetterTone}
                    onChange={(e) => setCoverLetterTone(e.target.value)}
                    className="h-10 bg-[#121418] text-sm text-slate-200 font-semibold rounded-xl px-3 border border-slate-700 focus:outline-none focus:border-brand-500"
                  >
                    <option value="Confident & Technical">Confident & Technical</option>
                    <option value="Executive & Strategic">Executive & Strategic</option>
                    <option value="Startup Passionate">Startup Passionate</option>
                    <option value="Enthusiastic & Collaborative">Enthusiastic & Collaborative</option>
                  </select>
                </div>

                <button
                  onClick={runCoverLetterGen}
                  disabled={isLoading}
                  className="px-5 py-2.5 bg-brand-600 hover:bg-brand-500 text-white text-sm font-bold rounded-xl transition flex items-center justify-center gap-2 shadow-sm"
                >
                  <FileText className="w-4 h-4" />
                  {isLoading ? 'Generating Narrative...' : 'Generate Cover Letter'}
                </button>
              </div>

              {coverLetterResult ? (
                <div className="glass-panel p-5 sm:p-6 rounded-2xl space-y-5">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-800">
                    <span className="text-sm font-bold text-slate-200">
                      {company} — {coverLetterResult.recipient_title}
                    </span>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => {
                          navigator.clipboard.writeText(coverLetterResult.full_text);
                          showToast('Cover letter copied to clipboard.');
                        }}
                        className="px-3.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 transition flex items-center gap-1.5 border border-slate-700"
                      >
                        <Copy className="w-3.5 h-3.5 text-brand-400" />
                        Copy Text
                      </button>
                      <button
                        onClick={() => handleDownloadFile(coverLetterResult.full_text, `${company.toLowerCase()}_cover_letter.txt`, 'text/plain')}
                        className="px-3.5 py-1.5 rounded-lg bg-brand-600/20 hover:bg-brand-600/30 text-xs font-semibold text-brand-300 transition flex items-center gap-1.5 border border-brand-500/30"
                      >
                        <Download className="w-3.5 h-3.5 text-brand-400" />
                        Download .txt
                      </button>
                    </div>
                  </div>

                  {coverLetterResult.key_achievements_bullet_points && (
                    <div className="p-4 rounded-xl bg-brand-500/10 border border-brand-500/25 space-y-2">
                      <h5 className="text-xs font-bold text-brand-300 uppercase tracking-wider">
                        Key Highlighted Achievements
                      </h5>
                      <ul className="text-sm text-slate-200 space-y-1.5 list-disc list-inside">
                        {coverLetterResult.key_achievements_bullet_points.map((pt, idx) => (
                          <li key={idx}>{pt}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="p-5 sm:p-6 rounded-xl bg-[#121418] border border-slate-800 text-sm text-slate-200 leading-relaxed whitespace-pre-line">
                    {coverLetterResult.full_text}
                  </div>
                </div>
              ) : (
                <div className="glass-panel p-12 rounded-2xl text-center text-slate-400">
                  <FileText className="w-10 h-10 mx-auto text-slate-500 mb-3" />
                  <p className="text-base font-bold text-white">Cover Letter Agent Ready</p>
                  <p className="text-sm text-slate-400 mt-1">Generate a customized multi-paragraph letter tailored to {company}.</p>
                </div>
              )}
            </div>
          )}

          {/* Tab 5: Salary & Negotiation Intelligence */}
          {activeTab === 'salary' && (
            <div className="space-y-5 animate-in fade-in duration-150">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <h3 className="text-base font-bold text-white">
                  Market Compensation Bands, Equity & Negotiation Leverage
                </h3>
                <button
                  onClick={runSalaryBenchmark}
                  disabled={isLoading}
                  className="px-5 py-2.5 bg-brand-600 hover:bg-brand-500 text-white text-sm font-bold rounded-xl transition flex items-center justify-center gap-2 shadow-sm"
                >
                  <IndianRupee className="w-4 h-4" />
                  {isLoading ? 'Benchmarking Market...' : 'Run Salary Benchmark'}
                </button>
              </div>

              {salaryResult ? (
                <div className="glass-panel p-5 sm:p-6 rounded-2xl space-y-5">
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <div className="p-4 rounded-xl bg-[#121418] border border-slate-800 text-center">
                      <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">25th Percentile</span>
                      <p className="text-xl sm:text-2xl font-extrabold text-slate-200 mt-1.5 tabular-nums">
                        {formatCompensation(salaryResult.estimated_base_min, salaryResult.currency)}
                      </p>
                      <span className="text-xs text-slate-400">Base Compensation</span>
                    </div>

                    <div className="p-4 rounded-xl bg-brand-600/10 border border-brand-500/30 text-center">
                      <span className="text-[11px] font-bold text-brand-400 uppercase tracking-wider">Target Median</span>
                      <p className="text-2xl sm:text-3xl font-black text-white mt-1.5 tabular-nums">
                        {formatCompensation(salaryResult.estimated_base_median, salaryResult.currency)}
                      </p>
                      <span className="text-xs text-brand-300 font-semibold">{salaryResult.market_percentile}</span>
                    </div>

                    <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-center">
                      <span className="text-[11px] font-bold text-emerald-400 uppercase tracking-wider">Top Tier / 90th</span>
                      <p className="text-xl sm:text-2xl font-extrabold text-emerald-300 mt-1.5 tabular-nums">
                        {formatCompensation(salaryResult.estimated_base_max, salaryResult.currency)}
                      </p>
                      <span className="text-xs text-emerald-400/80">Stretch Target</span>
                    </div>
                  </div>

                  <div className="p-4 rounded-xl bg-teal-500/10 border border-teal-500/25 space-y-1">
                    <span className="text-xs font-bold text-teal-300 uppercase tracking-wider">Equity / ESOP Guidance</span>
                    <p className="text-sm text-slate-100 font-medium">{salaryResult.equity_grant_estimate}</p>
                  </div>

                  <div className="space-y-3 p-5 rounded-xl bg-[#121418] border border-slate-800">
                    <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider">
                      Negotiation Leverage Points
                    </h4>
                    <div className="space-y-2">
                      {salaryResult.negotiation_leverage_points.map((pt, idx) => (
                        <div key={idx} className="flex items-start gap-2.5 text-sm text-slate-200">
                          <CheckCircle className="w-4 h-4 text-brand-400 shrink-0 mt-1" />
                          <span>{pt}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="space-y-2.5">
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                      Market Compensation Drivers ({salaryResult.location})
                    </h4>
                    <div className="flex flex-wrap gap-2">
                      {salaryResult.compensation_factors.map((factor, idx) => (
                        <span
                          key={idx}
                          className="px-3 py-1 text-xs font-medium rounded-full bg-slate-800 text-slate-200 border border-slate-700"
                        >
                          {factor}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="glass-panel p-12 rounded-2xl text-center text-slate-400">
                  <IndianRupee className="w-10 h-10 mx-auto text-slate-500 mb-3" />
                  <p className="text-base font-bold text-white">Salary Intelligence Agent Ready</p>
                  <p className="text-sm text-slate-400 mt-1">
                    Benchmark compensation percentiles, equity, and negotiation leverage for {jobTitle}.
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
