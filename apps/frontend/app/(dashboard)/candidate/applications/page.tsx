'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { useApplications } from '@/hooks/useApplications';
import { useAuth } from '@/hooks/useAuth';
import ApplicationsHeader from '@/components/applications/ApplicationsHeader';
import StatsCards from '@/components/applications/StatsCards';
import SearchFilterBar from '@/components/applications/SearchFilterBar';
import ApplicationCard from '@/components/applications/ApplicationCard';
import EmptyApplications from '@/components/applications/EmptyApplications';
import ApplicationAnalytics from '@/components/applications/ApplicationAnalytics';
import WithdrawDialog from '@/components/applications/WithdrawDialog';
import Pagination from '@/components/jobs/Pagination';
import {
  Loader2,
  Lock,
  AlertTriangle,
  AlertCircle,
  CheckCircle2,
  ArrowRight,
  RefreshCw,
} from 'lucide-react';

const PAGE_SIZE = 10;

export default function CandidateApplicationsPage() {
  const { user, isAuthenticated, loading: authLoading } = useAuth();

  const {
    applications,
    rawApplications,
    analytics,
    loading,
    error,
    filters,
    sortBy,
    setSortBy,
    updateFilter,
    resetFilters,
    archive,
    restore,
    withdraw,
    refetch,
  } = useApplications();

  const [showArchived, setShowArchived] = useState<boolean>(false);
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [isWithdrawOpen, setIsWithdrawOpen] = useState<boolean>(false);
  const [selectedWithdrawId, setSelectedWithdrawId] = useState<string | null>(null);
  const [actionFeedback, setActionFeedback] = useState<{
    type: 'success' | 'error';
    message: string;
  } | null>(null);

  // Split into active and archived lists
  const activeApps = applications.filter((a) => !a.archived);
  const archivedApps = applications.filter((a) => a.archived);
  const displayList = showArchived ? archivedApps : activeApps;

  // Pagination calculation
  const totalCount = displayList.length;
  const totalPages = Math.ceil(totalCount / PAGE_SIZE) || 1;
  const paginatedList = displayList.slice(
    (currentPage - 1) * PAGE_SIZE,
    currentPage * PAGE_SIZE
  );

  // Keep page within bounds when filter or list size changes
  const safeCurrentPage = Math.min(currentPage, totalPages);
  if (safeCurrentPage !== currentPage && totalPages > 0) {
    setCurrentPage(safeCurrentPage);
  }

  // Dismiss action feedback after 6 seconds
  useEffect(() => {
    if (actionFeedback) {
      const timer = setTimeout(() => {
        setActionFeedback(null);
      }, 6000);
      return () => clearTimeout(timer);
    }
  }, [actionFeedback]);

  // Loading state (auth or applications)
  if (authLoading || (loading && applications.length === 0)) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <Loader2 className="animate-spin text-blue-600" size={32} />
        <p className="text-sm font-semibold text-[#64748B]">Loading your applications...</p>
      </div>
    );
  }

  // Condition 1: Expired session / Unauthenticated
  if (!isAuthenticated) {
    return (
      <div className="p-8 text-center max-w-md mx-auto space-y-4 mt-12 bg-white rounded-3xl border border-[#E2E8F0] shadow-sm">
        <div className="w-14 h-14 rounded-full bg-blue-50 text-blue-600 flex items-center justify-center mx-auto">
          <Lock size={26} />
        </div>
        <div className="space-y-1.5">
          <h2 className="text-lg font-bold text-[#0F172A]">Authentication Required</h2>
          <p className="text-xs text-[#64748B] leading-relaxed">
            Your session has expired or you are not signed in. Please log in with your candidate account to view and track your job applications.
          </p>
        </div>
        <div className="pt-2">
          <Link
            href="/login?redirect=/candidate/applications"
            className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs transition-colors inline-flex items-center gap-1.5 cursor-pointer shadow-sm"
          >
            Log In to View Applications
            <ArrowRight size={13} />
          </Link>
        </div>
      </div>
    );
  }

  // Condition 2: Role guard (non-candidate users)
  if (user?.role && user.role !== 'candidate') {
    return (
      <div className="p-8 text-center max-w-md mx-auto space-y-4 mt-12 bg-white rounded-3xl border border-[#E2E8F0] shadow-sm">
        <div className="w-14 h-14 rounded-full bg-amber-50 text-amber-600 flex items-center justify-center mx-auto">
          <AlertTriangle size={26} />
        </div>
        <div className="space-y-1.5">
          <h2 className="text-lg font-bold text-[#0F172A]">Candidate Account Required</h2>
          <p className="text-xs text-[#64748B] leading-relaxed">
            This dashboard displays candidate job applications. You are currently logged in with a{' '}
            <span className="font-semibold capitalize text-[#0F172A]">{user.role}</span> account.
          </p>
        </div>
        <div className="pt-2">
          <Link
            href={user.role === 'recruiter' ? '/recruiter' : '/admin'}
            className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs transition-colors inline-flex items-center gap-1.5 cursor-pointer shadow-sm"
          >
            Go to {user.role === 'recruiter' ? 'Recruiter' : 'Admin'} Dashboard
            <ArrowRight size={13} />
          </Link>
        </div>
      </div>
    );
  }

  // Condition 3: Fetch error state
  if (error && applications.length === 0) {
    return (
      <div className="p-8 text-center max-w-md mx-auto space-y-4 mt-12 bg-white rounded-3xl border border-red-200 shadow-sm">
        <div className="w-14 h-14 rounded-full bg-red-50 text-red-600 flex items-center justify-center mx-auto">
          <AlertCircle size={26} />
        </div>
        <div className="space-y-1.5">
          <h2 className="text-lg font-bold text-[#0F172A]">Error Loading Applications</h2>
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

  const handleOpenWithdraw = (id: string) => {
    setSelectedWithdrawId(id);
    setIsWithdrawOpen(true);
  };

  const handleWithdrawConfirm = async (reason: string) => {
    if (!selectedWithdrawId) return;
    try {
      const success = await withdraw(selectedWithdrawId, reason);
      if (success) {
        setActionFeedback({
          type: 'success',
          message: 'Application has been successfully withdrawn.',
        });
      } else {
        setActionFeedback({
          type: 'error',
          message: 'Unable to withdraw application. Withdrawal is only allowed for Applied or Under Review statuses.',
        });
      }
    } catch (err: unknown) {
      const errObj = err as { message?: string };
      setActionFeedback({
        type: 'error',
        message: errObj?.message || 'Failed to withdraw application.',
      });
    } finally {
      setIsWithdrawOpen(false);
      setSelectedWithdrawId(null);
    }
  };

  const offersCount = rawApplications.filter(
    (a) => a.status === 'Offer Received' || a.status === 'Offer Accepted'
  ).length;

  return (
    <div className="p-6 space-y-6 max-w-5xl mx-auto text-[#0F172A]">
      {/* Action notification feedback */}
      {actionFeedback && (
        <div
          className={`p-4 rounded-2xl border text-xs font-semibold flex items-center justify-between gap-3 shadow-xs transition-all ${
            actionFeedback.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-800'
          }`}
        >
          <div className="flex items-center gap-2">
            {actionFeedback.type === 'success' ? (
              <CheckCircle2 size={16} className="text-emerald-600 flex-shrink-0" />
            ) : (
              <AlertCircle size={16} className="text-red-600 flex-shrink-0" />
            )}
            <span>{actionFeedback.message}</span>
          </div>
          <button
            type="button"
            onClick={() => setActionFeedback(null)}
            className="text-slate-400 hover:text-slate-600 text-xs cursor-pointer font-bold px-2 py-0.5"
          >
            ✕
          </button>
        </div>
      )}

      {/* Header */}
      <ApplicationsHeader totalCount={rawApplications.length} offersCount={offersCount} />

      {/* Stats Counter Blocks */}
      <StatsCards applications={rawApplications.filter((a) => !a.archived)} />

      {/* Analytics Dashboard */}
      {analytics && <ApplicationAnalytics analytics={analytics} />}

      {/* Filters & Sorting */}
      <SearchFilterBar
        filters={filters}
        updateFilter={updateFilter}
        resetFilters={resetFilters}
        sortBy={sortBy}
        setSortBy={setSortBy}
        showArchived={showArchived}
        setShowArchived={setShowArchived}
      />

      {/* Application lists */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-bold text-sm text-[#0F172A] uppercase tracking-wide text-left">
            {showArchived ? 'Archived Applications' : 'Active Applications'} ({totalCount})
          </h2>
          {loading && (
            <div className="flex items-center gap-1.5 text-xs text-blue-600 font-semibold">
              <Loader2 size={13} className="animate-spin" />
              <span>Refreshing...</span>
            </div>
          )}
        </div>

        {displayList.length === 0 ? (
          <EmptyApplications />
        ) : (
          <div className="grid gap-4">
            {paginatedList.map((app) => (
              <ApplicationCard
                key={app.id}
                application={app}
                onArchive={archive}
                onRestore={restore}
                onWithdraw={handleOpenWithdraw}
              />
            ))}
          </div>
        )}

        {/* Pagination controls */}
        {totalPages > 1 && (
          <Pagination
            currentPage={currentPage}
            totalPages={totalPages}
            totalCount={totalCount}
            onPageChange={setCurrentPage}
          />
        )}
      </div>

      {/* Confirmation Dialog before withdrawing */}
      <WithdrawDialog
        isOpen={isWithdrawOpen}
        onClose={() => {
          setIsWithdrawOpen(false);
          setSelectedWithdrawId(null);
        }}
        onConfirm={handleWithdrawConfirm}
      />
    </div>
  );
}
