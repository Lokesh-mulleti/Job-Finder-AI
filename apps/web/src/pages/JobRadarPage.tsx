import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Briefcase,
  Building2,
  CheckCircle2,
  ExternalLink,
  Globe,
  MapPin,
  Radar,
  RefreshCw,
  Search,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  X,
  Zap,
} from 'lucide-react';
import { api } from '../api/client';
import { SkillBadge } from '../components/common/SkillBadge';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { Job } from '../types';
import { CacheService } from '../utils/cache';
import { formatSalaryRange, getPortalBadgeInfo } from '../utils/format';

export const JobRadarPage: React.FC = () => {
  const navigate = useNavigate();
  const { user, openAuthModal } = useAuth();
  const { showToast } = useToast();
  const cachedJobs = CacheService.get<Job[]>('radar_jobs') || [];

  const [allJobs, setAllJobs] = useState<Job[]>(cachedJobs);
  const [query, setQuery] = useState('');
  const [selectedPortal, setSelectedPortal] = useState<string>('all');
  const [workplaceMode, setWorkplaceMode] = useState<string>('all');
  const [expLevel, setExpLevel] = useState<string>('all');
  const [empType, setEmpType] = useState<string>('all');
  const [skillSearch, setSkillSearch] = useState<string>('');
  const [selectedSkill, setSelectedSkill] = useState<string>('all');

  // Worldwide Location Search & Selection
  const [locationInput, setLocationInput] = useState<string>('');
  const [selectedLocation, setSelectedLocation] = useState<string>('all');

  // Currency & Salary Settings
  const [salaryCurrency, setSalaryCurrency] = useState<'USD' | 'INR' | 'EUR' | 'GBP'>('INR');
  const [minSalaryVal, setMinSalaryVal] = useState<string>('');
  const [sortBy, setSortBy] = useState<'default' | 'salary_high' | 'newest'>('default');

  const [showFilters, setShowFilters] = useState<boolean>(true);
  const [isLoading, setIsLoading] = useState(!cachedJobs.length);
  const [isSyncing, setIsSyncing] = useState(false);
  const [isCleaning, setIsCleaning] = useState(false);
  const [selectedJobModal, setSelectedJobModal] = useState<Job | null>(null);
  const [appliedJobIds, setAppliedJobIds] = useState<Set<string>>(new Set());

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
        // Guest or network issue
      }
    };
    loadApplications();
  }, [user]);

  const fetchJobs = async (silent: boolean = false) => {
    if (!silent) setIsLoading(true);
    try {
      const res = await api.getJobs({
        query: query.trim() || undefined,
        size: 300,
      });
      const items = res.items || [];
      setAllJobs(items);
      CacheService.set('radar_jobs', items, 300000);
    } catch {
      if (!allJobs.length) {
        setAllJobs([]);
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleSyncLivePortals = async () => {
    setIsSyncing(true);
    showToast('Synchronizing active listings from Internshala, Naukri, Instahyre, Greenhouse, Lever & RemoteOK...', 'info');
    try {
      const res = await api.syncLivePortals();
      const expiredNote = res.expired_deleted ? ` and purged ${res.expired_deleted} stale (>30d) listings` : '';
      showToast(`Synchronized ${res.total_fetched} live opportunities (${res.inserted} newly indexed${expiredNote}).`);
      await fetchJobs(true);
    } catch (e: any) {
      showToast(e.message || 'Failed to sync portal feeds', 'error');
    } finally {
      setIsSyncing(false);
    }
  };

  const handleCleanupExpired = async () => {
    if (!confirm('Permanently delete all job postings discovered over 30 days ago (1 month)?')) return;
    setIsCleaning(true);
    try {
      const res = await api.cleanupExpiredJobs(30);
      showToast(`Deleted ${res.deleted_jobs} expired job postings older than 30 days.`);
      await fetchJobs(true);
    } catch (e: any) {
      showToast(e.message || 'Cleanup failed', 'error');
    } finally {
      setIsCleaning(false);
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
        notes: `Applied on ${getPortalBadgeInfo(job.source).label} (${new Date().toLocaleDateString()})`,
      });
      setAppliedJobIds((prev) => new Set(prev).add(job.id));
      showToast(`Applied! "${job.title}" at ${job.company} tracked in Kanban under Applied.`);
    } catch (err: any) {
      showToast(err.message || 'Application updated', 'info');
    }
  };

  const handleMarkApplied = async (job: Job) => {
    if (!user) {
      openAuthModal();
      showToast('Please sign in first to manage your Kanban applications.', 'info');
      return;
    }

    try {
      await api.createApplication({
        job_id: job.id,
        status: 'applied',
        notes: `Marked as applied manually (${new Date().toLocaleDateString()})`,
      });
      setAppliedJobIds((prev) => new Set(prev).add(job.id));
      showToast(`Tracked! "${job.title}" at ${job.company} added to Kanban under Applied.`);
    } catch (err: any) {
      showToast(err.message || 'Application updated', 'info');
    }
  };

  useEffect(() => {
    fetchJobs(false);
  }, []);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchJobs(false);
  };

  const availableSkills = useMemo(() => {
    const skillSet = new Set<string>();
    allJobs.forEach((j) => {
      if (j && j.skills && Array.isArray(j.skills)) {
        j.skills.forEach((s) => {
          if (s && typeof s === 'string' && s.trim()) skillSet.add(s.trim());
        });
      }
    });
    return Array.from(skillSet).sort();
  }, [allJobs]);

  const availableLocations = useMemo(() => {
    const locSet = new Set<string>();
    allJobs.forEach((j) => {
      if (j && j.location && typeof j.location === 'string' && j.location.trim()) {
        locSet.add(j.location.trim());
      }
    });
    return Array.from(locSet).sort();
  }, [allJobs]);

  const filteredSkillOptions = useMemo(() => {
    if (!skillSearch.trim()) return availableSkills.slice(0, 18);
    return availableSkills.filter((s) => s.toLowerCase().includes(skillSearch.toLowerCase())).slice(0, 25);
  }, [availableSkills, skillSearch]);

  const isLocationMatch = (jobLocation: string, targetLocation: string): boolean => {
    if (!targetLocation || targetLocation === 'all') return true;
    const jLoc = (jobLocation || '').toLowerCase().trim();
    const tLoc = targetLocation.toLowerCase().trim();

    if (tLoc === 'remote') {
      return jLoc.includes('remote') || jLoc.includes('anywhere') || jLoc.includes('work from home');
    }

    if (tLoc === 'india' || tLoc === 'all india') {
      const indianKeywords = [
        'india', 'bangalore', 'bengaluru', 'hyderabad', 'pune', 'mumbai', 'delhi',
        'gurgaon', 'gurugram', 'noida', 'ncr', 'chennai', 'kolkata', 'ahmedabad',
        'jaipur', 'kochi', 'coimbatore', 'chandigarh', 'indore', 'bhubaneswar',
        'karnataka', 'maharashtra', 'telangana', 'tamil nadu', 'kerala', 'gujarat'
      ];
      return indianKeywords.some((k) => jLoc.includes(k));
    }

    const aliases: Record<string, string[]> = {
      'bangalore': ['bangalore', 'bengaluru'],
      'bengaluru': ['bangalore', 'bengaluru'],
      'gurgaon': ['gurgaon', 'gurugram', 'delhi ncr', 'ncr'],
      'gurugram': ['gurgaon', 'gurugram', 'delhi ncr', 'ncr'],
      'delhi': ['delhi', 'new delhi', 'delhi ncr', 'ncr'],
      'delhi ncr': ['delhi', 'new delhi', 'gurgaon', 'gurugram', 'noida', 'delhi ncr', 'ncr'],
      'mumbai': ['mumbai', 'navi mumbai', 'bombay'],
      'kolkata': ['kolkata', 'calcutta'],
      'chennai': ['chennai', 'madras'],
    };

    for (const [key, aliasList] of Object.entries(aliases)) {
      if (tLoc.includes(key)) {
        if (aliasList.some((al) => jLoc.includes(al))) return true;
      }
    }

    const tokens = tLoc.split(/[\s,/-]+/).filter((t) => t.length > 2);
    if (tokens.length > 0 && tokens.some((token) => jLoc.includes(token))) {
      return true;
    }

    return jLoc.includes(tLoc);
  };

  const filteredJobs = useMemo(() => {
    const salaryFilterNumeric = minSalaryVal && !isNaN(Number(minSalaryVal))
      ? (salaryCurrency === 'INR' ? Number(minSalaryVal) * 100000 : Number(minSalaryVal) * 1000)
      : 0;

    return allJobs
      .filter((job) => {
        if (!job) return false;

        if (query.trim()) {
          const q = query.toLowerCase();
          const matchTitle = (job.title || '').toLowerCase().includes(q);
          const matchCompany = (job.company || '').toLowerCase().includes(q);
          const matchDesc = (job.description || '').toLowerCase().includes(q);
          const matchSkills = Array.isArray(job.skills) && job.skills.some((s) => s && typeof s === 'string' && s.toLowerCase().includes(q));
          if (!matchTitle && !matchCompany && !matchDesc && !matchSkills) return false;
        }

        if (selectedPortal !== 'all') {
          if ((job.source || '').toLowerCase() !== selectedPortal.toLowerCase()) return false;
        }

        if (workplaceMode === 'remote' && !job.is_remote) return false;
        if (workplaceMode === 'onsite' && job.is_remote) return false;
        if (workplaceMode === 'hybrid' && !job.location?.toLowerCase().includes('hybrid') && !job.is_remote) return false;

        if (expLevel !== 'all') {
          const lvl = (job.experience_level || '').toLowerCase();
          const title = (job.title || '').toLowerCase();
          if (expLevel === 'entry') {
            const isEntry = lvl.includes('entry') || lvl.includes('fresher') || lvl.includes('junior') || lvl.includes('trainee') || lvl.includes('associate') || title.includes('junior') || title.includes('associate') || title.includes('trainee') || title.includes('fresher');
            if (!isEntry) return false;
          } else if (expLevel === 'mid') {
            const isMid = lvl.includes('mid') || lvl.includes('2-') || lvl.includes('3-') || lvl.includes('4-') || title.includes('sde ii') || title.includes('sde 2') || title.includes('developer');
            if (!isMid && (lvl.includes('senior') || lvl.includes('staff') || lvl.includes('entry'))) return false;
          } else if (expLevel === 'senior') {
            const isSenior = lvl.includes('senior') || title.includes('senior') || title.includes('sr');
            if (!isSenior) return false;
          } else if (expLevel === 'staff') {
            const isStaff = lvl.includes('staff') || lvl.includes('principal') || lvl.includes('lead') || title.includes('staff') || title.includes('lead') || title.includes('principal') || title.includes('architect');
            if (!isStaff) return false;
          }
        }

        if (empType !== 'all') {
          const t = (job.employment_type || '').toLowerCase();
          if (empType === 'full-time' && !t.includes('full')) return false;
          if (empType === 'contract' && !t.includes('contract')) return false;
          if (empType === 'internship' && !t.includes('intern')) return false;
        }

        if (selectedSkill !== 'all') {
          const hasSkill = Array.isArray(job.skills) && job.skills.some((s) => s && typeof s === 'string' && s.toLowerCase() === selectedSkill.toLowerCase());
          if (!hasSkill && !(job.description || '').toLowerCase().includes(selectedSkill.toLowerCase())) return false;
        }

        const jobLoc = job.location || '';
        if (selectedLocation !== 'all') {
          if (!isLocationMatch(jobLoc, selectedLocation)) return false;
        }
        if (locationInput.trim()) {
          if (!isLocationMatch(jobLoc, locationInput.trim())) return false;
        }

        if (salaryFilterNumeric > 0) {
          const maxSal = job.salary_max || job.salary_min || 0;
          if (maxSal < salaryFilterNumeric) return false;
        }

        return true;
      })
      .sort((a, b) => {
        if (sortBy === 'salary_high') {
          const salA = a.salary_max || a.salary_min || 0;
          const salB = b.salary_max || b.salary_min || 0;
          return salB - salA;
        }
        if (sortBy === 'newest') {
          const dateA = a.posted_at ? new Date(a.posted_at).getTime() : 0;
          const dateB = b.posted_at ? new Date(b.posted_at).getTime() : 0;
          return dateB - dateA;
        }
        return 0;
      });
  }, [allJobs, query, selectedPortal, workplaceMode, expLevel, empType, selectedSkill, selectedLocation, locationInput, minSalaryVal, salaryCurrency, sortBy]);

  const presetSalaries = useMemo(() => {
    if (salaryCurrency === 'INR') {
      return [
        { label: 'Any CTC', val: '' },
        { label: '₹4 LPA+', val: '4' },
        { label: '₹8 LPA+', val: '8' },
        { label: '₹14 LPA+', val: '14' },
        { label: '₹22 LPA+', val: '22' },
        { label: '₹35 LPA+', val: '35' },
        { label: '₹50 LPA+', val: '50' },
      ];
    }
    const sym = salaryCurrency === 'EUR' ? '€' : salaryCurrency === 'GBP' ? '£' : '$';
    return [
      { label: 'Any Salary', val: '' },
      { label: `${sym}50k+`, val: '50' },
      { label: `${sym}80k+`, val: '80' },
      { label: `${sym}120k+`, val: '120' },
      { label: `${sym}160k+`, val: '160' },
      { label: `${sym}200k+`, val: '200' },
    ];
  }, [salaryCurrency]);

  const resetAllFilters = () => {
    setSelectedPortal('all');
    setWorkplaceMode('all');
    setExpLevel('all');
    setEmpType('all');
    setSelectedSkill('all');
    setSelectedLocation('all');
    setLocationInput('');
    setMinSalaryVal('');
    setQuery('');
  };

  const hasActiveFilters =
    selectedPortal !== 'all' ||
    workplaceMode !== 'all' ||
    expLevel !== 'all' ||
    selectedSkill !== 'all' ||
    selectedLocation !== 'all' ||
    Boolean(locationInput) ||
    Boolean(minSalaryVal) ||
    Boolean(query);

  return (
    <div className="space-y-6 w-full animate-in fade-in duration-200">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center gap-2.5">
            <Radar className="w-6 h-6 text-brand-400 shrink-0" />
            Global Tech Job Radar
          </h1>
          <p className="text-sm text-slate-300 mt-1">
            Active verified listings targeting <strong>India</strong> and <strong>global hubs</strong> across Internshala, Naukri, Instahyre, Greenhouse, Lever & RemoteOK
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 shrink-0">
          <button
            onClick={handleCleanupExpired}
            disabled={isCleaning}
            className="px-3.5 py-2.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-xs sm:text-sm font-semibold rounded-xl transition flex items-center gap-2"
            title="Delete jobs older than 30 days (1 month)"
          >
            <Trash2 className="w-4 h-4 text-rose-400" />
            <span>{isCleaning ? 'Cleaning...' : 'Clean >30d'}</span>
          </button>
          <button
            onClick={handleSyncLivePortals}
            disabled={isSyncing}
            className="px-4 py-2.5 bg-brand-600 hover:bg-brand-500 text-white text-xs sm:text-sm font-bold rounded-xl transition flex items-center gap-2 shadow-sm"
          >
            <RefreshCw className={`w-4 h-4 ${isSyncing ? 'animate-spin' : ''}`} />
            <span>{isSyncing ? 'Syncing Portals...' : 'Sync Live Portals'}</span>
          </button>
        </div>
      </div>

      {/* Master Search & Filter Bar */}
      <form onSubmit={handleSearchSubmit} className="glass-panel p-4 sm:p-5 rounded-2xl space-y-4">
        {/* Primary Search + Location + Filter Toggle */}
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <div className="relative md:col-span-6">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <input
              type="text"
              placeholder="Search title, company, or tech stack (e.g. SDE, Python, React)..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full h-11 bg-[#121418] border border-slate-700/80 rounded-xl pl-10 pr-24 text-sm text-slate-100 placeholder-slate-400 focus:outline-none focus:border-brand-500 transition"
            />
            {query && (
              <button
                type="button"
                onClick={() => {
                  setQuery('');
                  fetchJobs(false);
                }}
                className="absolute right-20 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white p-1"
              >
                <X className="w-4 h-4" />
              </button>
            )}
            <button
              type="submit"
              className="absolute right-1.5 top-1/2 -translate-y-1/2 px-3.5 py-1.5 bg-brand-600 hover:bg-brand-500 text-white text-xs font-bold rounded-lg transition"
            >
              Search
            </button>
          </div>

          <div className="relative md:col-span-4">
            <MapPin className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-brand-400" />
            <input
              type="text"
              placeholder="City or region (e.g. Pune, Bangalore, London)..."
              value={locationInput}
              onChange={(e) => {
                setLocationInput(e.target.value);
                if (e.target.value) setSelectedLocation('all');
              }}
              className="w-full h-11 bg-[#121418] border border-slate-700/80 rounded-xl pl-10 pr-8 text-sm text-slate-100 placeholder-slate-400 focus:outline-none focus:border-brand-500 transition"
            />
            {locationInput && (
              <button
                type="button"
                onClick={() => setLocationInput('')}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>

          <button
            type="button"
            onClick={() => setShowFilters((s) => !s)}
            className="md:col-span-2 h-11 px-4 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-xs sm:text-sm font-semibold transition flex items-center justify-center gap-2"
          >
            <SlidersHorizontal className="w-4 h-4 text-brand-400" />
            <span>{showFilters ? 'Hide Filters' : 'Show Filters'}</span>
          </button>
        </div>

        {showFilters && (
          <div className="space-y-4 pt-3 border-t border-slate-800/90">
            {/* Multi-Filters Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
              <div>
                <label className="text-[11px] font-bold text-slate-300 uppercase tracking-wider block mb-1.5">
                  Portal Source
                </label>
                <select
                  value={selectedPortal}
                  onChange={(e) => setSelectedPortal(e.target.value)}
                  className="w-full h-10 bg-[#121418] text-slate-200 font-semibold rounded-xl px-3 border border-slate-700 focus:outline-none focus:border-brand-500 text-xs sm:text-sm"
                >
                  <option value="all">All Portals ({allJobs.length})</option>
                  <option value="internshala">Internshala (India & Internships)</option>
                  <option value="greenhouse">Greenhouse Career Pages</option>
                  <option value="lever">Lever Career Pages (Meesho, Paytm, CRED...)</option>
                  <option value="ashby">Ashby Career Pages (OpenAI, Linear, Ramp...)</option>
                  <option value="remotive">Remotive</option>
                  <option value="weworkremotely">We Work Remotely</option>
                  <option value="remoteok">RemoteOK</option>
                  <option value="jobicy">Jobicy</option>
                  <option value="arbeitnow">Arbeitnow</option>
                  <option value="hackernews">Hacker News (YC Startups)</option>
                </select>
              </div>

              <div>
                <label className="text-[11px] font-bold text-slate-300 uppercase tracking-wider block mb-1.5">
                  Experience Level
                </label>
                <select
                  value={expLevel}
                  onChange={(e) => setExpLevel(e.target.value)}
                  className="w-full h-10 bg-[#121418] text-slate-200 font-semibold rounded-xl px-3 border border-slate-700 focus:outline-none focus:border-brand-500 text-xs sm:text-sm"
                >
                  <option value="all">All Levels</option>
                  <option value="entry">Entry / Fresher (0-2 yrs)</option>
                  <option value="mid">Mid-Level (2-5 yrs)</option>
                  <option value="senior">Senior (5+ yrs)</option>
                  <option value="staff">Staff / Principal (8+ yrs)</option>
                </select>
              </div>

              <div>
                <label className="text-[11px] font-bold text-slate-300 uppercase tracking-wider block mb-1.5">
                  Workplace Mode
                </label>
                <select
                  value={workplaceMode}
                  onChange={(e) => setWorkplaceMode(e.target.value)}
                  className="w-full h-10 bg-[#121418] text-slate-200 font-semibold rounded-xl px-3 border border-slate-700 focus:outline-none focus:border-brand-500 text-xs sm:text-sm"
                >
                  <option value="all">Any Workplace</option>
                  <option value="remote">Remote Only</option>
                  <option value="hybrid">Hybrid Allowed</option>
                  <option value="onsite">On-site Only</option>
                </select>
              </div>

              <div>
                <label className="text-[11px] font-bold text-slate-300 uppercase tracking-wider block mb-1.5 flex items-center justify-between">
                  <span>Min CTC</span>
                  <select
                    value={salaryCurrency}
                    onChange={(e) => {
                      setSalaryCurrency(e.target.value as any);
                      setMinSalaryVal('');
                    }}
                    className="bg-slate-800 text-[10px] text-amber-300 font-bold rounded px-1.5 py-0.5 border border-slate-700 focus:outline-none cursor-pointer"
                  >
                    <option value="INR">INR (₹ LPA)</option>
                    <option value="USD">USD ($)</option>
                    <option value="EUR">EUR (€)</option>
                    <option value="GBP">GBP (£)</option>
                  </select>
                </label>
                <input
                  type="number"
                  step={salaryCurrency === 'INR' ? '0.5' : '5'}
                  min="0"
                  placeholder={salaryCurrency === 'INR' ? 'e.g. 6, 12, 25' : 'e.g. 80, 120'}
                  value={minSalaryVal}
                  onChange={(e) => setMinSalaryVal(e.target.value)}
                  className="w-full h-10 bg-[#121418] text-slate-200 font-semibold rounded-xl px-3 border border-slate-700 focus:outline-none focus:border-brand-500 text-xs sm:text-sm"
                />
              </div>

              <div>
                <label className="text-[11px] font-bold text-slate-300 uppercase tracking-wider block mb-1.5 flex items-center gap-1">
                  <Globe className="w-3 h-3 text-brand-400" /> Location Hub
                </label>
                <select
                  value={selectedLocation}
                  onChange={(e) => {
                    setSelectedLocation(e.target.value);
                    setLocationInput('');
                  }}
                  className="w-full h-10 bg-[#121418] text-slate-200 font-semibold rounded-xl px-3 border border-slate-700 focus:outline-none focus:border-brand-500 text-xs sm:text-sm truncate"
                >
                  <option value="all">All Locations Worldwide</option>
                  <option value="remote">Remote Worldwide / Anywhere</option>
                  <optgroup label="India (All Tech Hubs & Regions)">
                    <option value="India">All India (Pan-India)</option>
                    <option value="Bangalore">Bangalore / Bengaluru</option>
                    <option value="Hyderabad">Hyderabad</option>
                    <option value="Pune">Pune</option>
                    <option value="Mumbai">Mumbai / Navi Mumbai</option>
                    <option value="Delhi">Delhi NCR (Gurgaon, Noida)</option>
                    <option value="Chennai">Chennai</option>
                    <option value="Kolkata">Kolkata</option>
                    <option value="Ahmedabad">Ahmedabad / Gandhinagar</option>
                    <option value="Jaipur">Jaipur</option>
                    <option value="Kochi">Kochi / Trivandrum</option>
                    <option value="Chandigarh">Chandigarh / Mohali</option>
                    <option value="Coimbatore">Coimbatore</option>
                    <option value="Indore">Indore</option>
                    <option value="Bhubaneswar">Bhubaneswar</option>
                  </optgroup>
                  <optgroup label="North America">
                    <option value="San Francisco">San Francisco, CA</option>
                    <option value="New York">New York, NY</option>
                    <option value="Seattle">Seattle, WA</option>
                    <option value="Austin">Austin, TX</option>
                    <option value="Toronto">Toronto, Canada</option>
                    <option value="Vancouver">Vancouver, Canada</option>
                  </optgroup>
                  <optgroup label="Europe & UK">
                    <option value="London">London, UK</option>
                    <option value="Berlin">Berlin, Germany</option>
                    <option value="Amsterdam">Amsterdam, Netherlands</option>
                    <option value="Dublin">Dublin, Ireland</option>
                    <option value="Paris">Paris, France</option>
                    <option value="Zurich">Zurich, Switzerland</option>
                  </optgroup>
                  <optgroup label="Asia-Pacific & Middle East">
                    <option value="Singapore">Singapore</option>
                    <option value="Tokyo">Tokyo, Japan</option>
                    <option value="Sydney">Sydney, Australia</option>
                    <option value="Dubai">Dubai, UAE</option>
                  </optgroup>
                  <optgroup label="Other Discovered Locations">
                    {availableLocations.slice(0, 30).map((loc) => (
                      <option key={loc} value={loc}>
                        {loc}
                      </option>
                    ))}
                  </optgroup>
                </select>
              </div>

              <div>
                <label className="text-[11px] font-bold text-slate-300 uppercase tracking-wider block mb-1.5">
                  Sort By
                </label>
                <select
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value as any)}
                  className="w-full h-10 bg-[#121418] text-slate-200 font-semibold rounded-xl px-3 border border-slate-700 focus:outline-none focus:border-brand-500 text-xs sm:text-sm"
                >
                  <option value="default">Best Match</option>
                  <option value="salary_high">Highest Compensation</option>
                  <option value="newest">Newest First</option>
                </select>
              </div>
            </div>

            {/* Tech Stack Cloud */}
            <div className="space-y-2 pt-3 border-t border-slate-800/80">
              <div className="flex flex-col xs:flex-row xs:items-center justify-between gap-2">
                <label className="text-[11px] font-bold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5 text-brand-400" />
                  Skills Cloud ({availableSkills.length} technologies)
                </label>
                <input
                  type="text"
                  placeholder="Filter skill tags..."
                  value={skillSearch}
                  onChange={(e) => setSkillSearch(e.target.value)}
                  className="bg-[#121418] border border-slate-700 rounded-lg px-3 py-1 text-xs text-slate-200 focus:outline-none focus:border-brand-500 w-full xs:w-48"
                />
              </div>

              <div className="flex flex-wrap gap-1.5 max-h-24 overflow-y-auto pr-1">
                <button
                  type="button"
                  onClick={() => setSelectedSkill('all')}
                  className={`px-3 py-1 rounded-lg text-xs font-semibold transition shrink-0 ${
                    selectedSkill === 'all'
                      ? 'bg-brand-600 text-white shadow-sm'
                      : 'bg-slate-800 text-slate-300 hover:bg-slate-700 hover:text-white border border-slate-700'
                  }`}
                >
                  All Tech Stacks
                </button>
                {filteredSkillOptions.map((sk) => (
                  <button
                    type="button"
                    key={sk}
                    onClick={() => setSelectedSkill(sk)}
                    className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition shrink-0 ${
                      selectedSkill.toLowerCase() === sk.toLowerCase()
                        ? 'bg-brand-600 text-white shadow-sm'
                        : 'bg-slate-800 text-slate-300 hover:bg-slate-700 hover:text-white border border-slate-700'
                    }`}
                  >
                    {sk}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Quick CTC Chips & Result Count */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2 border-t border-slate-800 text-xs">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[11px] font-bold text-slate-400 mr-1">Quick CTC:</span>
            {presetSalaries.map((p) => (
              <button
                type="button"
                key={p.label}
                onClick={() => setMinSalaryVal(p.val)}
                className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition ${
                  minSalaryVal === p.val
                    ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                    : 'bg-slate-800 text-slate-300 hover:text-white hover:bg-slate-700'
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>

          <div className="flex items-center justify-between sm:justify-end gap-4 text-slate-300 text-xs sm:text-sm">
            <span>
              Showing <strong className="text-white tabular-nums">{filteredJobs.length}</strong> of {allJobs.length} jobs
            </span>
            {hasActiveFilters && (
              <button
                type="button"
                onClick={resetAllFilters}
                className="text-brand-400 hover:text-brand-300 font-bold transition"
              >
                Clear Filters
              </button>
            )}
          </div>
        </div>
      </form>

      {/* Job Cards Grid */}
      {isLoading ? (
        <div className="text-center py-20 text-slate-300 text-sm animate-pulse flex flex-col items-center gap-3">
          <Radar className="w-8 h-8 text-brand-400 animate-spin" />
          <span>Searching active global radar index & live portal feeds...</span>
        </div>
      ) : filteredJobs.length === 0 ? (
        <div className="text-center py-20 glass-panel rounded-2xl p-8 text-slate-300">
          <Briefcase className="w-10 h-10 mx-auto text-slate-500 mb-3" />
          <p className="text-lg font-bold text-white">No active postings match the selected filters</p>
          <p className="text-sm text-slate-400 mt-1">Try resetting filters or adjusting your location query to browse all active tech roles.</p>
          <button
            onClick={resetAllFilters}
            className="mt-5 px-5 py-2.5 bg-brand-600 hover:bg-brand-500 text-white text-sm font-bold rounded-xl transition"
          >
            Reset All Filters
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-5">
          {filteredJobs.map((job) => {
            const portal = getPortalBadgeInfo(job.source);
            const isApplied = appliedJobIds.has(job.id);

            return (
              <div
                key={job.id}
                className="glass-card rounded-2xl p-5 flex flex-col justify-between group transition-all duration-200 h-full"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-3 flex-wrap">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className={`px-2 py-0.5 text-[11px] font-bold rounded-md ${portal.bg} ${portal.text} border ${portal.border} uppercase tracking-wider`}>
                        {portal.label}
                      </span>
                      <span className="px-2 py-0.5 text-[11px] font-semibold rounded-md bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 flex items-center gap-1">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                        Active
                      </span>
                    </div>

                    <div className="flex items-center gap-1 flex-wrap">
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
                  </div>

                  <h3
                    onClick={() => setSelectedJobModal(job)}
                    className="text-base font-bold text-white group-hover:text-brand-400 transition line-clamp-2 cursor-pointer leading-snug"
                  >
                    {job.title}
                  </h3>

                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-300 mt-2 mb-3">
                    <span className="flex items-center gap-1.5 text-slate-200 font-semibold">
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
                    <div className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-amber-500/10 border border-amber-500/25 text-amber-300 text-xs font-bold mb-3 tabular-nums">
                      {formatSalaryRange(job.salary_min, job.salary_max, job.currency)}
                    </div>
                  )}

                  <p className="text-xs sm:text-[13px] text-slate-300 line-clamp-3 mb-4 leading-relaxed">
                    {job.description}
                  </p>

                  {job.skills && job.skills.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mb-4">
                      {job.skills.slice(0, 4).map((sk) => (
                        <SkillBadge key={sk} name={sk} size="sm" />
                      ))}
                    </div>
                  )}
                </div>

                {/* Footer Controls */}
                <div className="pt-3.5 border-t border-slate-800/90 flex flex-wrap items-center justify-between gap-2">
                  <button
                    onClick={() => navigate(`/ai-studio?jobId=${job.id}&tab=tailor`)}
                    className="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 text-brand-300 border border-slate-700 hover:bg-slate-700 transition flex items-center gap-1"
                  >
                    <Zap className="w-3.5 h-3.5 text-brand-400" />
                    AI Tailor
                  </button>

                  <div className="flex flex-wrap items-center gap-1.5 ml-auto">
                    <button
                      onClick={() => setSelectedJobModal(job)}
                      className="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 text-slate-300 hover:text-white hover:bg-slate-700 transition"
                    >
                      Details
                    </button>

                    {isApplied ? (
                      <a
                        href={job.job_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-3 py-1.5 rounded-lg text-xs font-bold bg-emerald-600/20 text-emerald-300 border border-emerald-500/35 hover:bg-emerald-600/30 transition flex items-center gap-1"
                      >
                        ✓ Applied
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    ) : (
                      <>
                        <button
                          onClick={() => handleMarkApplied(job)}
                          className="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 text-slate-300 hover:text-white hover:bg-slate-700 border border-slate-700 transition"
                          title="Mark applied in Kanban tracker"
                        >
                          Mark Applied
                        </button>
                        <button
                          onClick={() => handleApplyAndTrack(job)}
                          className="px-3.5 py-1.5 rounded-lg text-xs font-bold bg-brand-600 hover:bg-brand-500 text-white transition flex items-center gap-1 shadow-sm"
                          title="Open original job page and track in Kanban"
                        >
                          Apply
                          <ExternalLink className="w-3 h-3" />
                        </button>
                      </>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Comprehensive Job Details Modal */}
      {selectedJobModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-4">
          <div className="fixed inset-0 bg-black/80 backdrop-blur-sm" onClick={() => setSelectedJobModal(null)} />
          <div className="relative w-full max-w-3xl max-h-[92vh] bg-[#17191e] border border-slate-700 rounded-2xl shadow-2xl overflow-hidden flex flex-col z-10 animate-in zoom-in-95 duration-150">
            <div className="p-4 sm:p-6 border-b border-slate-800 flex items-start justify-between gap-4">
              <div className="min-w-0">
                <div className="flex items-center gap-2 mb-2 flex-wrap">
                  <span className={`px-2.5 py-0.5 text-xs font-bold rounded-md ${getPortalBadgeInfo(selectedJobModal.source).bg} ${getPortalBadgeInfo(selectedJobModal.source).text} border ${getPortalBadgeInfo(selectedJobModal.source).border} uppercase tracking-wider`}>
                    {getPortalBadgeInfo(selectedJobModal.source).label}
                  </span>
                  {appliedJobIds.has(selectedJobModal.id) && (
                    <span className="px-2.5 py-0.5 text-xs font-bold rounded-md bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 flex items-center gap-1">
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                      Applied in Kanban
                    </span>
                  )}
                  <span className="px-2.5 py-0.5 text-xs font-semibold rounded-md bg-slate-800 text-slate-300 border border-slate-700">
                    {selectedJobModal.experience_level || 'All Experience Levels'}
                  </span>
                </div>
                <h2 className="text-lg sm:text-xl font-bold text-white leading-snug">{selectedJobModal.title}</h2>
                <div className="flex items-center gap-3 sm:gap-4 text-xs sm:text-sm text-slate-300 mt-2 flex-wrap">
                  <span className="flex items-center gap-1.5 text-white font-semibold">
                    <Building2 className="w-4 h-4 text-slate-400" />
                    {selectedJobModal.company}
                  </span>
                  {selectedJobModal.location && (
                    <span className="flex items-center gap-1.5 text-slate-300">
                      <MapPin className="w-4 h-4 text-slate-400" />
                      {selectedJobModal.location}
                    </span>
                  )}
                  {selectedJobModal.salary_min && (
                    <span className="flex items-center gap-1.5 text-amber-300 font-bold bg-amber-500/10 px-2.5 py-0.5 rounded-md border border-amber-500/20 tabular-nums">
                      {formatSalaryRange(selectedJobModal.salary_min, selectedJobModal.salary_max, selectedJobModal.currency)}
                    </span>
                  )}
                </div>
              </div>

              <button
                onClick={() => setSelectedJobModal(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition shrink-0"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-5">
              {selectedJobModal.requirements && selectedJobModal.requirements.length > 0 && (
                <div className="space-y-2 p-4 rounded-xl bg-[#121418] border border-slate-800">
                  <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider">
                    Key Role Requirements & Qualifications
                  </h4>
                  <div className="space-y-1.5 pt-1">
                    {selectedJobModal.requirements.map((req, idx) => (
                      <div key={idx} className="flex items-start gap-2 text-xs sm:text-sm text-slate-300">
                        <CheckCircle2 className="w-4 h-4 text-brand-400 shrink-0 mt-0.5" />
                        <span>{req}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {selectedJobModal.skills && selectedJobModal.skills.length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
                    Required Technical Skills
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedJobModal.skills.map((sk) => (
                      <SkillBadge key={sk} name={sk} matched />
                    ))}
                  </div>
                </div>
              )}

              <div className="space-y-2">
                <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
                  Full Role Overview
                </h4>
                <div className="p-4 rounded-xl bg-[#121418] border border-slate-800 text-xs sm:text-sm text-slate-300 leading-relaxed max-h-64 overflow-y-auto whitespace-pre-line">
                  {selectedJobModal.description}
                </div>
              </div>
            </div>

            <div className="p-4 border-t border-slate-800 bg-[#17191e] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <button
                onClick={() => {
                  const id = selectedJobModal.id;
                  setSelectedJobModal(null);
                  navigate(`/ai-studio?jobId=${id}&tab=tailor`);
                }}
                className="px-4 py-2.5 rounded-xl text-xs sm:text-sm font-bold bg-slate-800 text-brand-300 border border-slate-700 hover:bg-slate-700 transition flex items-center justify-center gap-1.5"
              >
                <Zap className="w-4 h-4 text-brand-400" />
                Tailor Resume with AI
              </button>

              <div className="flex flex-wrap items-center gap-2 justify-end">
                {!appliedJobIds.has(selectedJobModal.id) && (
                  <button
                    onClick={() => handleMarkApplied(selectedJobModal)}
                    className="px-4 py-2.5 rounded-xl text-xs sm:text-sm font-semibold bg-slate-800 text-slate-200 hover:bg-slate-700 border border-slate-700 transition"
                  >
                    Mark Applied
                  </button>
                )}
                <button
                  onClick={() => handleApplyAndTrack(selectedJobModal)}
                  className="px-5 py-2.5 rounded-xl text-xs sm:text-sm font-bold bg-brand-600 text-white hover:bg-brand-500 transition flex items-center gap-1.5 shadow-sm"
                >
                  {appliedJobIds.has(selectedJobModal.id)
                    ? 'Re-open Application Page'
                    : `Apply on ${getPortalBadgeInfo(selectedJobModal.source).label} & Track`}
                  <ExternalLink className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
