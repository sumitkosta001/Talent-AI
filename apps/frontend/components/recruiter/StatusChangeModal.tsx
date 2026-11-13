'use client';

import React, { useState } from 'react';
import { Applicant } from '@/types/applicant';
import { X, AlertCircle, ArrowRight } from 'lucide-react';

interface StatusChangeModalProps {
  isOpen: boolean;
  applicant: Applicant | null;
  onClose: () => void;
  onConfirm: (id: string, newStatus: string, note?: string) => Promise<{ success: boolean; error?: string }>;
}

export default function StatusChangeModal({
  isOpen,
  applicant,
  onClose,
  onConfirm,
}: StatusChangeModalProps) {
  const [selectedStatus, setSelectedStatus] = useState<string>('');
  const [note, setNote] = useState<string>('');
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  if (!isOpen || !applicant) return null;

  // Determine allowed transitions based on backend state machine:
  // APPLIED     -> SCREENING, REJECTED
  // SCREENING   -> SHORTLISTED, REJECTED
  // SHORTLISTED -> INTERVIEW, REJECTED
  // INTERVIEW   -> OFFER, REJECTED
  // OFFER       -> HIRED, REJECTED
  const getAllowedStatuses = (current: string): Array<{ value: string; label: string }> => {
    const norm = current.toUpperCase();
    switch (norm) {
      case 'APPLIED':
        return [
          { value: 'screening', label: 'Screening / Review' },
          { value: 'rejected', label: 'Rejected' },
        ];
      case 'SCREENING':
      case 'UNDER REVIEW':
      case 'REVIEWED':
        return [
          { value: 'shortlisted', label: 'Shortlisted' },
          { value: 'rejected', label: 'Rejected' },
        ];
      case 'SHORTLISTED':
        return [
          { value: 'interview', label: 'Interview Scheduled' },
          { value: 'rejected', label: 'Rejected' },
        ];
      case 'INTERVIEW':
      case 'INTERVIEWED':
      case 'INTERVIEW SCHEDULED':
        return [
          { value: 'offer', label: 'Offer Extended' },
          { value: 'rejected', label: 'Rejected' },
        ];
      case 'OFFER':
      case 'OFFER SENT':
      case 'OFFER RECEIVED':
      case 'OFFER ACCEPTED':
        return [
          { value: 'hired', label: 'Hired' },
          { value: 'rejected', label: 'Rejected' },
        ];
      default:
        return [
          { value: 'screening', label: 'Screening' },
          { value: 'shortlisted', label: 'Shortlisted' },
          { value: 'interview', label: 'Interview' },
          { value: 'offer', label: 'Offer' },
          { value: 'hired', label: 'Hired' },
          { value: 'rejected', label: 'Rejected' },
        ];
    }
  };

  const allowed = getAllowedStatuses(applicant.status);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedStatus) {
      setErrorMessage('Please select a target status.');
      return;
    }

    setSubmitting(true);
    setErrorMessage(null);

    const res = await onConfirm(applicant.id, selectedStatus, note);
    setSubmitting(false);

    if (res.success) {
      setNote('');
      setSelectedStatus('');
      onClose();
    } else {
      setErrorMessage(res.error || 'Failed to update status.');
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4 text-left">
      <div className="bg-white rounded-3xl max-w-md w-full p-6 shadow-2xl border border-slate-200 relative animate-in fade-in zoom-in-95 duration-150">
        <button
          type="button"
          onClick={onClose}
          disabled={submitting}
          className="absolute top-5 right-5 text-slate-400 hover:text-slate-600 p-1 rounded-lg cursor-pointer"
        >
          <X size={18} />
        </button>

        <h3 className="text-lg font-bold text-[#0F172A]">Update Application Status</h3>
        <p className="text-xs text-[#64748B] mt-1">
          Candidate: <span className="font-semibold text-[#0F172A]">{applicant.name}</span> for{' '}
          <span className="font-semibold text-[#0F172A]">{applicant.jobTitle}</span>
        </p>

        <div className="my-3 py-2 px-3 bg-slate-50 border border-slate-200 rounded-xl flex items-center justify-between text-xs font-semibold text-slate-700">
          <span>Current Status:</span>
          <span className="px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200 uppercase tracking-wide font-bold text-[10px]">
            {applicant.status}
          </span>
        </div>

        {errorMessage && (
          <div className="mb-3 p-3 bg-red-50 border border-red-200 rounded-xl text-xs text-red-700 flex items-center gap-2">
            <AlertCircle size={15} className="flex-shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-[#0F172A] mb-1.5 uppercase tracking-wide">
              Target Status <span className="text-red-500">*</span>
            </label>
            <select
              value={selectedStatus}
              onChange={(e) => {
                setSelectedStatus(e.target.value);
                setErrorMessage(null);
              }}
              className="w-full px-3.5 py-2.5 border border-[#CBD5E1] rounded-xl text-xs sm:text-sm text-[#0F172A] bg-white focus:outline-none focus:border-blue-500 cursor-pointer"
              required
            >
              <option value="">-- Select New Status --</option>
              {allowed.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-bold text-[#0F172A] mb-1.5 uppercase tracking-wide">
              Audit Note <span className="text-slate-400 font-normal">(Optional)</span>
            </label>
            <textarea
              rows={3}
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="e.g. Cleared technical screening interview with positive evaluation..."
              maxLength={1000}
              className="w-full border border-[#CBD5E1] rounded-xl p-3 text-xs text-[#0F172A] placeholder-[#94A3B8] focus:outline-none focus:border-blue-500 bg-white"
            />
            <p className="text-[10px] text-slate-400 text-right mt-0.5">{note.length} / 1000</p>
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={onClose}
              disabled={submitting}
              className="px-4 py-2 rounded-xl text-xs font-bold text-slate-600 hover:bg-slate-100 transition-colors cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || !selectedStatus}
              className="px-5 py-2 rounded-xl text-xs font-bold text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-50 transition-colors inline-flex items-center gap-1.5 cursor-pointer shadow-sm"
            >
              {submitting ? 'Updating...' : 'Confirm Status Change'}
              <ArrowRight size={13} />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
