'use client';

import React, { useState } from 'react';
import { Award, Check, X, Download } from 'lucide-react';
import { Offer } from '@/types/application';

interface OfferLetterProps {
  offer?: Offer;
  candidateOfferResponse?: 'accepted' | 'declined' | null;
  offerResponseAt?: string | null;
  offerResponseNote?: string | null;
  applicationStatus?: string;
  hiredDate?: string | null;
  onRespond?: (decision: 'accepted' | 'declined', note?: string) => Promise<void>;
  isSubmitting?: boolean;
}

export default function OfferLetter({
  offer,
  candidateOfferResponse,
  offerResponseAt,
  offerResponseNote,
  applicationStatus,
  hiredDate,
  onRespond,
  isSubmitting = false,
}: OfferLetterProps) {
  const currentResponse = candidateOfferResponse || (offer?.status === 'Accepted' ? 'accepted' : offer?.status === 'Declined' ? 'declined' : null);
  const [showNoteInput, setShowNoteInput] = useState(false);
  const [selectedDecision, setSelectedDecision] = useState<'accepted' | 'declined' | null>(null);
  const [note, setNote] = useState('');

  if (!offer) {
    return (
      <div className="bg-[#F8FAFC] border border-[#E2E8F0] p-6 rounded-2xl text-center text-xs text-[#64748B] font-semibold">
        No active job offers are currently listed.
      </div>
    );
  }

  const handleStartResponse = (decision: 'accepted' | 'declined') => {
    setSelectedDecision(decision);
    setShowNoteInput(true);
  };

  const handleConfirmResponse = async () => {
    if (!selectedDecision || !onRespond) return;
    const confirmMsg =
      selectedDecision === 'accepted'
        ? 'Are you sure you want to ACCEPT this job offer?'
        : 'Are you sure you want to DECLINE this job offer?';
    if (!window.confirm(confirmMsg)) return;

    try {
      await onRespond(selectedDecision, note.trim() || undefined);
      setShowNoteInput(false);
    } catch {
      // Handled by parent
    }
  };

  const handleCancel = () => {
    setShowNoteInput(false);
    setSelectedDecision(null);
    setNote('');
  };

  return (
    <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 shadow-sm space-y-4 text-left relative overflow-hidden">
      {currentResponse === 'accepted' && (
        <div className="absolute top-0 right-0 bg-green-500 text-white font-bold text-[9px] px-3 py-1 uppercase tracking-wider rounded-bl-xl">
          Accepted
        </div>
      )}
      {currentResponse === 'declined' && (
        <div className="absolute top-0 right-0 bg-red-500 text-white font-bold text-[9px] px-3 py-1 uppercase tracking-wider rounded-bl-xl">
          Declined
        </div>
      )}

      <div className="flex items-center justify-between border-b border-[#F1F5F9] pb-3">
        <h4 className="font-bold text-sm text-[#0F172A] flex items-center gap-1.5">
          <Award size={18} className="text-[#22C55E]" />
          Job Offer Details
        </h4>
        {currentResponse !== 'accepted' && applicationStatus !== 'Hired' && (
          <span className="text-[10px] text-[#64748B] font-semibold">
            Deadline: {offer.deadline}
          </span>
        )}
      </div>

      <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-3 text-xs leading-relaxed">
        <div className="grid grid-cols-2 gap-3.5">
          <div>
            <p className="text-[#64748B] font-semibold">Compensation</p>
            <p className="font-bold text-[#0F172A] text-sm mt-0.5">{offer.salary}</p>
          </div>
          <div>
            <p className="text-[#64748B] font-semibold">Joining Date</p>
            <p className="font-bold text-[#0F172A] text-sm mt-0.5">{offer.joiningDate}</p>
          </div>
          <div>
            <p className="text-[#64748B] font-semibold">Location</p>
            <p className="font-bold text-[#0F172A] text-sm mt-0.5">{offer.location}</p>
          </div>
          <div>
            <p className="text-[#64748B] font-semibold">Employment Type</p>
            <p className="font-bold text-[#0F172A] text-sm mt-0.5">{offer.employmentType}</p>
          </div>
        </div>
      </div>

      {/* Recorded Offer Response Banner */}
      {currentResponse && (
        <div
          className={`p-3.5 rounded-xl border text-xs space-y-1.5 ${
            currentResponse === 'accepted'
              ? 'bg-green-50 border-green-200 text-green-900'
              : 'bg-red-50 border-red-200 text-red-900'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="font-bold uppercase tracking-wider text-[10px]">
              Response Recorded: {currentResponse === 'accepted' ? 'Offer Accepted' : 'Offer Declined'}
            </span>
            {offerResponseAt && (
              <span className="text-[10px] opacity-75">
                {new Date(offerResponseAt).toLocaleDateString()}
              </span>
            )}
          </div>
          {offerResponseNote && (
            <p className="text-xs italic bg-white/60 p-2 rounded-lg border border-black/5 mt-1">
              &quot;{offerResponseNote}&quot;
            </p>
          )}
          {currentResponse === 'accepted' && applicationStatus !== 'Hired' && (
            <p className="text-[11px] text-green-800 font-medium pt-1">
              ✓ You have accepted this offer. Awaiting final confirmation and hiring onboarding from the recruiter.
            </p>
          )}
          {applicationStatus === 'Hired' && (
            <div className="pt-1.5 mt-1.5 border-t border-emerald-200/70 space-y-0.5">
              <p className="text-[11px] text-emerald-900 font-bold">
                ✓ Hiring Confirmed
              </p>
              {hiredDate && (
                <p className="text-[10px] text-emerald-800 font-medium">
                  Confirmed on {new Date(hiredDate).toLocaleDateString()}
                </p>
              )}
            </div>
          )}
        </div>
      )}

      {/* Decision prompt & note input */}
      {!currentResponse && showNoteInput && (
        <div className="p-3.5 bg-blue-50 border border-blue-200 rounded-xl space-y-3 text-xs">
          <p className="font-bold text-[#0F172A]">
            {selectedDecision === 'accepted' ? 'Accepting Offer' : 'Declining Offer'} - Add an optional note:
          </p>
          <textarea
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder={
              selectedDecision === 'accepted'
                ? 'e.g., Thank you for the opportunity! Looking forward to joining...'
                : 'e.g., Thank you, but I have decided to pursue another opportunity...'
            }
            rows={2}
            className="w-full text-xs p-2.5 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white"
            disabled={isSubmitting}
          />
          <div className="flex justify-end gap-2">
            <button
              onClick={handleCancel}
              disabled={isSubmitting}
              className="px-3 py-1.5 border border-slate-300 text-slate-700 rounded-lg text-xs font-semibold hover:bg-slate-100 disabled:opacity-50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              onClick={handleConfirmResponse}
              disabled={isSubmitting}
              className={`px-4 py-1.5 text-white rounded-lg text-xs font-bold disabled:opacity-50 cursor-pointer flex items-center gap-1 ${
                selectedDecision === 'accepted'
                  ? 'bg-green-600 hover:bg-green-700'
                  : 'bg-red-600 hover:bg-red-700'
              }`}
            >
              {isSubmitting ? 'Submitting...' : selectedDecision === 'accepted' ? 'Confirm Acceptance' : 'Confirm Decline'}
            </button>
          </div>
        </div>
      )}

      {/* Action buttons */}
      {!currentResponse && !showNoteInput && applicationStatus !== 'Hired' && (
        <div className="flex gap-2 justify-end pt-2">
          <button
            onClick={() => handleStartResponse('declined')}
            disabled={isSubmitting}
            className="px-4 py-2 border border-red-200 text-red-600 rounded-xl text-xs font-bold hover:bg-red-50 flex items-center gap-1 cursor-pointer disabled:opacity-50"
          >
            <X size={13} />
            Decline
          </button>
          <button
            onClick={() => handleStartResponse('accepted')}
            disabled={isSubmitting}
            className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-xl text-xs font-bold flex items-center gap-1 cursor-pointer disabled:opacity-50"
          >
            <Check size={13} />
            Accept Offer
          </button>
        </div>
      )}
    </div>
  );
}
