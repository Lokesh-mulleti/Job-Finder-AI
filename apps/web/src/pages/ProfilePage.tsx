import React, { useEffect, useState } from 'react';
import {
  Briefcase,
  CheckCircle2,
  Globe,
  MapPin,
  Plus,
  Save,
  Sliders,
  Trash2,
  User as UserIcon,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { UserSkill } from '../types';

const GLOBAL_CURRENCIES = [
  { code: 'INR', symbol: '₹', name: 'Indian Rupee (₹)' },
  { code: 'USD', symbol: '$', name: 'US Dollar ($)' },
  { code: 'EUR', symbol: '€', name: 'Euro (€)' },
  { code: 'GBP', symbol: '£', name: 'British Pound (£)' },
  { code: 'CAD', symbol: 'CA$', name: 'Canadian Dollar (CA$)' },
  { code: 'AUD', symbol: 'A$', name: 'Australian Dollar (A$)' },
  { code: 'SGD', symbol: 'S$', name: 'Singapore Dollar (S$)' },
  { code: 'JPY', symbol: '¥', name: 'Japanese Yen (¥)' },
  { code: 'AED', symbol: 'AED', name: 'UAE Dirham (AED)' },
  { code: 'CHF', symbol: 'CHF', name: 'Swiss Franc (CHF)' },
];

const GLOBAL_LOCATION_PRESETS = [
  'Bangalore, India',
  'Hyderabad, India',
  'Pune, India',
  'Mumbai, India',
  'Delhi NCR, India',
  'Gurgaon, India',
  'Noida, India',
  'Chennai, India',
  'Kolkata, India',
  'Ahmedabad, India',
  'Jaipur, India',
  'Kochi, India',
  'Chandigarh, India',
  'Coimbatore, India',
  'Indore, India',
  'Remote India',
  'San Francisco, CA',
  'New York, NY',
  'Seattle, WA',
  'Austin, TX',
  'Boston, MA',
  'Toronto, Canada',
  'Vancouver, Canada',
  'London, UK',
  'Berlin, Germany',
  'Amsterdam, Netherlands',
  'Dublin, Ireland',
  'Paris, France',
  'Zurich, Switzerland',
  'Singapore',
  'Tokyo, Japan',
  'Sydney, Australia',
  'Dubai, UAE',
  'Remote Worldwide',
];

export const ProfilePage: React.FC = () => {
  const { user, refreshUser, openAuthModal } = useAuth();
  const { showToast } = useToast();

  // Form State
  const [headline, setHeadline] = useState('');
  const [summary, setSummary] = useState('');
  const [location, setLocation] = useState('');
  const [yearsOfExp, setYearsOfExp] = useState(5.0);

  // Preference State
  const [remotePref, setRemotePref] = useState<'remote_only' | 'hybrid' | 'onsite' | 'any'>('any');
  const [currency, setCurrency] = useState('INR');
  const [minSalary, setMinSalary] = useState(1200000);
  const [minScore, setMinScore] = useState(70);
  const [roles, setRoles] = useState('AI Engineer, Full Stack Developer, Backend Engineer');
  const [preferredLocations, setPreferredLocations] = useState<string[]>([]);
  const [newLocationInput, setNewLocationInput] = useState('');

  // Skill state
  const [skills, setSkills] = useState<UserSkill[]>([]);
  const [newSkillName, setNewSkillName] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    if (user) {
      if (user.profile) {
        setHeadline(user.profile.headline || '');
        setSummary(user.profile.summary || '');
        setLocation(user.profile.location || 'Bangalore, India');
        setYearsOfExp(user.profile.years_of_experience || 0);
      } else {
        setHeadline('');
        setSummary('');
        setLocation('Bangalore, India');
        setYearsOfExp(0);
      }
      if (user.preferences) {
        setRemotePref(user.preferences.remote_preference || 'any');
        setCurrency(user.preferences.currency || 'INR');
        setMinSalary(user.preferences.minimum_salary || 1200000);
        setMinScore(user.preferences.minimum_match_score || 70);
        setRoles((user.preferences.preferred_roles || []).join(', '));
        setPreferredLocations(
          user.preferences.preferred_locations?.length
            ? user.preferences.preferred_locations
            : ['Bangalore, India', 'Hyderabad, India', 'Pune, India', 'Remote India']
        );
      } else {
        setRemotePref('any');
        setCurrency('INR');
        setMinSalary(1200000);
        setMinScore(70);
        setRoles('Software Engineer, AI Engineer');
        setPreferredLocations(['Bangalore, India', 'Hyderabad, India', 'Pune, India', 'Remote India']);
      }
      setSkills(user.skills || []);
    }
  }, [user]);

  const handleAddPreferredLocation = (loc: string) => {
    const trimmed = loc.trim();
    if (!trimmed) return;
    if (!preferredLocations.some((l) => l.toLowerCase() === trimmed.toLowerCase())) {
      setPreferredLocations([...preferredLocations, trimmed]);
    }
    setNewLocationInput('');
  };

  const handleRemovePreferredLocation = (loc: string) => {
    setPreferredLocations(preferredLocations.filter((l) => l !== loc));
  };

  const currentCurrencyMeta = GLOBAL_CURRENCIES.find((c) => c.code === currency) || GLOBAL_CURRENCIES[0];

  const formatSalaryDisplay = (val: number, currCode: string) => {
    if (currCode === 'INR') {
      return val >= 100000 ? `₹${(val / 100000).toFixed(1)} LPA` : `₹${val.toLocaleString()}`;
    }
    const sym = currentCurrencyMeta.symbol;
    return val >= 1000 ? `${sym}${(val / 1000).toFixed(0)}k/yr` : `${sym}${val.toLocaleString()}/yr`;
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      openAuthModal();
      return;
    }
    setIsSaving(true);
    try {
      await Promise.all([
        api.updateProfile({
          headline,
          summary,
          location,
          years_of_experience: yearsOfExp,
        }),
        api.updatePreferences({
          remote_preference: remotePref,
          currency,
          minimum_salary: minSalary,
          minimum_match_score: minScore,
          preferred_roles: roles.split(',').map((r) => r.trim()).filter(Boolean),
          preferred_locations: preferredLocations,
        }),
      ]);
      await refreshUser();
      showToast('Profile and worldwide matching preferences saved!');
    } catch (err: any) {
      showToast(err.message || 'Failed to save settings', 'error');
    } finally {
      setIsSaving(false);
    }
  };

  const handleAddSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      openAuthModal();
      return;
    }
    const skillToSave = newSkillName.trim();
    if (!skillToSave) return;

    try {
      const added = await api.addSkill(skillToSave, 'expert', 3.0);
      setNewSkillName('');
      setSkills((prev) => [...prev.filter((s) => s.skill?.name?.toLowerCase() !== skillToSave.toLowerCase()), added]);
      await refreshUser();
      showToast(`Added "${skillToSave}" to verified skills.`);
    } catch (err: any) {
      showToast(err.message || 'Failed to add skill', 'error');
    }
  };

  const handleRemoveSkill = async (skillId: string) => {
    try {
      await api.removeSkill(skillId);
      setSkills((prev) => prev.filter((s) => s.id !== skillId && s.skill_id !== skillId));
      await refreshUser();
      showToast('Removed skill from profile.');
    } catch (err: any) {
      showToast(err.message || 'Failed to remove skill', 'error');
    }
  };

  return (
    <div className="space-y-6 w-full animate-in fade-in duration-200">
      {/* Header */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center gap-2.5">
          <UserIcon className="w-6 h-6 text-brand-400 shrink-0" />
          Candidate Profile & Global Targets
        </h1>
        <p className="text-sm text-slate-300 mt-1">
          Configure your target cities worldwide, preferred currency, salary floor, and technical skills for accurate AI matching
        </p>
      </div>

      {/* Full-Scale 12-Column Responsive Layout */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* Left 8 Columns: Background & Preferences */}
        <form onSubmit={handleSaveProfile} className="xl:col-span-8 space-y-6">
          {/* Basic Candidate Info */}
          <div className="glass-panel p-5 sm:p-6 rounded-2xl space-y-5">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2 pb-3 border-b border-slate-800">
              <Briefcase className="w-4 h-4 text-brand-400" />
              Professional Background & Location
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-bold text-slate-300 block mb-1.5">Headline Role</label>
                <input
                  type="text"
                  value={headline}
                  onChange={(e) => setHeadline(e.target.value)}
                  placeholder="e.g. Senior AI Engineer, Full Stack Architect"
                  className="w-full h-10 bg-[#121418] border border-slate-700 rounded-xl px-3 text-sm text-slate-100 focus:outline-none focus:border-brand-500"
                />
              </div>
              <div>
                <label className="text-xs font-bold text-slate-300 block mb-1.5">Years of Experience</label>
                <input
                  type="number"
                  step="0.5"
                  min="0"
                  value={yearsOfExp}
                  onChange={(e) => setYearsOfExp(Number(e.target.value))}
                  className="w-full h-10 bg-[#121418] border border-slate-700 rounded-xl px-3 text-sm text-slate-100 focus:outline-none focus:border-brand-500"
                />
              </div>
            </div>

            <div>
              <label className="text-xs font-bold text-slate-300 block mb-1.5 flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-brand-400" /> Primary Resident Location
              </label>
              <input
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="Type any city worldwide (e.g. Bangalore, Pune, London, San Francisco)..."
                className="w-full h-10 bg-[#121418] border border-slate-700 rounded-xl px-3 text-sm text-slate-100 focus:outline-none focus:border-brand-500 mb-2.5"
              />
              <div className="flex flex-wrap gap-1.5 items-center">
                <span className="text-[11px] text-slate-400 font-bold uppercase mr-1">Quick Select:</span>
                {['Bangalore, India', 'Hyderabad, India', 'Pune, India', 'Delhi NCR, India', 'Mumbai, India', 'London, UK', 'San Francisco, CA', 'Remote Worldwide'].map((loc) => (
                  <button
                    type="button"
                    key={loc}
                    onClick={() => setLocation(loc)}
                    className={`text-xs px-2.5 py-1 rounded-lg border transition ${
                      location.toLowerCase() === loc.toLowerCase()
                        ? 'bg-brand-600/20 border-brand-500 text-brand-300 font-bold'
                        : 'bg-slate-800/80 border-slate-700 text-slate-300 hover:text-white'
                    }`}
                  >
                    {loc}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="text-xs font-bold text-slate-300 block mb-1.5">Executive Summary</label>
              <textarea
                rows={4}
                value={summary}
                onChange={(e) => setSummary(e.target.value)}
                placeholder="Highlight your core specialties, architectures, and career goals..."
                className="w-full bg-[#121418] border border-slate-700 rounded-xl p-3 text-sm text-slate-100 focus:outline-none focus:border-brand-500 leading-relaxed"
              />
            </div>
          </div>

          {/* Global AI Matching & Currency Criteria */}
          <div className="glass-panel p-5 sm:p-6 rounded-2xl space-y-5">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2 pb-3 border-b border-slate-800">
              <Sliders className="w-4 h-4 text-brand-400" />
              Global Matching & Compensation Targets
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="text-xs font-bold text-slate-300 block mb-1.5 flex items-center gap-1">
                  <Globe className="w-3.5 h-3.5 text-brand-400" /> Preferred Currency
                </label>
                <select
                  value={currency}
                  onChange={(e) => {
                    const newCurr = e.target.value;
                    setCurrency(newCurr);
                    if (newCurr === 'INR' && minSalary < 1000000) {
                      setMinSalary(1200000);
                    } else if (newCurr === 'USD' && minSalary > 1000000) {
                      setMinSalary(120000);
                    }
                  }}
                  className="w-full h-10 bg-[#121418] text-sm text-slate-100 font-semibold rounded-xl px-3 border border-slate-700 focus:outline-none focus:border-brand-500"
                >
                  {GLOBAL_CURRENCIES.map((c) => (
                    <option key={c.code} value={c.code}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs font-bold text-slate-300 block mb-1.5">Workplace Mode</label>
                <select
                  value={remotePref}
                  onChange={(e) => setRemotePref(e.target.value as any)}
                  className="w-full h-10 bg-[#121418] text-sm text-slate-100 font-semibold rounded-xl px-3 border border-slate-700 focus:outline-none focus:border-brand-500"
                >
                  <option value="any">Any / Open (Worldwide)</option>
                  <option value="remote_only">Remote Only</option>
                  <option value="hybrid">Hybrid Allowed</option>
                  <option value="onsite">Onsite Only</option>
                </select>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="text-xs font-bold text-slate-300">Min Compensation</label>
                  <span className="text-xs font-bold text-amber-400 tabular-nums">
                    {formatSalaryDisplay(minSalary, currency)}
                  </span>
                </div>
                <input
                  type="number"
                  step={currency === 'INR' ? '100000' : '5000'}
                  min="0"
                  value={minSalary}
                  onChange={(e) => setMinSalary(Number(e.target.value))}
                  className="w-full h-10 bg-[#121418] border border-slate-700 rounded-xl px-3 text-sm text-slate-100 focus:outline-none focus:border-brand-500"
                />
              </div>
            </div>

            <div>
              <label className="text-xs font-bold text-slate-300 block mb-1.5">
                Target Locations Worldwide
              </label>
              <div className="flex flex-col xs:flex-row gap-2 mb-3">
                <input
                  type="text"
                  value={newLocationInput}
                  onChange={(e) => setNewLocationInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault();
                      handleAddPreferredLocation(newLocationInput);
                    }
                  }}
                  placeholder="Add any city worldwide (e.g. Pune, Bangalore, London, Tokyo)..."
                  className="flex-1 h-10 bg-[#121418] border border-slate-700 rounded-xl px-3 text-sm text-slate-100 focus:outline-none focus:border-brand-500"
                />
                <button
                  type="button"
                  onClick={() => handleAddPreferredLocation(newLocationInput)}
                  className="h-10 px-4 bg-brand-600 hover:bg-brand-500 text-white text-xs sm:text-sm font-bold rounded-xl transition flex items-center justify-center gap-1.5 shrink-0"
                >
                  <Plus className="w-4 h-4" />
                  Add City
                </button>
              </div>

              <div className="flex flex-wrap gap-2 mb-3">
                {preferredLocations.map((loc) => (
                  <div
                    key={loc}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-950/60 border border-brand-500/40 text-xs text-brand-200 font-semibold"
                  >
                    <MapPin className="w-3.5 h-3.5 text-brand-400" />
                    <span>{loc}</span>
                    <button
                      type="button"
                      onClick={() => handleRemovePreferredLocation(loc)}
                      className="text-brand-400 hover:text-rose-400 transition ml-0.5"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-bold uppercase text-slate-400">Quick Presets:</span>
                <select
                  onChange={(e) => {
                    if (e.target.value) {
                      handleAddPreferredLocation(e.target.value);
                      e.target.value = '';
                    }
                  }}
                  defaultValue=""
                  className="h-9 bg-[#121418] text-xs text-slate-200 font-semibold rounded-lg px-3 border border-slate-700 focus:outline-none focus:border-brand-500"
                >
                  <option value="" disabled>Add from India & Global Hubs...</option>
                  {GLOBAL_LOCATION_PRESETS.map((loc) => (
                    <option key={loc} value={loc}>
                      {loc}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="text-xs font-bold text-slate-300 block mb-1.5">Target Roles (comma-separated)</label>
              <input
                type="text"
                value={roles}
                onChange={(e) => setRoles(e.target.value)}
                placeholder="e.g. AI Engineer, Backend Engineer, Full Stack Developer"
                className="w-full h-10 bg-[#121418] border border-slate-700 rounded-xl px-3 text-sm text-slate-100 focus:outline-none focus:border-brand-500"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-xs font-bold text-slate-300">Minimum Match Alert Threshold</label>
                <span className="text-sm font-bold text-brand-400 tabular-nums">{minScore}%</span>
              </div>
              <input
                type="range"
                min="40"
                max="95"
                step="5"
                value={minScore}
                onChange={(e) => setMinScore(Number(e.target.value))}
                className="w-full accent-brand-500 cursor-pointer"
              />
            </div>

            <div className="pt-2 flex justify-end">
              <button
                type="submit"
                disabled={isSaving}
                className="w-full sm:w-auto px-6 py-2.5 bg-brand-600 hover:bg-brand-500 text-white text-sm font-bold rounded-xl transition flex items-center justify-center gap-2 shadow-sm"
              >
                <Save className="w-4 h-4" />
                {isSaving ? 'Saving Changes...' : 'Save Profile & Criteria'}
              </button>
            </div>
          </div>
        </form>

        {/* Right 4 Columns: Verified Skills & Account Snapshot */}
        <div className="xl:col-span-4 space-y-6">
          <div className="glass-panel p-5 sm:p-6 rounded-2xl space-y-4">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2 pb-3 border-b border-slate-800">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              Verified Technical Skills ({skills.length})
            </h2>

            <form onSubmit={handleAddSkill} className="flex flex-col xs:flex-row gap-2">
              <input
                type="text"
                placeholder="e.g. Python, React, Docker..."
                value={newSkillName}
                onChange={(e) => setNewSkillName(e.target.value)}
                className="flex-1 h-10 bg-[#121418] border border-slate-700 rounded-xl px-3 text-sm text-slate-100 focus:outline-none focus:border-brand-500"
              />
              <button
                type="submit"
                className="h-10 px-4 bg-slate-800 hover:bg-slate-700 text-white text-xs sm:text-sm font-bold rounded-xl border border-slate-700 transition flex items-center justify-center gap-1.5 shrink-0"
              >
                <Plus className="w-4 h-4" />
                Add
              </button>
            </form>

            {skills.length === 0 ? (
              <p className="text-xs sm:text-sm text-slate-400 py-4 text-center">
                No verified skills added yet. Add skills to boost match accuracy across portals.
              </p>
            ) : (
              <div className="flex flex-wrap gap-2 pt-1">
                {skills.map((s) => (
                  <div
                    key={s.id}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-slate-800/90 border border-slate-700 text-xs text-slate-100 font-semibold"
                  >
                    <span>{s.skill?.name || 'Skill'}</span>
                    <button
                      type="button"
                      onClick={() => handleRemoveSkill(s.id)}
                      className="text-slate-400 hover:text-rose-400 transition ml-0.5"
                      title="Remove skill"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="glass-panel p-5 sm:p-6 rounded-2xl space-y-3">
            <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
              Account Summary
            </h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between gap-2">
                <span className="text-slate-400">Candidate</span>
                <span className="text-white font-semibold truncate">{user?.full_name || 'Guest'}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-slate-400">Primary Hub</span>
                <span className="text-brand-400 font-semibold truncate">{location || 'Not set'}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-slate-400">Target Hubs</span>
                <span className="text-white font-semibold tabular-nums">{preferredLocations.length}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-slate-400">Currency</span>
                <span className="text-amber-300 font-bold">{currency}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
