'use client';

import { useState, useEffect, useCallback } from 'react';
import { Applicant, ApplicantStatus } from '@/types/applicant';
import { RecruiterApplicantService } from '@/services/applicant.service';

export function useApplicant(id: string) {
  const [applicant, setApplicant] = useState<Applicant | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDetail = useCallback(async (isMounted?: { current: boolean }) => {
    if (!id) return;
    if (!isMounted || isMounted.current) setLoading(true);
    if (!isMounted || isMounted.current) setError(null);
    try {
      const match = await RecruiterApplicantService.getApplicantById(id);
      if (!isMounted || isMounted.current) {
        if (match) {
          setApplicant(match);
        } else {
          setError('Applicant not found');
        }
      }
    } catch (err: unknown) {
      const errObj = err as { message?: string };
      if (!isMounted || isMounted.current) {
        setError(errObj?.message || 'Failed to fetch applicant details');
      }
    } finally {
      if (!isMounted || isMounted.current) setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (!id) return;
    let isMounted = true;
    (async () => {
      if (isMounted) setLoading(true);
      if (isMounted) setError(null);
      try {
        const match = await RecruiterApplicantService.getApplicantById(id);
        if (isMounted) {
          if (match) {
            setApplicant(match);
          } else {
            setError('Applicant not found');
          }
        }
      } catch (err: unknown) {
        const errObj = err as { message?: string };
        if (isMounted) setError(errObj?.message || 'Failed to fetch applicant details');
      } finally {
        if (isMounted) setLoading(false);
      }
    })();
    return () => {
      isMounted = false;
    };
  }, [id]);

  const handleUpdateStatus = useCallback(
    async (newStatus: ApplicantStatus | string, note?: string) => {
      if (!applicant) return { success: false, error: 'No active applicant' };
      try {
        const updated = await RecruiterApplicantService.updateStatus(applicant.id, newStatus, note);
        setApplicant((prev) =>
          prev
            ? {
                ...prev,
                status: updated.status,
                updatedDate: updated.updatedDate,
                timeline: [
                  ...prev.timeline,
                  {
                    stage: updated.status,
                    date: new Date().toISOString().split('T')[0],
                    notes: note ? note.trim() : `Status transitioned to ${updated.status}.`,
                  },
                ],
              }
            : null
        );
        // Refresh history trail
        try {
          const history = await RecruiterApplicantService.getApplicationHistory(applicant.id);
          setApplicant((prev) => (prev ? { ...prev, history } : null));
        } catch {
          // non-fatal
        }
        return { success: true };
      } catch (err: unknown) {
        const errObj = err as { message?: string };
        return { success: false, error: errObj?.message || 'Failed to update applicant status' };
      }
    },
    [applicant]
  );

  const handleAddNotes = useCallback(
    async (notes: string) => {
      if (!applicant) return false;
      try {
        const updated = await RecruiterApplicantService.addNotes(applicant.id, notes);
        setApplicant(updated);
        return true;
      } catch (err) {
        console.error(err);
        return false;
      }
    },
    [applicant]
  );

  return {
    applicant,
    loading,
    error,
    updateStatus: handleUpdateStatus,
    addNotes: handleAddNotes,
    refetch: fetchDetail,
  };
}
