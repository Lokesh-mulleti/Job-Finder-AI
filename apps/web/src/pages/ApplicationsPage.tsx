import React, { useEffect, useState } from 'react';
import {
  ExternalLink,
  Kanban,
  MapPin,
  Trash2,
} from 'lucide-react';
import { api } from '../api/client';
import { useToast } from '../context/ToastContext';
import { Application, ApplicationStats } from '../types';

const STAGES: Array<{ key: Application['status']; label: string; color: string; badge: string }> = [
  { key: 'saved', label: 'Saved', color: 'border-slate-800 bg-[#14161a]', badge: 'bg-slate-800 text-slate-200 border border-slate-700' },
  { key: 'preparing', label: 'Preparing', color: 'border-brand-500/25 bg-brand-950/20', badge: 'bg-brand-500/15 text-brand-300 border border-brand-500/30' },
  { key: 'applied', label: 'Applied', color: 'border-emerald-500/25 bg-emerald-950/15', badge: 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' },
  { key: 'interview', label: 'Interviewing', color: 'border-teal-500/25 bg-teal-950/15', badge: 'bg-teal-500/20 text-teal-300 border border-teal-500/30' },
  { key: 'offer', label: 'Offer Received', color: 'border-amber-500/25 bg-amber-950/15', badge: 'bg-amber-500/20 text-amber-300 border border-amber-500/30' },
  { key: 'rejected', label: 'Archived', color: 'border-slate-800 bg-[#121418]', badge: 'bg-slate-800 text-slate-400 border border-slate-700' },
];

export const ApplicationsPage: React.FC = () => {
  const { showToast } = useToast();
  const [applications, setApplications] = useState<Application[]>([]);
  const [stats, setStats] = useState<ApplicationStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [mobileStageFilter, setMobileStageFilter] = useState<Application['status'] | 'all'>('all');

  const fetchApplications = async () => {
    setIsLoading(true);
    try {
      const [listRes, statsRes] = await Promise.all([
        api.getApplications(),
        api.getApplicationStats(),
      ]);
      setApplications(listRes.items || []);
      setStats(statsRes);
    } catch (err) {
      console.warn('Failed to fetch applications:', err);
      setApplications([]);
      setStats({
        total_applications: 0,
        saved: 0,
        preparing: 0,
        applied: 0,
        interview: 0,
        offer: 0,
        rejected: 0,
        withdrawn: 0,
        conversion_rate_pct: 0,
      });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchApplications();
  }, []);

  const handleMoveStage = async (appId: string, nextStatus: Application['status']) => {
    try {
      await api.updateApplication(appId, { status: nextStatus });
      setApplications((prev) =>
        prev.map((a) => (a.id === appId ? { ...a, status: nextStatus } : a))
      );
      const statsRes = await api.getApplicationStats();
      setStats(statsRes);
      const stageLabel = STAGES.find((s) => s.key === nextStatus)?.label || nextStatus;
      showToast(`Moved application to ${stageLabel}.`);
    } catch (e: any) {
      showToast(e.message || 'Failed to update stage', 'error');
    }
  };

  const handleDeleteApp = async (appId: string) => {
    if (!confirm('Remove application from tracker?')) return;
    try {
      await api.deleteApplication(appId);
      setApplications((prev) => prev.filter((a) => a.id !== appId));
      const statsRes = await api.getApplicationStats();
      setStats(statsRes);
      showToast('Removed application from Kanban tracker.');
    } catch (e: any) {
      showToast(e.message || 'Failed to delete application', 'error');
    }
  };

  const visibleStages =
    mobileStageFilter === 'all' ? STAGES : STAGES.filter((s) => s.key === mobileStageFilter);

  return (
    <div className="space-y-6 w-full animate-in fade-in duration-200">
      {/* Header & Stats Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-50 tracking-tight flex items-center gap-2.5">
            <Kanban className="w-6 h-6 text-brand-400 shrink-0" />
            Application Kanban Tracker
          </h1>
          <p className="text-sm text-slate-300 mt-1">
            Full pipeline tracking from discovery to applied, interviews, and offers
          </p>
        </div>

        {stats && (
          <div className="flex items-center gap-5 glass-panel px-5 py-3 rounded-2xl self-start md:self-auto">
            <div>
              <span className="text-[11px] uppercase font-bold text-slate-400 block">Interview Rate</span>
              <span className="text-lg font-extrabold text-emerald-400 tabular-nums">
                {stats.conversion_rate_pct}%
              </span>
            </div>
            <div className="h-8 w-px bg-slate-800" />
            <div>
              <span className="text-[11px] uppercase font-bold text-slate-400 block">Applied</span>
              <span className="text-lg font-extrabold text-brand-400 tabular-nums">
                {stats.applied}
              </span>
            </div>
            <div className="h-8 w-px bg-slate-800" />
            <div>
              <span className="text-[11px] uppercase font-bold text-slate-400 block">Total Active</span>
              <span className="text-lg font-extrabold text-white tabular-nums">
                {stats.total_applications}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Stage Filter Chips (Helpful on Mobile & Tablet) */}
      <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-1 xl:hidden">
        <button
          onClick={() => setMobileStageFilter('all')}
          className={`px-3 py-1.5 rounded-xl text-xs font-bold shrink-0 transition ${
            mobileStageFilter === 'all'
              ? 'bg-brand-600 text-white'
              : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
          }`}
        >
          All Stages ({applications.length})
        </button>
        {STAGES.map((stage) => {
          const count = applications.filter((a) => a.status === stage.key).length;
          return (
            <button
              key={stage.key}
              onClick={() => setMobileStageFilter(stage.key)}
              className={`px-3 py-1.5 rounded-xl text-xs font-bold shrink-0 transition ${
                mobileStageFilter === stage.key
                  ? 'bg-brand-600 text-white'
                  : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {stage.label} ({count})
            </button>
          );
        })}
      </div>

      {/* Full-Scale Responsive Kanban Columns */}
      {isLoading ? (
        <div className="text-center py-20 text-slate-300 text-sm">Loading applications pipeline...</div>
      ) : (
        <div
          className={
            mobileStageFilter === 'all'
              ? 'flex 2xl:grid 2xl:grid-cols-6 gap-4 overflow-x-auto 2xl:overflow-visible snap-x snap-mandatory pb-4'
              : 'grid grid-cols-1 gap-4 pb-4'
          }
        >
          {visibleStages.map((stage) => {
            const columnApps = applications.filter((a) => a.status === stage.key);
            return (
              <div
                key={stage.key}
                className={`rounded-2xl p-4 border flex flex-col min-h-[500px] snap-start ${
                  mobileStageFilter === 'all'
                    ? 'w-[84vw] xs:w-[300px] sm:w-[290px] 2xl:w-auto shrink-0 2xl:shrink'
                    : 'w-full'
                } ${stage.color}`}
              >
                {/* Column Header */}
                <div className="flex items-center justify-between pb-3 mb-3 border-b border-slate-800/90">
                  <span className="text-sm font-bold text-white">{stage.label}</span>
                  <span className={`px-2.5 py-0.5 text-xs font-bold rounded-full tabular-nums ${stage.badge}`}>
                    {columnApps.length}
                  </span>
                </div>

                {/* Cards Container */}
                <div className="flex-1 space-y-3">
                  {columnApps.length === 0 ? (
                    <div className="h-28 rounded-xl border border-dashed border-slate-800 flex items-center justify-center text-xs text-slate-500">
                      No roles in {stage.label}
                    </div>
                  ) : (
                    columnApps.map((app) => (
                      <div
                        key={app.id}
                        className="p-4 rounded-xl bg-[#191b20] border border-slate-800 shadow-sm hover:border-slate-700 transition flex flex-col justify-between space-y-3 group"
                      >
                        <div>
                          <h4 className="text-sm font-bold text-slate-50 line-clamp-2 leading-snug">
                            {app.job.title}
                          </h4>
                          <p className="text-xs font-semibold text-brand-400 mt-1">
                            {app.job.company}
                          </p>

                          {app.job.location && (
                            <span className="text-xs text-slate-400 flex items-center gap-1 mt-1.5">
                              <MapPin className="w-3.5 h-3.5 shrink-0" />
                              <span className="truncate">{app.job.location}</span>
                            </span>
                          )}

                          {app.notes && (
                            <p className="text-xs text-slate-300 bg-[#121418] p-2.5 rounded-lg mt-2.5 border border-slate-800 line-clamp-2 leading-relaxed">
                              {app.notes}
                            </p>
                          )}
                        </div>

                        <div className="pt-2.5 border-t border-slate-800/90 flex items-center justify-between gap-2">
                          <select
                            value={app.status}
                            onChange={(e) => handleMoveStage(app.id, e.target.value as any)}
                            className="bg-[#121418] text-xs font-semibold text-slate-200 rounded-lg px-2 py-1 border border-slate-700 focus:outline-none focus:border-brand-500"
                          >
                            {STAGES.map((s) => (
                              <option key={s.key} value={s.key}>
                                → {s.label}
                              </option>
                            ))}
                          </select>

                          <div className="flex items-center gap-1">
                            <a
                              href={app.application_url || app.job.job_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
                              title="Open Application Link"
                            >
                              <ExternalLink className="w-3.5 h-3.5" />
                            </a>
                            <button
                              onClick={() => handleDeleteApp(app.id)}
                              className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-slate-800 transition"
                              title="Delete"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
