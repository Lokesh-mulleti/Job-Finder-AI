import React from 'react';
import {
  Building2,
  CheckCircle2,
  ExternalLink,
  MapPin,
  Sparkles,
  TrendingUp,
  X,
  Zap,
} from 'lucide-react';
import { Job, JobMatch } from '../../types';
import { formatSalaryRange, getPortalBadgeInfo } from '../../utils/format';
import { ScoreGauge } from '../common/ScoreGauge';
import { SkillBadge } from '../common/SkillBadge';

interface MatchDetailModalProps {
  match: JobMatch | null;
  isOpen: boolean;
  onClose: () => void;
  onOpenAIStudio: (jobId: string, initialTab: 'analysis' | 'ats' | 'tailor' | 'coverLetter') => void;
  onSaveToKanban: (jobId: string) => void;
  onApplyAndTrack?: (job: Job) => void;
  isApplied?: boolean;
}

export const MatchDetailModal: React.FC<MatchDetailModalProps> = ({
  match,
  isOpen,
  onClose,
  onOpenAIStudio,
  onSaveToKanban,
  onApplyAndTrack,
  isApplied = false,
}) => {
  if (!isOpen || !match) return null;

  const { job, explanation } = match;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <div className="fixed inset-0 bg-black/80 backdrop-blur-sm" onClick={onClose} />

      {/* Modal Container */}
      <div className="relative w-full max-w-3xl max-h-[90vh] bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl overflow-hidden flex flex-col z-10 animate-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="p-6 border-b border-slate-800 flex items-start justify-between gap-4 bg-slate-900">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-1.5 flex-wrap">
              <span className={`px-2.5 py-0.5 text-xs font-bold rounded-md ${getPortalBadgeInfo(job.source).bg} ${getPortalBadgeInfo(job.source).text} border ${getPortalBadgeInfo(job.source).border} uppercase tracking-wider`}>
                {getPortalBadgeInfo(job.source).label}
              </span>
              {isApplied && (
                <span className="px-2.5 py-0.5 text-xs font-bold rounded-md bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                  Applied in Kanban
                </span>
              )}
              <span className="px-2.5 py-0.5 text-xs font-semibold rounded-md bg-slate-800 text-slate-300 border border-slate-700">
                {job.experience_level || 'All Experience Levels'}
              </span>
              <span className="px-2.5 py-0.5 text-xs font-semibold rounded-md bg-slate-800 text-slate-300 border border-slate-700">
                {job.employment_type || 'Full-time'}
              </span>
              {job.is_remote && (
                <span className="px-2.5 py-0.5 text-xs font-semibold rounded-md bg-slate-800 text-slate-300 border border-slate-700">
                  Remote Friendly
                </span>
              )}
            </div>
            <h2 className="text-xl font-bold text-white">{job.title}</h2>
            <div className="flex items-center gap-4 text-xs text-slate-300 mt-2 flex-wrap">
              <span className="flex items-center gap-1.5 font-semibold text-white">
                <Building2 className="w-4 h-4 text-slate-400" />
                {job.company}
              </span>
              {job.location && (
                <span className="flex items-center gap-1.5 text-slate-300">
                  <MapPin className="w-4 h-4 text-slate-400" />
                  {job.location}
                </span>
              )}
              {job.salary_min && (
                <span className="flex items-center gap-1.5 text-amber-300 font-bold bg-amber-500/10 px-2 py-0.5 rounded-md border border-amber-500/20">
                  {formatSalaryRange(job.salary_min, job.salary_max, job.currency)}
                </span>
              )}
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Scrollable Content */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-6">
          {/* 6-Factor Compatibility Breakdown */}
          <div className="p-4 sm:p-5 rounded-xl bg-[#121418] border border-slate-800">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
              <div className="flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-brand-400" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                  6-Factor Compatibility Radar
                </h3>
              </div>
              <span className="text-xs font-semibold text-slate-300">
                Overall Compatibility: <strong className="text-brand-400 font-bold tabular-nums">{match.overall_score}%</strong>
              </span>
            </div>

            <div className="grid grid-cols-2 xs:grid-cols-3 md:grid-cols-6 gap-4 pt-2">
              <ScoreGauge score={match.skill_score} label="Skills (30%)" size="sm" />
              <ScoreGauge score={match.semantic_score} label="Semantic (30%)" size="sm" />
              <ScoreGauge score={match.experience_score} label="Seniority (15%)" size="sm" />
              <ScoreGauge score={match.location_score} label="Location (10%)" size="sm" />
              <ScoreGauge score={match.preference_score} label="Pref (10%)" size="sm" />
              <ScoreGauge score={match.freshness_score} label="Fresh (5%)" size="sm" />
            </div>
          </div>

          {/* Explainable AI Recommendations */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
              <Sparkles className="w-4 h-4 text-brand-400" />
              Why this job matches your profile
            </h4>
            <div className="space-y-2">
              {explanation.rationale_bullets.map((bullet, idx) => (
                <div key={idx} className="flex items-start gap-2.5 text-xs text-slate-200">
                  <CheckCircle2 className="w-4 h-4 text-brand-400 shrink-0 mt-0.5" />
                  <span>{bullet}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Structured Job Requirements */}
          {job.requirements && job.requirements.length > 0 && (
            <div className="space-y-2.5 p-4 rounded-xl bg-slate-950 border border-slate-800">
              <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider">
                Key Requirements & Qualifications
              </h4>
              <div className="space-y-1.5 pt-1">
                {job.requirements.map((req, idx) => (
                  <div key={idx} className="flex items-start gap-2 text-xs text-slate-300">
                    <CheckCircle2 className="w-3.5 h-3.5 text-brand-400 shrink-0 mt-0.5" />
                    <span>{req}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Skills Breakdown */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
              Required Technical Competencies
            </h4>
            <div className="flex flex-wrap gap-2">
              {match.matched_skills.map((skill) => (
                <SkillBadge key={skill} name={skill} matched />
              ))}
              {match.missing_skills.map((skill) => (
                <SkillBadge key={skill} name={skill} missing />
              ))}
            </div>
          </div>

          {/* Full Job Description */}
          <div className="space-y-2">
            <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
              Job Description
            </h4>
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-300 leading-relaxed max-h-56 overflow-y-auto whitespace-pre-line">
              {job.description}
            </div>
          </div>
        </div>

        {/* Modal Footer / Action Bar */}
        <div className="p-4 border-t border-slate-800 bg-[#15171b] flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => {
                onClose();
                onOpenAIStudio(job.id, 'ats');
              }}
              className="px-3 py-2 rounded-xl text-xs font-bold bg-slate-800 text-slate-200 hover:bg-slate-700 transition"
            >
              ATS Audit
            </button>
            <button
              onClick={() => {
                onClose();
                onOpenAIStudio(job.id, 'tailor');
              }}
              className="px-3 py-2 rounded-xl text-xs font-bold bg-slate-800 text-brand-300 border border-slate-700 hover:bg-slate-700 transition flex items-center gap-1.5"
            >
              <Zap className="w-3.5 h-3.5 text-brand-400" />
              Tailor Resume
            </button>
            <button
              onClick={() => {
                onClose();
                onOpenAIStudio(job.id, 'coverLetter');
              }}
              className="px-3 py-2 rounded-xl text-xs font-bold bg-slate-800 text-slate-200 hover:bg-slate-700 transition"
            >
              Cover Letter
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => onSaveToKanban(job.id)}
              className="px-3.5 py-2 rounded-xl text-xs font-bold bg-slate-800 text-slate-200 hover:bg-slate-700 border border-slate-700 transition"
            >
              Save to Tracker
            </button>
            {onApplyAndTrack ? (
              <button
                onClick={() => {
                  onApplyAndTrack(job);
                }}
                className="px-4 py-2 rounded-xl text-xs font-semibold bg-brand-600 text-white hover:bg-brand-500 transition flex items-center gap-1.5 shadow-sm"
              >
                {isApplied ? 'Re-open Application' : 'Apply & Track in Kanban'}
                <ExternalLink className="w-3.5 h-3.5" />
              </button>
            ) : (
              <a
                href={job.job_url}
                target="_blank"
                rel="noopener noreferrer"
                className="px-4 py-2 rounded-xl text-xs font-semibold bg-brand-600 text-white hover:bg-brand-500 transition flex items-center gap-1.5 shadow-sm"
              >
                Official Apply
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
