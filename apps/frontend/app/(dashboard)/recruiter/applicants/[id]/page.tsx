'use client';

import React, { use } from 'react';
import { useApplicant } from '@/hooks/useApplicant';
import { useAuth } from '@/hooks/useAuth';
import ApplicantProfile from '@/components/recruiter/ApplicantProfile';
import { Loader2, ArrowLeft, Lock, AlertTriangle, ArrowRight } from 'lucide-react';
import Link from 'next/link';

interface RecruiterApplicantDetailPageProps {
  params: Promise<{ id: string }>;
}

export default function RecruiterApplicantDetailPage({ params }: RecruiterApplicantDetailPageProps) {
  const { id } = use(params);
  const { user, loading: authLoading, isAuthenticated } = useAuth();
  const { applicant, loading, error, updateStatus, addNotes } = useApplicant(id);

  // Auth loading — wait for session to resolve
  if (authLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <Loader2 className="animate-spin text-blue-600" size={32} />
        <p className="text-sm font-semibold text-[#64748B]">Loading candidate file details...</p>
      </div>
    );
  }

  // Authentication check
  if (!isAuthenticated) {
    return (
      <div className="p-8 text-center max-w-md mx-auto space-y-4 mt-12 bg-white rounded-3xl border border-[#E2E8F0] shadow-sm">
        <div className="w-14 h-14 rounded-full bg-blue-50 text-blue-600 flex items-center justify-center mx-auto">
          <Lock size={26} />
        </div>
        <div className="space-y-1.5">
          <h2 className="text-lg font-bold text-[#0F172A]">Authentication Required</h2>
          <p className="text-xs text-[#64748B] leading-relaxed">
            Your recruiter session has expired or you are not logged in. Please sign in to view applicant details.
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

  // Role check: recruiter or admin (case-insensitive)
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
            This page is restricted to authorized recruiters. You are logged in with a{' '}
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

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <Loader2 className="animate-spin text-blue-600" size={32} />
        <p className="text-sm font-semibold text-[#64748B]">Loading candidate file details...</p>
      </div>
    );
  }

  if (error || !applicant) {
    return (
      <div className="p-6 text-center max-w-md mx-auto space-y-3 mt-12">
        <h3 className="text-red-500 font-bold text-lg">Candidate Profile Not Found</h3>
        <p className="text-sm text-[#64748B]">{error || 'Failed to retrieve record'}</p>
        <Link href="/recruiter/applicants" className="inline-block bg-blue-600 text-white px-4 py-2 rounded-xl text-xs font-semibold">
          Return to pipelines
        </Link>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6">
      <div className="flex items-center gap-3 text-left">
        <Link href="/recruiter/applicants" className="text-slate-400 hover:text-[#0F172A] cursor-pointer">
          <ArrowLeft size={18} />
        </Link>
        <h2 className="text-lg font-bold">Candidate Evaluation Workspace</h2>
      </div>

      <ApplicantProfile
        applicant={applicant}
        onStatusChange={updateStatus}
        onAddNote={addNotes}
      />
    </div>
  );
}
