import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowUpRight,
  Briefcase,
  CheckCircle,
  FileCheck,
  Kanban,
  Radar,
  RefreshCw,
  TrendingUp,
} from 'lucide-react';
import { api } from '../api/client';
import { BrandLogo } from '../components/common/BrandLogo';
import { MatchCard } from '../components/matches/MatchCard';
import { MatchDetailModal } from '../components/matches/MatchDetailModal';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { ApplicationStats, Job, JobMatch } from '../types';
import { CacheService } from '../utils/cache';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { user, openAuthModal } = useAuth();
  const { showToast } = useToast();
  const cachedMatches = CacheService.get<JobMatch[]>('dashboard_matches') || [];
  const cachedStats = CacheService.get<ApplicationStats>('dashboard_stats');

  const [matches, setMatches] = useState<JobMatch[]>(cachedMatches);
  const [stats, setStats] = useState<ApplicationStats | null>(cachedStats);
  const [isLoading, setIsLoading] = useState(!cachedMatches.length && !cachedStats);
  const [isRecalculating, setIsRecalculating] = useState(false);
  const [selectedMatch, setSelectedMatch] = useState<JobMatch | null>(null);
  const [appliedJobIds, setAppliedJobIds] = useState<Set<string>>(new Set());

  const loadData = async (silent: boolean = false) => {
    if (!silent) setIsLoading(true);
    try {
      const [matchesRes, statsRes] = await Promise.all([
        api.getMatches({ size: 8 }),
        api.getApplicationStats(),
      ]);
      const fetchedMatches = matchesRes.items || [];
      setMatches(fetchedMatches);
      setStats(statsRes);
      CacheService.set('dashboard_matches', fetchedMatches, 300000);
      CacheService.set('dashboard_stats', statsRes, 300000);
    } catch (err) {
      console.warn('Failed to load dashboard data:', err);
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
    loadData(cachedMatches.length > 0);
  }, []);

  const handleRecalculate = async () => {
    if (!user) {
      openAuthModal();
      return;
    }
    setIsRecalculating(true);
    try {
      const res = await api.recalculateMatches();
      await loadData();
      showToast(`Compatibility recalculated across ${res.evaluated_jobs} active jobs (${res.matches_found} matches).`);
    } catch (err: any) {
      showToast(err.message || 'Could not recalculate matches', 'error');
    } finally {
      setIsRecalculating(false);
    }
  };

  const handleApplyAndTrack = async (job: Job) => {
    if (!user) {
      openAuthModal();
      showToast('Please sign in first to apply and track opportunities.', 'info');
      return;
    }

    window.open(job.job_url, '_blank', 'noopener,noreferrer');

    try {
      await api.createApplication({
        job_id: job.id,
        status: 'applied',
        notes: `Applied from Dashboard (${new Date().toLocaleDateString()})`,
      });
      setAppliedJobIds((prev) => new Set(prev).add(job.id));
      const statsRes = await api.getApplicationStats();
      setStats(statsRes);
      showToast(`Applied! "${job.title}" at ${job.company} added to Kanban under Applied.`);
    } catch (err: any) {
      showToast(err.message || 'Application tracker updated', 'info');
    }
  };

  const handleSaveToKanban = async (jobId: string) => {
    if (!user) {
      openAuthModal();
      return;
    }
    try {
      await api.createApplication({ job_id: jobId, status: 'saved' });
      const statsRes = await api.getApplicationStats();
      setStats(statsRes);
      showToast('Saved opportunity to your Kanban Tracker.');
    } catch (e: any) {
      showToast(e.message || 'Already in Application Tracker', 'info');
    }
  };

  const handleOpenAIStudio = (jobId: string, initialTab: string) => {
    navigate(`/ai-studio?jobId=${jobId}&tab=${initialTab}`);
  };

  return (
    <div className="space-y-8 w-full animate-in fade-in duration-200">
      {/* Executive Command Header */}
      <div className="glass-panel rounded-2xl p-6 sm:p-8 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div className="max-w-3xl space-y-2.5">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-800/80 text-slate-200 border border-slate-700/80 text-xs font-medium">
            <span className="w-2 h-2 rounded-full bg-emerald-400" />
            Live Multi-Portal Career Engine
          </div>
          <h1 className="text-2xl sm:text-3xl xl:text-4xl font-bold text-slate-50 tracking-tight leading-tight">
            {user ? `Welcome back, ${user.full_name?.split(' ')[0] || 'Candidate'}` : 'Discover Active Tech Opportunities Worldwide'}
          </h1>
          <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
            Real-time job indexing across Indian tech hubs and global portals, scored against your verified skills, preferred locations, and compensation floor.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <button
            onClick={() => navigate('/radar')}
            className="px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-500 text-white text-sm font-semibold transition flex items-center gap-2 shadow-sm"
          >
            <Radar className="w-4 h-4" />
            Open Job Radar
            <ArrowUpRight className="w-4 h-4" />
          </button>
          <button
            onClick={handleRecalculate}
            disabled={isRecalculating}
            className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-semibold border border-slate-700 transition flex items-center gap-2"
          >
            <RefreshCw className={`w-4 h-4 ${isRecalculating ? 'animate-spin' : ''}`} />
            Recalculate Feed
          </button>
        </div>
      </div>

      {/* Overview KPI Cards */}
      <div className="grid grid-cols-1 xs:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-5">
        <div className="glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">High Matches</span>
            <div className="p-2 rounded-xl bg-brand-500/10 text-brand-400 border border-brand-500/20">
              <TrendingUp className="w-4 h-4" />
            </div>
          </div>
          <p className="text-3xl font-extrabold text-white mt-3 tabular-nums">
            {matches.filter((m) => m.overall_score >= 80).length}
          </p>
          <span className="text-xs text-emerald-400 font-medium mt-1 block">80%+ Compatibility Score</span>
        </div>

        <div
          onClick={() => navigate('/applications')}
          className="glass-card rounded-2xl p-5 cursor-pointer"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Tracked in Kanban</span>
            <div className="p-2 rounded-xl bg-teal-500/10 text-teal-400 border border-teal-500/20">
              <Kanban className="w-4 h-4" />
            </div>
          </div>
          <p className="text-3xl font-extrabold text-white mt-3 tabular-nums">
            {stats?.total_applications || 0}
          </p>
          <span className="text-xs text-slate-400 mt-1 block">
            {stats?.applied || 0} Applied • {stats?.saved || 0} Saved
          </span>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">In Interview</span>
            <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <CheckCircle className="w-4 h-4" />
            </div>
          </div>
          <p className="text-3xl font-extrabold text-white mt-3 tabular-nums">
            {stats?.interview || 0}
          </p>
          <span className="text-xs text-emerald-400 font-medium mt-1 block">
            {stats?.conversion_rate_pct || 0}% Conversion Rate
          </span>
        </div>

        <div
          onClick={() => navigate('/ai-studio?tab=ats')}
          className="glass-card rounded-2xl p-5 cursor-pointer"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">AI Studio Ready</span>
            <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
              <FileCheck className="w-4 h-4" />
            </div>
          </div>
          <p className="text-3xl font-extrabold text-white mt-3 tabular-nums">5 Agents</p>
          <span className="text-xs text-amber-400 font-medium mt-1 block">ATS, Tailor, Cover Letter, CTC</span>
        </div>
      </div>

      {/* Top Matched Opportunities Grid */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 className="text-xl font-bold text-slate-50 flex items-center gap-2">
              <Briefcase className="w-5 h-5 text-brand-400" />
              Top Recommended Opportunities
            </h2>
            <p className="text-sm text-slate-400">
              Ranked dynamically by your skills, seniority, and preferred locations
            </p>
          </div>
          <button
            onClick={() => navigate('/matches')}
            className="self-start sm:self-auto text-sm font-semibold text-brand-400 hover:text-brand-300 transition flex items-center gap-1"
          >
            View all matches ({matches.length})
            <ArrowUpRight className="w-4 h-4" />
          </button>
        </div>

        {isLoading ? (
          <div className="text-center py-16 text-slate-300 text-sm">Evaluating matches...</div>
        ) : matches.length === 0 ? (
          <div className="text-center py-16 glass-panel rounded-2xl p-8 text-slate-300">
            <BrandLogo className="w-10 h-10 mx-auto mb-3 opacity-85" />
            <p className="text-base font-bold text-white">No active job matches found yet</p>
            <p className="text-sm text-slate-400 mt-1 max-w-md mx-auto">
              Update your target locations and skills in Profile, or browse all indexed positions in the Job Radar.
            </p>
            <div className="flex flex-wrap justify-center gap-3 mt-5">
              <button
                onClick={() => navigate('/radar')}
                className="px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-500 text-white text-sm font-semibold transition"
              >
                Browse Job Radar
              </button>
              <button
                onClick={() => navigate('/profile')}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-semibold border border-slate-700 transition"
              >
                Configure Profile
              </button>
            </div>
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
      </div>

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
