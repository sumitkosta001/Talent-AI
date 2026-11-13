'use client';

import React, { useState, useEffect } from 'react';
import { Send, CheckCircle2 } from 'lucide-react';
import ApplyModal from './ApplyModal';
import { useApplications } from '@/hooks/useApplications';

interface ApplyButtonProps {
  jobId: string;
  role: string;
  company: string;
  logo?: string;
  logoColor?: string;
  salary?: string;
  location?: string;
  status?: string;
  className?: string;
}

export default function ApplyButton({
  jobId,
  role,
  company,
  logo,
  logoColor,
  status = 'PUBLISHED',
  className = '',
}: ApplyButtonProps) {
  const { isApplied } = useApplications();
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [hasAppliedLocally, setHasAppliedLocally] = useState(false);

  const isClosed = status ? status.toUpperCase() === 'CLOSED' : false;
  const alreadyApplied = hasAppliedLocally || isApplied(jobId);

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const handleAppSubmitted = (e: Event) => {
        const customEvent = e as CustomEvent<{ jobId?: string }>;
        if (customEvent.detail?.jobId === jobId) {
          setHasAppliedLocally(true);
        }
      };
      window.addEventListener('application-submitted', handleAppSubmitted);
      return () => {
        window.removeEventListener('application-submitted', handleAppSubmitted);
      };
    }
  }, [jobId]);

  const handleApply = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (isClosed || alreadyApplied) return;

    setIsModalOpen(true);
  };

  return (
    <>
      <button
        type="button"
        onClick={handleApply}
        disabled={isClosed || alreadyApplied}
        title={
          isClosed
            ? 'This position is closed'
            : alreadyApplied
            ? 'You have already applied for this position'
            : 'Apply for this position'
        }
        className={`inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold transition-all cursor-pointer disabled:cursor-not-allowed ${
          isClosed
            ? 'bg-slate-200 text-slate-500 border border-slate-300 disabled:opacity-60'
            : alreadyApplied
            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold'
            : 'bg-[#2563EB] text-white hover:bg-[#1D4ED8] shadow-xs'
        } ${className}`}
      >
        {isClosed ? (
          <>
            <Send size={13} />
            Position Closed
          </>
        ) : alreadyApplied ? (
          <>
            <CheckCircle2 size={13} className="text-emerald-600" />
            Applied
          </>
        ) : (
          <>
            <Send size={13} />
            Apply Now
          </>
        )}
      </button>

      <ApplyModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        jobId={jobId}
        jobTitle={role}
        company={company}
        logo={logo}
        logoColor={logoColor}
        onSuccess={() => setHasAppliedLocally(true)}
      />
    </>
  );
}

