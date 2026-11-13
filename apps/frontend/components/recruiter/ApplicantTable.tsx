'use client';

import React from 'react';
import Link from 'next/link';
import { Applicant } from '@/types/applicant';
import { Eye, Check, X, FileText } from 'lucide-react';

interface ApplicantTableProps {
  applicants: Applicant[];
  onAdvance?: (id: string, targetStatus: string) => void;
  onReject?: (id: string) => void;
  onOpenStatusModal?: (applicant: Applicant) => void;
}

export default function ApplicantTable({
  applicants,
  onAdvance,
  onReject,
  onOpenStatusModal,
}: ApplicantTableProps) {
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

  const isTerminal = (status: string) => {
    const s = (status || '').toUpperCase();
    return s === 'REJECTED' || s === 'HIRED' || s === 'WITHDRAWN';
  };

  return (
    <div className="bg-white rounded-2xl border border-[#E2E8F0] overflow-hidden shadow-sm text-left">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-xs font-bold text-[#64748B] uppercase tracking-wider">
            <tr>
              <th className="px-5 py-3.5">Candidate</th>
              <th className="px-5 py-3.5">Job Posting</th>
              <th className="px-5 py-3.5">ATS Match</th>
              <th className="px-5 py-3.5">Applied Date</th>
              <th className="px-5 py-3.5">Status</th>
              <th className="px-5 py-3.5 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F1F5F9] text-xs sm:text-sm">
            {applicants.map((app) => (
              <tr key={app.id} className="hover:bg-[#F8FAFC]/60 transition-colors">
                {/* Candidate Information */}
                <td className="px-5 py-4">
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-full bg-blue-600 text-white font-bold flex items-center justify-center text-xs flex-shrink-0 shadow-xs">
                      {(app.name || 'Candidate')
                        .split(' ')
                        .filter(Boolean)
                        .map((n) => n[0])
                        .join('')
                        .substring(0, 2)
                        .toUpperCase() || 'CA'}
                    </div>
                    <div>
                      <Link
                        href={`/recruiter/applicants/${app.id}`}
                        className="font-bold text-[#0F172A] hover:text-blue-600 transition-colors block"
                      >
                        {app.name || 'Name unavailable'}
                      </Link>
                      {app.email && <p className="text-[11px] text-[#64748B] font-medium">{app.email}</p>}
                      {app.resumeId ? (
                        <span className="inline-flex items-center gap-1 text-[10px] text-blue-700 bg-blue-50 border border-blue-200 px-1.5 py-0.2 rounded mt-0.5 font-semibold">
                          <FileText size={10} />
                          {app.resumeName || 'Resume Attached'}
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[10px] text-slate-500 bg-slate-50 border border-slate-200 px-1.5 py-0.2 rounded mt-0.5 font-medium">
                          Resume not attached
                        </span>
                      )}
                    </div>
                  </div>
                </td>

                {/* Job Position */}
                <td className="px-5 py-4 font-semibold text-slate-700">
                  <span className="line-clamp-1">{app.jobTitle}</span>
                </td>

                {/* ATS Match Gauge */}
                <td className="px-5 py-4">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-[#0F172A]">{app.atsScore}%</span>
                    <div className="w-14 h-1.5 bg-[#E2E8F0] rounded-full overflow-hidden hidden sm:block">
                      <div
                        className="h-full bg-blue-600 rounded-full"
                        style={{ width: `${app.atsScore}%` }}
                      />
                    </div>
                  </div>
                </td>

                {/* Applied Date */}
                <td className="px-5 py-4 text-slate-500 font-medium whitespace-nowrap text-xs">
                  {app.appliedDate || 'Recent'}
                </td>

                {/* Status Badge */}
                <td className="px-5 py-4">
                  <span
                    className={`text-[10px] font-bold px-2.5 py-1 rounded-full border uppercase tracking-wider inline-block ${getStatusColor(
                      app.status
                    )}`}
                  >
                    {app.status}
                  </span>
                </td>

                {/* Actions */}
                <td className="px-5 py-4 text-right">
                  <div className="flex items-center justify-end gap-1.5">
                    <Link
                      href={`/recruiter/applicants/${app.id}`}
                      className="p-1.5 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-colors cursor-pointer inline-flex items-center"
                      title="View applicant evaluation profile"
                    >
                      <Eye size={15} />
                    </Link>

                    {onOpenStatusModal && !isTerminal(app.status) && (
                      <button
                        type="button"
                        onClick={() => onOpenStatusModal(app)}
                        className="px-2.5 py-1 text-xs font-bold text-blue-700 bg-blue-50 border border-blue-200 hover:bg-blue-100 rounded-lg transition-colors cursor-pointer"
                        title="Update status with optional audit note"
                      >
                        Change Status
                      </button>
                    )}

                    {!onOpenStatusModal && app.status === 'Applied' && onAdvance && onReject && (
                      <>
                        <button
                          type="button"
                          onClick={() => onAdvance(app.id, 'Screening')}
                          className="p-1.5 text-slate-400 hover:text-emerald-600 hover:bg-emerald-50 rounded-lg transition-colors cursor-pointer"
                          title="Advance to Screening"
                        >
                          <Check size={15} />
                        </button>
                        <button
                          type="button"
                          onClick={() => onReject(app.id)}
                          className="p-1.5 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors cursor-pointer"
                          title="Reject candidate"
                        >
                          <X size={15} />
                        </button>
                      </>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
