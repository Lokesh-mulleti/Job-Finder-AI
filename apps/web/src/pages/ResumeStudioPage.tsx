import React, { useEffect, useRef, useState } from 'react';
import {
  CheckCircle2,
  FileText,
  Star,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { api } from '../api/client';
import { SkillBadge } from '../components/common/SkillBadge';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { Resume } from '../types';

export const ResumeStudioPage: React.FC = () => {
  const { user, openAuthModal } = useAuth();
  const { showToast } = useToast();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [selectedResume, setSelectedResume] = useState<Resume | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchResumes = async () => {
    setIsLoading(true);
    try {
      const items = await api.getResumes();
      setResumes(items || []);
      if (items && items.length > 0) {
        const primary = items.find((r) => r.is_primary) || items[0];
        const detailed = await api.getResume(primary.id);
        setSelectedResume(detailed);
      } else {
        setSelectedResume(null);
      }
    } catch (err) {
      console.warn('Failed to fetch candidate resumes:', err);
      setResumes([]);
      setSelectedResume(null);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchResumes();
  }, [user]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!user) {
      openAuthModal();
      return;
    }

    setIsUploading(true);
    try {
      const res = await api.uploadResume(file, true);
      const uploadedItem: Resume = {
        ...res.resume,
        parsed_content: res.parsed_content || res.resume.parsed_content,
      };
      setResumes((prev) => [uploadedItem, ...prev.filter((r) => r.id !== uploadedItem.id)]);
      setSelectedResume(uploadedItem);
      showToast('Resume parsed and synchronized to your profile!');
    } catch (err: any) {
      showToast(err.message || 'Failed to upload and parse resume', 'error');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleSetPrimary = async (resumeId: string) => {
    try {
      await api.setPrimaryResume(resumeId);
      setResumes((prev) =>
        prev.map((r) => ({ ...r, is_primary: r.id === resumeId }))
      );
      showToast('Updated primary master resume.');
    } catch (e: any) {
      showToast(e.message || 'Failed to set primary resume', 'error');
    }
  };

  const handleDeleteResume = async (resumeId: string) => {
    if (!confirm('Are you sure you want to delete this resume?')) return;
    try {
      await api.deleteResume(resumeId);
      setResumes((prev) => prev.filter((r) => r.id !== resumeId));
      if (selectedResume?.id === resumeId) {
        setSelectedResume(null);
      }
      showToast('Resume removed.');
    } catch (e: any) {
      showToast(e.message || 'Failed to delete resume', 'error');
    }
  };

  const parsed = selectedResume?.parsed_content;

  return (
    <div className="space-y-6 w-full animate-in fade-in duration-200">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center gap-2.5">
            <FileText className="w-6 h-6 text-brand-400 shrink-0" />
            Resume Studio & Structured Ingestion
          </h1>
          <p className="text-sm text-slate-300 mt-1">
            Upload PDF or DOCX master documents for structured parsing and automated skill verification
          </p>
        </div>

        <div className="shrink-0">
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileUpload}
            accept=".pdf,.docx"
            className="hidden"
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading}
            className="px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-500 text-white text-sm font-bold transition flex items-center gap-2 shadow-sm"
          >
            <UploadCloud className={`w-4 h-4 ${isUploading ? 'animate-bounce' : ''}`} />
            {isUploading ? 'Extracting & Parsing...' : 'Upload Resume (.pdf / .docx)'}
          </button>
        </div>
      </div>

      {/* Main 12-Column Responsive Split */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Uploaded Resumes List */}
        <div className="lg:col-span-4 space-y-4">
          <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
            Master Resumes ({resumes.length})
          </h3>

          <div className="space-y-3">
            {isLoading ? (
              <div className="glass-panel rounded-2xl p-6 text-center text-sm text-slate-400">
                Loading master resumes...
              </div>
            ) : resumes.length === 0 ? (
              <div className="glass-panel rounded-2xl p-6 text-center text-sm text-slate-400">
                No resumes uploaded yet. Upload a PDF/DOCX to populate your skills and history.
              </div>
            ) : (
              resumes.map((r) => {
                const isSelected = selectedResume?.id === r.id;
                return (
                  <div
                    key={r.id}
                    onClick={() => setSelectedResume(r)}
                    className={`p-4 rounded-2xl border transition cursor-pointer flex flex-col justify-between ${
                      isSelected
                        ? 'bg-[#1f2228] border-brand-500/60 shadow-md'
                        : 'glass-card'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2.5 min-w-0">
                        <FileText className={`w-5 h-5 shrink-0 ${isSelected ? 'text-brand-400' : 'text-slate-400'}`} />
                        <div className="min-w-0">
                          <h4 className="text-sm font-bold text-white truncate">
                            {r.file_name}
                          </h4>
                          <span className="text-xs text-slate-400">
                            {new Date(r.created_at).toLocaleDateString()}
                          </span>
                        </div>
                      </div>

                      {r.is_primary && (
                        <span className="px-2.5 py-0.5 text-[11px] font-bold rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 flex items-center gap-1 shrink-0">
                          <Star className="w-3 h-3 fill-emerald-400" />
                          Primary
                        </span>
                      )}
                    </div>

                    <div className="flex items-center justify-between pt-3 mt-3 border-t border-slate-800/90 text-xs">
                      {!r.is_primary ? (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleSetPrimary(r.id);
                          }}
                          className="font-semibold text-slate-300 hover:text-brand-400 transition"
                        >
                          Set as Primary
                        </button>
                      ) : (
                        <span className="text-slate-400">Active Primary Document</span>
                      )}

                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteResume(r.id);
                        }}
                        className="text-slate-400 hover:text-rose-400 p-1 transition"
                        title="Delete resume"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Parsed Structured Preview */}
        <div className="lg:col-span-8 space-y-6">
          {selectedResume && parsed ? (
            <div className="glass-panel p-5 sm:p-7 rounded-2xl space-y-6">
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4 pb-5 border-b border-slate-800">
                <div>
                  <h2 className="text-xl sm:text-2xl font-bold text-white">
                    {parsed.contact_info.name || 'Candidate Profile'}
                  </h2>
                  <p className="text-xs sm:text-sm text-slate-300 mt-1">
                    {[parsed.contact_info.email, parsed.contact_info.phone, parsed.contact_info.location]
                      .filter(Boolean)
                      .join(' • ')}
                  </p>
                  <div className="flex items-center gap-4 mt-2.5 text-xs sm:text-sm">
                    {parsed.contact_info.linkedin_url && (
                      <a
                        href={parsed.contact_info.linkedin_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-brand-400 hover:underline font-semibold"
                      >
                        LinkedIn
                      </a>
                    )}
                    {parsed.contact_info.github_url && (
                      <a
                        href={parsed.contact_info.github_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-brand-400 hover:underline font-semibold"
                      >
                        GitHub
                      </a>
                    )}
                  </div>
                </div>

                <div className="self-start px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-emerald-400 text-xs font-bold flex items-center gap-1.5 shrink-0">
                  <CheckCircle2 className="w-4 h-4" />
                  Structured & Verified
                </div>
              </div>

              {parsed.summary && (
                <div className="space-y-2">
                  <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                    Executive Summary
                  </h3>
                  <p className="text-sm text-slate-200 leading-relaxed bg-[#121418] p-4 rounded-xl border border-slate-800">
                    {parsed.summary}
                  </p>
                </div>
              )}

              <div className="space-y-2.5">
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                  Extracted Technical Skills ({parsed.skills?.length || 0})
                </h3>
                <div className="flex flex-wrap gap-1.5">
                  {parsed.skills?.map((sk) => (
                    <SkillBadge key={sk} name={sk} matched />
                  ))}
                </div>
              </div>

              <div className="space-y-3">
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                  Work Experience
                </h3>
                <div className="space-y-3.5">
                  {parsed.work_experience?.map((exp, idx) => (
                    <div key={idx} className="p-4 sm:p-5 rounded-xl bg-[#121418] border border-slate-800 space-y-2.5">
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                        <h4 className="text-sm font-bold text-white">
                          {exp.role} • <span className="text-brand-400">{exp.company}</span>
                        </h4>
                        <span className="text-xs text-slate-400 font-medium">
                          {exp.start_date} - {exp.end_date || (exp.is_current ? 'Present' : '')}
                        </span>
                      </div>
                      <ul className="space-y-1.5 text-xs sm:text-sm text-slate-300 list-disc list-inside leading-relaxed">
                        {exp.bullet_points.map((bp, bidx) => (
                          <li key={bidx}>{bp}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </div>

              {parsed.education?.length > 0 && (
                <div className="space-y-3">
                  <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                    Education & Degrees
                  </h3>
                  <div className="p-4 rounded-xl bg-[#121418] border border-slate-800 text-sm">
                    <p className="font-bold text-white">{parsed.education[0].institution}</p>
                    <p className="text-slate-300 mt-1">
                      {parsed.education[0].degree} in {parsed.education[0].field_of_study} ({parsed.education[0].graduation_year})
                    </p>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="glass-panel p-12 rounded-2xl text-center text-slate-400">
              <UploadCloud className="w-12 h-12 mx-auto text-slate-500 mb-3" />
              <p className="text-base font-bold text-white">No Resume Selected</p>
              <p className="text-sm text-slate-400 mt-1">
                Upload a PDF or Word document to extract your structured career profile.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
