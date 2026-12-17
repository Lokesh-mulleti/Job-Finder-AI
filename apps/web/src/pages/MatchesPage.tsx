import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Filter, RefreshCw, SlidersHorizontal, Sparkles } from 'lucide-react';
import { api } from '../api/client';
import { MatchCard } from '../components/matches/MatchCard';
import { MatchDetailModal } from '../components/matches/MatchDetailModal';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { Job, JobMatch } from '../types';
import { CacheService } from '../utils/cache';

export const MatchesPage: React.FC = () => {
  const navigate = useNavigate();
  const { user, openAuthModal } = useAuth();
  const { showToast } = useToast();
  const cachedMatches = CacheService.get<JobMatch[]>('feed_matches') || [];

  const [matches, setMatches] = useState<JobMatch[]>(cachedMatches);
  const [isLoading, setIsLoading] = useState(!cachedMatches.length);
  const [minScore, setMinScore] = useState<number>(65);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [selectedMatch, setSelectedMatch] = useState<JobMatch | null>(null);
  const [appliedJobIds, setAppliedJobIds] = useState<Set<string>>(new Set());

  const fetchMatches = async (silent: boolean = false) => {
    if (!silent) setIsLoading(true);
    try {
      const res = await api.getMatches({
        min_score: minScore > 0 ? minScore : undefined,
        status: statusFilter !== 'all' ? statusFilter : undefined,
        size: 60,
      });
      const items = res.items || [];
      setMatches(items);
      CacheService.set('feed_matches', items, 300000);
    } catch {
      if (!matches.length) {
        setMatches([]);
      }
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    const loadApplications = async () => {
      if (!user) {
        setAppliedJobIds(new Set());
        return;
      }
      try {
        const res = await api.getApplications();
        if (res && res.items) {
          const ids = new Set<string>();
          res.items.forEach((app) => {
            if (app.status === 'applied') {
              ids.add(app.job_id);
            }
          });
          setAppliedJobIds(ids);
        }
      } catch {
        // Guest
      }
    };
    loadApplications();
  }, [user]);

  useEffect(() => {
    fetchMatches(cachedMatches.length > 0);
  }, [minScore, statusFilter]);

  const handleApplyAndTrack = async (job: Job) => {
    if (!user) {
      openAuthModal();
      showToast('Please sign in first to apply and track applications.', 'info');
      return;
    }

    window.open(job.job_url, '_blank', 'noopener,noreferrer');

    try {
      await api.createApplication({
        job_id: job.id,
        status: 'applied',
        notes: `Applied from Match Feed (${new Date().toLocaleDateString()})`,
      });
      setAppliedJobIds((prev) => new Set(prev).add(job.id));
      showToast(`Applied! "${job.title}" at ${job.company} added to Kanban under Applied.`);
    } catch (e: any) {
      showToast(e.message || 'Application updated in Kanban tracker', 'info');
    }
  };

  const handleSaveToKanban = async (jobId: string) => {
    if (!user) {
      openAuthModal();
      return;
    }
    try {
      await api.createApplication({ job_id: jobId, status: 'saved' });
      showToast('Job successfully saved to your Kanban Tracker.');
    } catch (e: any) {
      showToast(e.message || 'Already in Application Tracker', 'info');
    }
  };

  const handleOpenAIStudio = (jobId: string, initialTab: string) => {
    navigate(`/ai-studio?jobId=${jobId}&tab=${initialTab}`);
  };

  return (
    <div className="space-y-6 w-full animate-in fade-in duration-200">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-50 tracking-tight flex items-center gap-2.5">
            <Sparkles className="w-6 h-6 text-brand-400 shrink-0" />
            Compatibility Match Feed
          </h1>
          <p className="text-sm text-slate-300 mt-1">
            Personalized role rankings based on your verified skills, experience level, and preferred locations
          </p>
        </div>

        <button
          onClick={() => fetchMatches(false)}
          className="self-start sm:self-auto px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-bold transition flex items-center gap-2 border border-slate-700 shrink-0"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh Feed
        </button>
      </div>

      {/* Filter Bar */}
      <div className="glass-panel p-4 sm:p-5 rounded-2xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center gap-4 sm:gap-6">
          <div className="flex items-center gap-3">
            <SlidersHorizontal className="w-4 h-4 text-brand-400 shrink-0" />
            <span className="text-xs sm:text-sm font-bold text-slate-200 whitespace-nowrap">Min Score:</span>
            <input
              type="range"
              min="0"
              max="95"
              step="5"
              value={minScore}
              onChange={(e) => setMinScore(Number(e.target.value))}
              className="w-full sm:w-36 accent-brand-500 cursor-pointer"
            />
            <span className="text-sm font-bold text-brand-400 w-10 tabular-nums">{minScore}%</span>
          </div>

          <div className="flex items-center gap-2.5">
            <Filter className="w-4 h-4 text-brand-400 shrink-0" />
            <span className="text-xs sm:text-sm font-bold text-slate-200">Status:</span>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="bg-[#121418] text-sm text-slate-200 font-semibold rounded-xl px-3 py-2 border border-slate-700 focus:outline-none focus:border-brand-500"
            >
              <option value="all">All Statuses</option>
              <option value="unseen">Unseen</option>
              <option value="saved">Saved</option>
              <option value="dismissed">Dismissed</option>
            </select>
          </div>
        </div>

        <span className="text-sm text-slate-300 font-medium">
          Showing <strong className="text-white tabular-nums">{matches.length}</strong> matching roles
        </span>
      </div>

      {/* Match Grid */}
      {isLoading ? (
        <div className="text-center py-20 text-slate-300 text-sm">Evaluating match feed...</div>
      ) : matches.length === 0 ? (
        <div className="text-center py-20 glass-panel rounded-2xl p-8 text-slate-300">
          <p className="text-lg font-bold text-white">No matching jobs meet current score filters</p>
          <p className="text-sm text-slate-400 mt-1">Lower the minimum score slider or expand your skills profile to discover more matches.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-5">
          {matches.map((match) => (
            <MatchCard
              key={match.id}
              match={match}
              onSelect={(m) => setSelectedMatch(m)}
              onSaveToKanban={handleSaveToKanban}
              onApplyAndTrack={handleApplyAndTrack}
              isApplied={appliedJobIds.has(match.job.id)}
              onOpenAIStudio={handleOpenAIStudio}
            />
          ))}
        </div>
      )}

      {/* Detail Modal */}
      <MatchDetailModal
        match={selectedMatch}
        isOpen={!!selectedMatch}
        onClose={() => setSelectedMatch(null)}
        onOpenAIStudio={handleOpenAIStudio}
        onSaveToKanban={handleSaveToKanban}
        onApplyAndTrack={handleApplyAndTrack}
        isApplied={selectedMatch ? appliedJobIds.has(selectedMatch.job.id) : false}
      />
    </div>
  );
};
