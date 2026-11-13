'use client';

import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  X,
  Send,
  FileText,
  CheckCircle2,
  AlertCircle,
  AlertTriangle,
  Loader2,
  Lock,
  ArrowRight,
  Upload,
} from 'lucide-react';
import Link from 'next/link';
import { useAuth } from '@/hooks/useAuth';
import { ApplicationService } from '@/services/application.service';
import { CandidateResumeService } from '@/services/resume.service';
import { BackendResume } from '@/types/resume';

interface ApplyModalProps {
  isOpen: boolean;
  onClose: () => void;
  jobId: string;
  jobTitle: string;
  company: string;
  logo?: string;
  logoColor?: string;
  onSuccess?: () => void;
}

const MAX_COVER_LETTER_LENGTH = 5000;

export default function ApplyModal({
  isOpen,
  onClose,
  jobId,
  jobTitle,
  company,
  logo,
  logoColor = 'bg-blue-600',
  onSuccess,
}: ApplyModalProps) {
  const { user, isAuthenticated, loading: authLoading } = useAuth();

  // Form states
  const [resumes, setResumes] = useState<BackendResume[]>([]);
  const [loadingResumes, setLoadingResumes] = useState<boolean>(false);
  const [selectedResumeId, setSelectedResumeId] = useState<string | null>(null);
  const [coverLetter, setCoverLetter] = useState<string>('');

  // Submission states
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isDuplicate, setIsDuplicate] = useState<boolean>(false);
  const [isSuccess, setIsSuccess] = useState<boolean>(false);

  const isCandidate = user?.role?.toLowerCase() === 'candidate';
  const coverLetterLength = coverLetter.length;
  const isCoverLetterOverLimit = coverLetterLength > MAX_COVER_LETTER_LENGTH;

  // Load candidate resumes when modal opens
  useEffect(() => {
    let isMounted = true;
    if (isOpen && !authLoading && isAuthenticated && isCandidate) {
      const fetchResumes = async () => {
        setLoadingResumes(true);
        try {
          const data = await CandidateResumeService.getResumes(1, 20);
          if (isMounted) {
            const items = data.items || [];
            setResumes(items);
            const current = items.find((r) => r.is_current) || items[0];
            if (current) {
              setSelectedResumeId(current.id);
            }
          }
        } catch {
          if (isMounted) {
            setResumes([]);
          }
        } finally {
          if (isMounted) {
            setLoadingResumes(false);
          }
        }
      };

      fetchResumes();
    }

    return () => {
      isMounted = false;
    };
  }, [isOpen, authLoading, isAuthenticated, isCandidate]);

  if (!isOpen) return null;

  const handleClose = () => {
    if (!isSubmitting) {
      setSubmitError(null);
      setIsDuplicate(false);
      setIsSuccess(false);
      onClose();
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSubmitting || isCoverLetterOverLimit || !isCandidate) return;

    setIsSubmitting(true);
    setSubmitError(null);
    setIsDuplicate(false);

    try {
      await ApplicationService.submitApplication(jobId, {
        resume_id: selectedResumeId || null,
        cover_letter: coverLetter.trim() || null,
      });

      setIsSuccess(true);
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent('application-submitted', { detail: { jobId } }));
      }
      onSuccess?.();
    } catch (err: unknown) {
      const errorObj = err as { status?: number; message?: string };
      const status = errorObj?.status;
      const message = errorObj?.message || 'Failed to submit application. Please try again.';

      if (status === 409 || message.toLowerCase().includes('already applied')) {
        setIsDuplicate(true);
        setSubmitError('You have already submitted an application for this position.');
      } else {
        setSubmitError(message);
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 overflow-y-auto">
        {/* Backdrop */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 0.5 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs"
          onClick={handleClose}
        />

        {/* Modal Window */}
        <motion.div
          initial={{ scale: 0.95, opacity: 0, y: 10 }}
          animate={{ scale: 1, opacity: 1, y: 0 }}
          exit={{ scale: 0.95, opacity: 0, y: 10 }}
          transition={{ duration: 0.2 }}
          className="bg-white rounded-3xl border border-[#E2E8F0] shadow-2xl p-6 sm:p-7 max-w-xl w-full relative z-[110] text-left space-y-5 my-8 max-h-[90vh] overflow-y-auto"
        >
          {/* Header */}
          <div className="flex items-start justify-between border-b border-[#F1F5F9] pb-4">
            <div className="flex items-center gap-3">
              <div
                className={`w-12 h-12 rounded-2xl ${logoColor} flex items-center justify-center text-white font-bold text-lg shadow-sm flex-shrink-0`}
              >
                {logo || company.charAt(0).toUpperCase()}
              </div>
              <div>
                <h3 className="font-bold text-[#0F172A] text-lg leading-snug">
                  Apply for {jobTitle}
                </h3>
                <p className="text-xs text-[#64748B] font-medium">{company}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleClose}
              disabled={isSubmitting}
              className="p-1.5 rounded-xl hover:bg-slate-100 text-slate-400 hover:text-slate-600 transition-colors cursor-pointer disabled:opacity-50"
              title="Close"
            >
              <X size={18} />
            </button>
          </div>

          {/* Condition 0: Auth Loading State */}
          {authLoading ? (
            <div className="py-12 space-y-3 text-center flex flex-col items-center justify-center">
              <Loader2 size={28} className="animate-spin text-blue-600" />
              <p className="text-xs text-[#64748B] font-medium">Checking authentication status...</p>
            </div>
          ) : !isAuthenticated ? (
            /* Condition 1: Unauthenticated */
            <div className="py-6 space-y-4 text-center">
              <div className="w-12 h-12 rounded-full bg-blue-50 text-blue-600 flex items-center justify-center mx-auto">
                <Lock size={22} />
              </div>
              <div className="space-y-1">
                <h4 className="font-bold text-[#0F172A] text-base">Sign In Required</h4>
                <p className="text-xs text-[#64748B] max-w-sm mx-auto">
                  You need to be signed in as a candidate to apply for positions on TalentAI.
                </p>
              </div>
              <div className="flex items-center justify-center gap-3 pt-2">
                <Link
                  href={`/login?redirect=/jobs/${jobId}`}
                  className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs transition-colors inline-flex items-center gap-1.5 cursor-pointer shadow-sm"
                >
                  Log In to Apply
                  <ArrowRight size={13} />
                </Link>
                <Link
                  href={`/register?role=candidate`}
                  className="px-5 py-2.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-[#0F172A] font-bold text-xs transition-colors cursor-pointer"
                >
                  Create Candidate Account
                </Link>
              </div>
            </div>
          ) : !isCandidate ? (
            /* Condition 2: Authenticated but not a candidate */
            <div className="py-6 space-y-4 text-center">
              <div className="w-12 h-12 rounded-full bg-amber-50 text-amber-600 flex items-center justify-center mx-auto">
                <AlertTriangle size={22} />
              </div>
              <div className="space-y-1">
                <h4 className="font-bold text-[#0F172A] text-base">Candidate Account Required</h4>
                <p className="text-xs text-[#64748B] max-w-sm mx-auto">
                  Only candidate accounts can submit applications. Your current account role is{' '}
                  <span className="font-semibold capitalize text-[#0F172A]">{user?.role}</span>.
                </p>
              </div>
              <div className="pt-2">
                <button
                  type="button"
                  onClick={handleClose}
                  className="px-5 py-2.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-[#0F172A] font-bold text-xs transition-colors cursor-pointer"
                >
                  Close
                </button>
              </div>
            </div>
          ) : isSuccess ? (
            /* Condition 3: Success Screen */
            <div className="py-6 space-y-5 text-center">
              <div className="w-14 h-14 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center mx-auto shadow-sm">
                <CheckCircle2 size={30} />
              </div>
              <div className="space-y-1.5">
                <h4 className="font-bold text-[#0F172A] text-lg">Application Submitted!</h4>
                <p className="text-xs text-[#64748B] max-w-md mx-auto leading-relaxed">
                  Your application for <span className="font-semibold text-[#0F172A]">{jobTitle}</span> at{' '}
                  <span className="font-semibold text-[#0F172A]">{company}</span> has been sent to the hiring team.
                </p>
              </div>
              <div className="flex items-center justify-center gap-3 pt-2">
                <Link
                  href="/candidate/applications"
                  className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs transition-colors inline-flex items-center gap-1.5 cursor-pointer shadow-sm"
                >
                  View My Applications
                  <ArrowRight size={13} />
                </Link>
                <button
                  type="button"
                  onClick={handleClose}
                  className="px-5 py-2.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-[#0F172A] font-bold text-xs transition-colors cursor-pointer"
                >
                  Done
                </button>
              </div>
            </div>
          ) : (
            /* Condition 4: Application Form */
            <form onSubmit={handleSubmit} className="space-y-5">
              {/* Feedback Alert Banners */}
              {submitError && (
                <div
                  className={`p-3.5 rounded-2xl border text-xs flex items-start gap-2.5 leading-relaxed ${
                    isDuplicate
                      ? 'bg-amber-50 border-amber-200 text-amber-800'
                      : 'bg-red-50 border-red-200 text-red-700'
                  }`}
                >
                  {isDuplicate ? (
                    <AlertTriangle size={16} className="text-amber-600 flex-shrink-0 mt-0.5" />
                  ) : (
                    <AlertCircle size={16} className="text-red-600 flex-shrink-0 mt-0.5" />
                  )}
                  <div className="space-y-1">
                    <p className="font-semibold">{submitError}</p>
                    {isDuplicate && (
                      <Link
                        href="/candidate/applications"
                        className="inline-flex items-center gap-1 font-bold text-blue-700 hover:underline mt-1"
                      >
                        Track your application in Applications Dashboard
                        <ArrowRight size={11} />
                      </Link>
                    )}
                  </div>
                </div>
              )}

              {/* Resume Selection */}
              <div className="space-y-2.5">
                <div className="flex items-center justify-between">
                  <label className="text-xs font-bold text-[#0F172A] flex items-center gap-1.5">
                    <FileText size={14} className="text-blue-600" />
                    Select Resume
                  </label>
                  <Link
                    href="/candidate/resume"
                    className="text-[11px] text-blue-600 hover:text-blue-700 font-semibold inline-flex items-center gap-1"
                  >
                    <Upload size={11} />
                    Upload new
                  </Link>
                </div>

                {loadingResumes ? (
                  <div className="p-4 rounded-2xl border border-slate-200 bg-slate-50/50 flex items-center justify-center gap-2 text-xs text-slate-500">
                    <Loader2 size={14} className="animate-spin text-blue-600" />
                    Loading your resumes...
                  </div>
                ) : resumes.length > 0 ? (
                  <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
                    {resumes.map((res) => {
                      const isSelected = selectedResumeId === res.id;
                      return (
                        <label
                          key={res.id}
                          className={`flex items-center justify-between p-3 rounded-2xl border cursor-pointer transition-all text-xs ${
                            isSelected
                              ? 'border-blue-600 bg-blue-50/40 ring-1 ring-blue-600 shadow-xs'
                              : 'border-[#E2E8F0] hover:border-slate-300 hover:bg-slate-50/50'
                          }`}
                        >
                          <div className="flex items-center gap-2.5 min-w-0">
                            <input
                              type="radio"
                              name="selectedResume"
                              value={res.id}
                              checked={isSelected}
                              onChange={() => setSelectedResumeId(res.id)}
                              className="text-blue-600 focus:ring-blue-500"
                            />
                            <div className="truncate">
                              <p className="font-semibold text-[#0F172A] truncate">
                                {res.original_filename}
                              </p>
                              <p className="text-[10px] text-[#64748B]">
                                v{res.version}.0 · Uploaded{' '}
                                {res.uploaded_at ? new Date(res.uploaded_at).toLocaleDateString() : 'Recently'}
                              </p>
                            </div>
                          </div>
                          {res.is_current && (
                            <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 flex-shrink-0">
                              Current
                            </span>
                          )}
                        </label>
                      );
                    })}

                    {/* Option to apply without resume */}
                    <label
                      className={`flex items-center gap-2.5 p-3 rounded-2xl border cursor-pointer transition-all text-xs ${
                        selectedResumeId === null
                          ? 'border-blue-600 bg-blue-50/40 ring-1 ring-blue-600'
                          : 'border-[#E2E8F0] hover:border-slate-300'
                      }`}
                    >
                      <input
                        type="radio"
                        name="selectedResume"
                        value=""
                        checked={selectedResumeId === null}
                        onChange={() => setSelectedResumeId(null)}
                        className="text-blue-600 focus:ring-blue-500"
                      />
                      <span className="text-[#64748B] font-medium">
                        Apply with profile details only (no resume attached)
                      </span>
                    </label>
                  </div>
                ) : (
                  <div className="p-4 rounded-2xl border border-slate-200 bg-slate-50/60 space-y-2 text-center text-xs">
                    <p className="text-[#64748B]">
                      No uploaded resumes found on your profile. You can apply with your candidate profile or upload a resume.
                    </p>
                    <Link
                      href="/candidate/resume"
                      className="inline-flex items-center gap-1.5 text-xs font-bold text-blue-600 hover:text-blue-700"
                    >
                      <Upload size={12} />
                      Go to Resume Management
                    </Link>
                  </div>
                )}
              </div>

              {/* Cover Letter Input */}
              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <label htmlFor="cover-letter" className="text-xs font-bold text-[#0F172A]">
                    Cover Letter <span className="text-slate-400 font-normal">(Optional)</span>
                  </label>
                  <span
                    className={`text-[10px] font-mono ${
                      isCoverLetterOverLimit
                        ? 'text-red-600 font-bold'
                        : coverLetterLength > 4500
                        ? 'text-amber-600 font-bold'
                        : 'text-slate-400'
                    }`}
                  >
                    {coverLetterLength} / {MAX_COVER_LETTER_LENGTH}
                  </span>
                </div>

                <textarea
                  id="cover-letter"
                  rows={5}
                  value={coverLetter}
                  onChange={(e) => setCoverLetter(e.target.value)}
                  placeholder="Introduce yourself and explain why you would be an exceptional fit for this role..."
                  className={`w-full text-xs text-[#0F172A] p-3 rounded-2xl border transition-all resize-y outline-hidden ${
                    isCoverLetterOverLimit
                      ? 'border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100'
                      : 'border-[#E2E8F0] focus:border-blue-600 focus:ring-2 focus:ring-blue-50'
                  }`}
                />

                {isCoverLetterOverLimit && (
                  <p className="text-[11px] text-red-600 font-medium flex items-center gap-1">
                    <AlertCircle size={12} />
                    Cover letter cannot exceed {MAX_COVER_LETTER_LENGTH} characters ({coverLetterLength - MAX_COVER_LETTER_LENGTH} characters over limit).
                  </p>
                )}
              </div>

              {/* Actions */}
              <div className="flex items-center justify-end gap-3 pt-2 border-t border-[#F1F5F9]">
                <button
                  type="button"
                  onClick={handleClose}
                  disabled={isSubmitting}
                  className="px-4 py-2.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-700 font-semibold text-xs transition-colors cursor-pointer disabled:opacity-50"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  disabled={isSubmitting || isCoverLetterOverLimit || isDuplicate}
                  className={`px-5 py-2.5 rounded-xl text-xs font-bold transition-all inline-flex items-center justify-center gap-2 shadow-sm cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed ${
                    isDuplicate
                      ? 'bg-slate-200 text-slate-500 border border-slate-300'
                      : 'bg-blue-600 text-white hover:bg-blue-700'
                  }`}
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 size={13} className="animate-spin" />
                      Submitting...
                    </>
                  ) : isDuplicate ? (
                    <>
                      <CheckCircle2 size={13} />
                      Already Applied
                    </>
                  ) : (
                    <>
                      <Send size={13} />
                      Submit Application
                    </>
                  )}
                </button>
              </div>
            </form>
          )}
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
