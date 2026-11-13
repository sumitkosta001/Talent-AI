'use client';

import React, { useState } from 'react';
import { Applicant } from '@/types/applicant';
import {
  FileText,
  Bot,
  Mail,
  Phone,
  ArrowRight,
  History,
  CheckCircle,
  AlertCircle,
  Download,
  ExternalLink,
} from 'lucide-react';
import StatusChangeModal from '@/components/recruiter/StatusChangeModal';
import { RecruiterApplicantService } from '@/services/applicant.service';

interface ApplicantProfileProps {
  applicant: Applicant;
  onStatusChange: (status: string, note?: string) => Promise<{ success: boolean; error?: string }>;
  onAddNote: (notes: string) => Promise<boolean>;
}

export default function ApplicantProfile({
  applicant,
  onStatusChange,
  onAddNote,
}: ApplicantProfileProps) {
  const {
    name,
    email,
    phone,
    atsScore,
    matchPercentage,
    experience,
    skills,
    status,
    bio,
    coverLetter,
    resumeId,
    notes,
    timeline,
    history,
    jobTitle,
  } = applicant;

  const [newNote, setNewNote] = useState(notes || '');
  const [isStatusModalOpen, setIsStatusModalOpen] = useState(false);
  const [noteSaving, setNoteSaving] = useState(false);
  const [resumeActionLoading, setResumeActionLoading] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(
    null
  );

  const handlePreviewResume = async () => {
    try {
      setResumeActionLoading(true);
      await RecruiterApplicantService.previewResume(applicant.id);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to preview resume';
      setFeedback({ type: 'error', message: msg });
    } finally {
      setResumeActionLoading(false);
    }
  };

  const handleDownloadResume = async () => {
    try {
      setResumeActionLoading(true);
      await RecruiterApplicantService.downloadResume(applicant.id, applicant.resumeName || undefined);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to download resume';
      setFeedback({ type: 'error', message: msg });
    } finally {
      setResumeActionLoading(false);
    }
  };

  const handleSaveNotes = async (e: React.FormEvent) => {
    e.preventDefault();
    setNoteSaving(true);
    try {
      const ok = await onAddNote(newNote);
      if (ok) {
        setFeedback({ type: 'success', message: 'Candidate notes saved successfully.' });
      } else {
        setFeedback({ type: 'error', message: 'Failed to save notes.' });
      }
    } catch {
      setFeedback({ type: 'error', message: 'Failed to save notes.' });
    } finally {
      setNoteSaving(false);
    }
  };

  const getStatusColor = (s: string) => {
    const norm = (s || '').toUpperCase();
    switch (norm) {
      case 'OFFER SENT':
      case 'OFFER':
      case 'HIRED':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'INTERVIEW SCHEDULED':
      case 'INTERVIEW':
        return 'bg-violet-50 text-violet-700 border-violet-200';
      case 'SHORTLISTED':
        return 'bg-teal-50 text-teal-700 border-teal-200';
      case 'SCREENING':
      case 'UNDER REVIEW':
      case 'REVIEWED':
        return 'bg-blue-50 text-blue-700 border-blue-200';
      case 'REJECTED':
        return 'bg-red-50 text-red-700 border-red-200';
      case 'WITHDRAWN':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      default:
        return 'bg-slate-50 text-slate-600 border-slate-200';
    }
  };

  const isTerminal =
    status === 'Hired' || status === 'Rejected' || status === 'Withdrawn';

  return (
    <div className="space-y-6 text-left text-[#0F172A]">
      {/* Toast feedback */}
      {feedback && (
        <div
          className={`p-4 rounded-2xl border text-xs font-semibold flex items-center justify-between gap-3 shadow-xs ${
            feedback.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-800'
          }`}
        >
          <div className="flex items-center gap-2">
            {feedback.type === 'success' ? (
              <CheckCircle size={16} className="text-emerald-600 flex-shrink-0" />
            ) : (
              <AlertCircle size={16} className="text-red-600 flex-shrink-0" />
            )}
            <span>{feedback.message}</span>
          </div>
          <button
            type="button"
            onClick={() => setFeedback(null)}
            className="text-slate-400 hover:text-slate-600 text-xs cursor-pointer font-bold px-2 py-0.5"
          >
            ✕
          </button>
        </div>
      )}

      {/* Header Panel */}
      <div className="bg-white rounded-2xl border border-[#E2E8F0] p-6 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="flex gap-4">
          <div className="w-14 h-14 rounded-full bg-[#2563EB] text-white font-black text-xl flex items-center justify-center border shadow-sm flex-shrink-0">
            {name
              .split(' ')
              .map((n) => n[0])
              .join('')
              .substring(0, 2)}
          </div>
          <div>
            <h2 className="text-lg sm:text-xl font-bold">{name}</h2>
            <p className="text-xs text-[#64748B] mt-0.5">
              Applied for: <strong className="text-[#0F172A]">{jobTitle}</strong>
            </p>
            <div className="flex flex-wrap items-center gap-3 mt-2 text-xs text-[#64748B] font-semibold">
              {email && (
                <>
                  <span className="flex items-center gap-0.5">
                    <Mail size={12} /> {email}
                  </span>
                  <span>·</span>
                </>
              )}
              <span className="flex items-center gap-0.5">
                <Phone size={12} /> {phone}
              </span>
              <span>·</span>
              {resumeId ? (
                <div className="inline-flex items-center gap-1.5">
                  <span className="inline-flex items-center gap-1 text-[11px] text-blue-700 bg-blue-50 border border-blue-200 px-2 py-0.5 rounded-full font-semibold">
                    <FileText size={11} />
                    {applicant.resumeName || 'Resume Attached'}
                  </span>
                  <button
                    type="button"
                    onClick={handlePreviewResume}
                    disabled={resumeActionLoading}
                    className="inline-flex items-center gap-1 text-[11px] text-slate-700 bg-white hover:bg-slate-50 border border-slate-200 px-2 py-0.5 rounded-full font-semibold cursor-pointer shadow-2xs"
                    title="Preview resume inline in browser"
                  >
                    <ExternalLink size={11} />
                    Preview
                  </button>
                  <button
                    type="button"
                    onClick={handleDownloadResume}
                    disabled={resumeActionLoading}
                    className="inline-flex items-center gap-1 text-[11px] text-slate-700 bg-white hover:bg-slate-50 border border-slate-200 px-2 py-0.5 rounded-full font-semibold cursor-pointer shadow-2xs"
                    title="Download resume file"
                  >
                    <Download size={11} />
                    Download
                  </button>
                </div>
              ) : (
                <span className="inline-flex items-center gap-1 text-[11px] text-slate-500 bg-slate-50 border border-slate-200 px-2 py-0.5 rounded-full font-semibold">
                  <FileText size={11} />
                  Resume not attached
                </span>
              )}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`text-[10px] font-bold px-3 py-1 rounded-full border uppercase tracking-wider ${getStatusColor(
              status
            )}`}
          >
            {status}
          </span>
          <span className="text-[10px] font-bold bg-green-50 text-green-700 border border-green-200 px-3 py-1 rounded-full uppercase tracking-wider">
            {matchPercentage}% match rate
          </span>
        </div>
      </div>

      {/* Main Grid splits columns */}
      <div className="grid lg:grid-cols-3 gap-6">
        {/* Left column info */}
        <div className="lg:col-span-2 space-y-6">
          {/* Candidate Bio / Cover Letter */}
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 shadow-sm space-y-3">
            <h4 className="font-bold text-sm text-[#0F172A] border-b border-[#F1F5F9] pb-2">
              {coverLetter ? 'Candidate Cover Letter' : 'Candidate Statement'}
            </h4>
            <p className="text-xs sm:text-sm text-[#64748B] leading-relaxed whitespace-pre-line">
              {coverLetter || bio || 'No cover letter provided.'}
            </p>
          </div>

          {/* Experience & Skills */}
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 shadow-sm space-y-4">
            <h4 className="font-bold text-sm text-[#0F172A] border-b border-[#F1F5F9] pb-2">
              Qualifications & Competencies
            </h4>

            <div className="space-y-3 text-xs sm:text-sm">
              <div>
                <span className="font-semibold text-slate-500 block mb-0.5">
                  Experience Background
                </span>
                <span className="font-bold text-[#0F172A]">{experience}</span>
              </div>

              <div>
                <span className="font-semibold text-slate-500 block mb-1">
                  Skills & Target Keywords
                </span>
                {skills && skills.length > 0 ? (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {skills.map((skill) => (
                      <span
                        key={skill}
                        className="bg-slate-50 text-slate-700 border border-slate-200 text-[10px] font-bold px-2.5 py-0.5 rounded-full uppercase tracking-wide"
                      >
                        {skill}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-slate-400 italic">No skills listed</p>
                )}
              </div>
            </div>
          </div>

          {/* Status Audit History Trail */}
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 shadow-sm space-y-4">
            <h4 className="font-bold text-sm text-[#0F172A] border-b border-[#F1F5F9] pb-2 flex items-center gap-1.5">
              <History size={16} className="text-blue-600" />
              Status Transition Audit History
            </h4>

            {history && history.length > 0 ? (
              <div className="relative pl-6 space-y-4 text-xs">
                <div className="absolute left-[9px] top-2 bottom-2 w-0.5 bg-slate-200" />
                {history.map((h, idx) => (
                  <div key={idx} className="relative flex flex-col sm:flex-row sm:items-start justify-between gap-2">
                    <div className="absolute left-[-23px] top-1 w-5.5 h-5.5 rounded-full bg-blue-50 border-2 border-blue-600 flex items-center justify-center text-[8px] font-black text-blue-600">
                      ✓
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-[#0F172A] text-xs sm:text-sm uppercase">
                          {h.new_status || h.status}
                        </span>
                        {h.previous_status && (
                          <span className="text-[10px] text-slate-400">
                            (from {h.previous_status})
                          </span>
                        )}
                      </div>
                      {h.note && (
                        <p className="text-[11px] sm:text-xs text-[#64748B] mt-1 leading-relaxed bg-slate-50 p-2 rounded-lg border border-slate-100">
                          {h.note}
                        </p>
                      )}
                    </div>
                    <span className="text-[10px] text-[#64748B] font-semibold whitespace-nowrap">
                      {h.changed_at ? h.changed_at.split('T')[0] : ''}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="relative pl-6 space-y-4 text-xs">
                <div className="absolute left-[9px] top-2 bottom-2 w-0.5 bg-slate-200" />
                {timeline.map((t, idx) => (
                  <div key={idx} className="relative flex flex-col sm:flex-row sm:items-start justify-between gap-2">
                    <div className="absolute left-[-23px] top-1 w-5.5 h-5.5 rounded-full bg-blue-50 border-2 border-blue-600 flex items-center justify-center text-[8px] font-black text-blue-600">
                      ✓
                    </div>
                    <div>
                      <h5 className="font-bold text-[#0F172A] text-xs sm:text-sm">{t.stage}</h5>
                      {t.notes && (
                        <p className="text-[10px] sm:text-xs text-[#64748B] mt-0.5 leading-relaxed">
                          {t.notes}
                        </p>
                      )}
                    </div>
                    <span className="text-[10px] text-[#64748B] font-bold whitespace-nowrap">
                      {t.date}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right sidebar options actions */}
        <div className="space-y-6">
          {/* Action options buttons */}
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 shadow-sm space-y-3.5">
            <h4 className="font-bold text-sm text-[#0F172A]">Recruiter Actions</h4>

            <div className="flex flex-col gap-2">
              {!isTerminal ? (
                <button
                  type="button"
                  onClick={() => setIsStatusModalOpen(true)}
                  className="bg-[#2563EB] hover:bg-[#1D4ED8] text-white font-bold text-xs py-2.5 rounded-xl transition-all cursor-pointer text-center inline-flex items-center justify-center gap-1.5 shadow-xs"
                >
                  Advance Application Status
                  <ArrowRight size={13} />
                </button>
              ) : (
                <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-center text-xs text-slate-500 font-semibold">
                  This application is in a terminal state ({status}) and cannot be transitioned further.
                </div>
              )}
            </div>
          </div>

          {/* ATS report panel */}
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 shadow-sm space-y-3">
            <h4 className="font-bold text-sm text-[#0F172A] flex items-center gap-1.5">
              <Bot size={16} className="text-purple-600" />
              ATS Evaluation Index
            </h4>
            <div className="flex items-center gap-4">
              <div className="text-center bg-[#F8FAFC] border border-[#E2E8F0] px-4 py-2 rounded-xl flex-shrink-0">
                <span className="text-lg font-black text-[#0F172A]">{atsScore}%</span>
                <p className="text-[8px] text-[#64748B] font-bold mt-0.5 uppercase">ATS Score</p>
              </div>
              <p className="text-xs text-[#64748B] leading-relaxed">
                Candidate profile matches requirements for this position. Recommended for immediate fast-track evaluation.
              </p>
            </div>
          </div>

          {/* Recruiter notes field */}
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 shadow-sm space-y-3">
            <h4 className="font-bold text-sm text-[#0F172A]">Recruiter Notes</h4>
            <form onSubmit={handleSaveNotes} className="space-y-3">
              <textarea
                rows={3}
                value={newNote}
                onChange={(e) => setNewNote(e.target.value)}
                placeholder="Add private evaluation notes on the candidate..."
                className="w-full border border-[#E2E8F0] rounded-xl p-3 text-xs text-[#0F172A] placeholder-[#94A3B8] focus:outline-none focus:border-blue-500 bg-white"
              />
              <button
                type="submit"
                disabled={noteSaving}
                className="bg-slate-800 hover:bg-slate-900 text-white font-bold text-xs px-3.5 py-2 rounded-xl cursor-pointer w-full text-center disabled:opacity-50 transition-colors"
              >
                {noteSaving ? 'Saving...' : 'Save Private Notes'}
              </button>
            </form>
          </div>
        </div>
      </div>

      {/* Status Change Modal */}
      <StatusChangeModal
        isOpen={isStatusModalOpen}
        applicant={applicant}
        onClose={() => setIsStatusModalOpen(false)}
        onConfirm={async (appId, newSt, auditNote) => {
          const res = await onStatusChange(newSt, auditNote);
          if (res.success) {
            setFeedback({
              type: 'success',
              message: `Application status transitioned to ${newSt} successfully.`,
            });
          }
          return res;
        }}
      />
    </div>
  );
}
