import React, { useState } from 'react';
import {
  Bookmark,
  Building2,
  CheckCircle2,
  ChevronRight,
  ExternalLink,
  MapPin,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  Zap,
} from 'lucide-react';
import { api } from '../../api/client';
import { Job, JobMatch } from '../../types';
import { formatSalaryRange, getPortalBadgeInfo } from '../../utils/format';
import { ScoreGauge } from '../common/ScoreGauge';
import { SkillBadge } from '../common/SkillBadge';

interface MatchCardProps {
  match: JobMatch;
  onSelect: (match: JobMatch) => void;
  onSaveToKanban: (jobId: string) => void;
  onApplyAndTrack?: (job: Job) => void;
  isApplied?: boolean;
  onOpenAIStudio: (jobId: string, initialTab: 'analysis' | 'ats' | 'tailor' | 'coverLetter') => void;
}

export const MatchCard: React.FC<MatchCardProps> = ({
  match,
  onSelect,
  onSaveToKanban,
  onApplyAndTrack,
  isApplied = false,
  onOpenAIStudio,
}) => {
  const { job, explanation } = match;
  const [feedback, setFeedback] = useState<'thumbs_up' | 'thumbs_down' | null>(null);
  const portal = getPortalBadgeInfo(job.source);

  const handleFeedback = async (rating: 'thumbs_up' | 'thumbs_down') => {
    try {
      setFeedback(rating);
      await api.submitMatchFeedback(job.id, rating, [
        rating === 'thumbs_up' ? 'great_fit' : 'low_salary',
      ]);
    } catch {
      // Ignore
    }
  };

  return (
    <div className="glass-card rounded-2xl p-5 transition-all duration-200 flex flex-col justify-between group h-full">
      {/* Top Header */}
      <div>
        <div className="flex items-start justify-between gap-3 mb-3.5">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-1.5 mb-2 flex-wrap">
              <span className={`px-2 py-0.5 text-[11px] font-bold rounded-md ${portal.bg} ${portal.text} border ${portal.border} uppercase tracking-wider`}>
                {portal.label}
              </span>
              {isApplied && (
                <span className="px-2 py-0.5 text-[11px] font-bold rounded-md bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                  Applied
                </span>
              )}
              {job.is_remote && (
                <span className="px-2 py-0.5 text-[11px] font-semibold rounded-md bg-slate-800 text-slate-300 border border-slate-700">
                  Remote
                </span>
              )}
            </div>

            <h3
              onClick={() => onSelect(match)}
              className="text-base font-bold text-slate-50 group-hover:text-brand-300 transition cursor-pointer line-clamp-2 leading-snug"
            >
              {job.title}
            </h3>

            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-300 mt-2">
              <span className="flex items-center gap-1.5 font-semibold text-slate-200">
                <Building2 className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                <span className="truncate">{job.company}</span>
              </span>
              {job.location && (
                <span className="flex items-center gap-1 text-slate-300">
                  <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  <span className="truncate">{job.location}</span>
                </span>
              )}
            </div>

            {job.salary_min && (
              <div className="inline-flex items-center mt-2.5 px-2.5 py-0.5 text-xs font-bold rounded-md bg-amber-500/10 text-amber-300 border border-amber-500/25 tabular-nums">
                {formatSalaryRange(job.salary_min, job.salary_max, job.currency)}
              </div>
            )}
          </div>

          <div className="shrink-0">
            <ScoreGauge score={match.overall_score} size="md" label="Match" />
          </div>
        </div>

        {/* AI Key Reason Pill */}
        {explanation.rationale_bullets.length > 0 && (
          <div className="p-3 rounded-xl bg-[#121418] border border-slate-800/90 mb-3.5 flex items-start gap-2">
            <Sparkles className="w-4 h-4 text-brand-400 shrink-0 mt-0.5" />
            <p className="text-xs sm:text-[13px] text-slate-300 line-clamp-2 leading-relaxed">
              {explanation.rationale_bullets[0]}
            </p>
          </div>
        )}

        {/* Skills Tag Pills */}
        <div className="flex flex-wrap gap-1.5 mb-4">
          {match.matched_skills.slice(0, 4).map((skill) => (
            <SkillBadge key={skill} name={skill} matched size="sm" />
          ))}
          {match.missing_skills.slice(0, 2).map((skill) => (
            <SkillBadge key={skill} name={skill} missing size="sm" />
          ))}
        </div>
      </div>

      {/* Footer Actions */}
      <div className="pt-3.5 border-t border-slate-800/90 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1">
          <button
            onClick={() => handleFeedback('thumbs_up')}
            className={`p-2 rounded-lg transition ${
              feedback === 'thumbs_up'
                ? 'bg-emerald-500/20 text-emerald-400'
                : 'text-slate-400 hover:text-emerald-400 hover:bg-slate-800'
            }`}
            title="Good recommendation"
          >
            <ThumbsUp className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => handleFeedback('thumbs_down')}
            className={`p-2 rounded-lg transition ${
              feedback === 'thumbs_down'
                ? 'bg-rose-500/20 text-rose-400'
                : 'text-slate-400 hover:text-rose-400 hover:bg-slate-800'
            }`}
            title="Poor match / wrong fit"
          >
            <ThumbsDown className="w-3.5 h-3.5" />
          </button>

          <button
            onClick={() => onSaveToKanban(job.id)}
            className="p-2 rounded-lg text-slate-400 hover:text-brand-400 hover:bg-slate-800 transition"
            title="Save to Kanban Tracker"
          >
            <Bookmark className="w-4 h-4" />
          </button>
          <button
            onClick={() => onOpenAIStudio(job.id, 'tailor')}
            className="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 text-brand-300 border border-slate-700 hover:bg-slate-700 transition flex items-center gap-1"
          >
            <Zap className="w-3.5 h-3.5 text-brand-400" />
            Tailor
          </button>
        </div>

        <div className="flex items-center gap-1.5 ml-auto">
          <button
            onClick={() => onSelect(match)}
            className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 text-slate-200 hover:bg-slate-700 transition flex items-center gap-1"
          >
            Details
            <ChevronRight className="w-3.5 h-3.5" />
          </button>

          {onApplyAndTrack ? (
            <button
              onClick={() => onApplyAndTrack(job)}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition flex items-center gap-1.5 shadow-sm ${
                isApplied
                  ? 'bg-emerald-600/20 text-emerald-300 border border-emerald-500/40 hover:bg-emerald-600/30'
                  : 'bg-brand-600 hover:bg-brand-500 text-white'
              }`}
              title="Open job and track in Kanban"
            >
              {isApplied ? '✓ Applied' : 'Apply'}
              <ExternalLink className="w-3.5 h-3.5" />
            </button>
          ) : (
            <a
              href={job.job_url}
              target="_blank"
              rel="noopener noreferrer"
              className="p-2 rounded-lg text-slate-300 hover:text-white hover:bg-slate-800 transition"
              title={`View on ${portal.label}`}
            >
              <ExternalLink className="w-4 h-4" />
            </a>
          )}
        </div>
      </div>
    </div>
  );
};
