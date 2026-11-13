'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { useApplicants } from '@/hooks/useApplicants';
import { useAuth } from '@/hooks/useAuth';
import { RecruiterJobsService } from '@/services/jobs.service';
import { RecruiterJob } from '@/types/job';
import { Applicant } from '@/types/applicant';
import ApplicantTable from '@/components/recruiter/ApplicantTable';
import StatusChangeModal from '@/components/recruiter/StatusChangeModal';
import Pagination from '@/components/jobs/Pagination';
import {
  Loader2,
  Search,
  Briefcase,
  Lock,
  AlertTriangle,
  AlertCircle,
  CheckCircle2,
  ArrowRight,
  RefreshCw,
} from 'lucide-react';

export default function RecruiterApplicantsListPage() {
  const { user, isAuthenticated, loading: authLoading } = useAuth();

  const [companyJobs, setCompanyJobs] = useState<RecruiterJob[]>([]);

  const {
    applicants,
    loading,
    error,
    search,
    setSearch,
    status,
    setStatus,
    experience,
    setExperience,
    atsMin,
    setAtsMin,
    selectedJobId,
    setSelectedJobId,
    sortBy,
    setSortBy,
    currentPage,
    setCurrentPage,
    totalPages,
    totalCount,
    updateStatus,
    refetch,
  } = useApplicants();

  const [statusModalApp, setStatusModalApp] = useState<Applicant | null>(null);
  const [feedback, setFeedback] = useState<{
    type: 'success' | 'error';
    message: string;
  } | null>(null);

  // Load recruiter's company jobs for job-specific applicant filtering
  useEffect(() => {
    let isMounted = true;
    (async () => {
      try {
        const jobs = await RecruiterJobsService.getJobs();
        if (isMounted) setCompanyJobs(jobs);
      } catch {
        // non-fatal
      }
    })();
    return () => {
      isMounted = false;
    };
  }, []);

  // Dismiss feedback after 6 seconds
  useEffect(() => {
    if (feedback) {
      const timer = setTimeout(() => {
        setFeedback(null);
      }, 6000);
      return () => clearTimeout(timer);
    }
  }, [feedback]);

  // Auth loading — wait for session to resolve before any auth decisions
  if (authLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <Loader2 className="animate-spin text-blue-600" size={32} />
        <p className="text-sm font-semibold text-[#64748B]">Loading applicant pipelines...</p>
      </div>
    );
  }

  // Authentication check — only evaluated after authLoading is false
  if (!isAuthenticated) {
    return (
      <div className="p-8 text-center max-w-md mx-auto space-y-4 mt-12 bg-white rounded-3xl border border-[#E2E8F0] shadow-sm">
        <div className="w-14 h-14 rounded-full bg-blue-50 text-blue-600 flex items-center justify-center mx-auto">
          <Lock size={26} />
        </div>
        <div className="space-y-1.5">
          <h2 className="text-lg font-bold text-[#0F172A]">Authentication Required</h2>
          <p className="text-xs text-[#64748B] leading-relaxed">
            Your recruiter session has expired or you are not logged in. Please sign in to manage applicants.
          </p>
        </div>
        <div className="pt-2">
          <Link
            href="/login?redirect=/recruiter/applicants"
            className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs transition-colors inline-flex items-center gap-1.5 cursor-pointer shadow-sm"
          >
            Log In as Recruiter
            <ArrowRight size={13} />
          </Link>
        </div>
      </div>
    );
  }

  // Role check: recruiter or admin (case-insensitive for resilience)
  const userRole = user?.role?.toLowerCase();
  const isRecruiterOrAdmin = userRole === 'recruiter' || userRole === 'admin';
  if (user?.role && !isRecruiterOrAdmin) {
    return (
      <div className="p-8 text-center max-w-md mx-auto space-y-4 mt-12 bg-white rounded-3xl border border-[#E2E8F0] shadow-sm">
        <div className="w-14 h-14 rounded-full bg-amber-50 text-amber-600 flex items-center justify-center mx-auto">
          <AlertTriangle size={26} />
        </div>
        <div className="space-y-1.5">
          <h2 className="text-lg font-bold text-[#0F172A]">Recruiter Account Required</h2>
          <p className="text-xs text-[#64748B] leading-relaxed">
            This dashboard is restricted to authorized hiring managers and recruiters. You are logged in with a{' '}
            <span className="font-semibold capitalize text-[#0F172A]">{user.role}</span> account.
          </p>
        </div>
        <div className="pt-2">
          <Link
            href="/candidate"
            className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs transition-colors inline-flex items-center gap-1.5 cursor-pointer shadow-sm"
          >
            Go to Candidate Portal
            <ArrowRight size={13} />
          </Link>
        </div>
      </div>
    );
  }

  // Data loading — auth is resolved, show spinner while applicants load
  if (loading && applicants.length === 0 && !error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <Loader2 className="animate-spin text-blue-600" size={32} />
        <p className="text-sm font-semibold text-[#64748B]">Loading applicant pipelines...</p>
      </div>
    );
  }

  // Error state with retry
  if (error && applicants.length === 0) {
    return (
      <div className="p-8 text-center max-w-md mx-auto space-y-4 mt-12 bg-white rounded-3xl border border-red-200 shadow-sm">
        <div className="w-14 h-14 rounded-full bg-red-50 text-red-600 flex items-center justify-center mx-auto">
          <AlertCircle size={26} />
        </div>
        <div className="space-y-1.5">
          <h2 className="text-lg font-bold text-[#0F172A]">Error Loading Applicants</h2>
          <p className="text-xs text-[#64748B]">{error}</p>
        </div>
        <div className="pt-2">
          <button
            type="button"
            onClick={() => refetch()}
            className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs transition-colors inline-flex items-center gap-1.5 cursor-pointer shadow-sm"
          >
            <RefreshCw size={13} />
            Retry
          </button>
        </div>
      </div>
    );
  }

  const handleStatusChangeSubmit = async (id: string, targetStatus: string, note?: string) => {
    const res = await updateStatus(id, targetStatus, note);
    if (res.success) {
      setFeedback({
        type: 'success',
        message: `Application status updated to ${targetStatus} successfully.`,
      });
      refetch();
    } else {
      setFeedback({
        type: 'error',
        message: res.error || 'Failed to update application status.',
      });
    }
    return res;
  };

  return (
    <div className="p-6 space-y-6 max-w-6xl mx-auto text-[#0F172A]">
      {/* Toast feedback */}
      {feedback && (
        <div
          className={`p-4 rounded-2xl border text-xs font-semibold flex items-center justify-between gap-3 shadow-xs transition-all ${
            feedback.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-800'
          }`}
        >
          <div className="flex items-center gap-2">
            {feedback.type === 'success' ? (
              <CheckCircle2 size={16} className="text-emerald-600 flex-shrink-0" />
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

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 text-left">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-[#0F172A]">Applicant Management</h1>
          <p className="text-xs sm:text-sm text-[#64748B] mt-0.5">
            Review, screen, advance, and evaluate applicants across your company job postings.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => refetch()}
            className="px-3.5 py-2 border border-[#E2E8F0] bg-white hover:bg-slate-50 text-slate-700 text-xs font-bold rounded-xl transition-colors inline-flex items-center gap-1.5 cursor-pointer shadow-2xs"
          >
            <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Filter widgets panel */}
      <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 shadow-sm space-y-4">
        <div className="flex flex-col md:flex-row gap-3">
          {/* Keyword Search */}
          <div className="flex-1 relative">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#94A3B8]" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by candidate name, email, or skill keywords..."
              className="w-full pl-9 pr-3 py-2.5 border border-[#E2E8F0] rounded-xl text-sm text-[#0F172A] placeholder-[#94A3B8] focus:outline-none focus:border-blue-500 bg-white"
            />
          </div>

          {/* Job Filter selector */}
          <div className="w-full md:w-64">
            <select
              value={selectedJobId}
              onChange={(e) => {
                setSelectedJobId(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full px-3 py-2.5 border border-[#E2E8F0] rounded-xl text-xs sm:text-sm text-[#0F172A] bg-white focus:outline-none focus:border-blue-500 cursor-pointer"
            >
              <option value="">All Company Jobs</option>
              {companyJobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.role} ({j.department})
                </option>
              ))}
            </select>
          </div>

          {/* Sorting */}
          <div className="w-full md:w-48">
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as 'newest' | 'oldest' | 'ats-desc' | 'ats-asc')}
              className="w-full px-3 py-2.5 border border-[#E2E8F0] rounded-xl text-xs sm:text-sm text-[#0F172A] bg-white focus:outline-none focus:border-blue-500 cursor-pointer"
            >
              <option value="newest">Newest Applied</option>
              <option value="oldest">Oldest Applied</option>
              <option value="ats-desc">Highest ATS Match</option>
              <option value="ats-asc">Lowest ATS Match</option>
            </select>
          </div>
        </div>

        {/* Dropdowns secondary filters */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 pt-3 border-t border-[#F1F5F9] items-center text-left">
          <div>
            <label className="block text-[10px] font-bold text-[#64748B] mb-1.5 uppercase tracking-wide">
              Status Stage
            </label>
            <select
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full px-3 py-2 border border-[#E2E8F0] rounded-xl text-xs text-[#0F172A] bg-white focus:outline-none focus:border-blue-500 cursor-pointer"
            >
              <option value="">All Statuses</option>
              <option value="applied">Applied</option>
              <option value="screening">Screening</option>
              <option value="shortlisted">Shortlisted</option>
              <option value="interview">Interview Scheduled</option>
              <option value="offer">Offer Sent</option>
              <option value="hired">Hired</option>
              <option value="rejected">Rejected</option>
              <option value="withdrawn">Withdrawn</option>
            </select>
          </div>

          <div>
            <label className="block text-[10px] font-bold text-[#64748B] mb-1.5 uppercase tracking-wide">
              Experience Level
            </label>
            <select
              value={experience}
              onChange={(e) => setExperience(e.target.value)}
              className="w-full px-3 py-2 border border-[#E2E8F0] rounded-xl text-xs text-[#0F172A] bg-white focus:outline-none focus:border-blue-500 cursor-pointer"
            >
              <option value="">All Experience Ranges</option>
              <option value="4 years">4+ years</option>
              <option value="6 years">6+ years</option>
              <option value="8 years">8+ years</option>
            </select>
          </div>

          <div>
            <label className="block text-[10px] font-bold text-[#64748B] mb-1.5 uppercase tracking-wide">
              Min ATS Score
            </label>
            <select
              value={atsMin || ''}
              onChange={(e) => setAtsMin(parseInt(e.target.value) || 0)}
              className="w-full px-3 py-2 border border-[#E2E8F0] rounded-xl text-xs text-[#0F172A] bg-white focus:outline-none focus:border-blue-500 cursor-pointer"
            >
              <option value="">No Minimum</option>
              <option value="70">70% & above</option>
              <option value="80">80% & above</option>
              <option value="90">90% & above</option>
            </select>
          </div>
        </div>
      </div>

      {/* Main Table & List */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-bold text-sm text-[#0F172A] uppercase tracking-wide text-left">
            Applicants {totalCount > 0 ? `(${totalCount})` : ''}
          </h2>
          {loading && (
            <div className="flex items-center gap-1.5 text-xs text-blue-600 font-semibold">
              <Loader2 size={13} className="animate-spin" />
              <span>Updating...</span>
            </div>
          )}
        </div>

        {applicants.length === 0 ? (
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-12 text-center shadow-sm">
            <div className="w-12 h-12 rounded-full bg-slate-100 text-slate-500 flex items-center justify-center mx-auto mb-3">
              <Briefcase size={22} />
            </div>
            <h3 className="text-sm font-bold text-[#0F172A]">No applicants found</h3>
            <p className="text-xs text-[#64748B] mt-1 max-w-sm mx-auto">
              No candidate applications match the selected job, status, or search filters.
            </p>
          </div>
        ) : (
          <ApplicantTable
            applicants={applicants}
            onOpenStatusModal={(app) => setStatusModalApp(app)}
          />
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <Pagination
            currentPage={currentPage}
            totalPages={totalPages}
            totalCount={totalCount}
            onPageChange={setCurrentPage}
          />
        )}
      </div>

      {/* Status Transition Modal */}
      <StatusChangeModal
        isOpen={!!statusModalApp}
        applicant={statusModalApp}
        onClose={() => setStatusModalApp(null)}
        onConfirm={handleStatusChangeSubmit}
      />
    </div>
  );
}
