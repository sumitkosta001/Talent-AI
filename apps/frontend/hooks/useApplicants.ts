'use client';

import { useState, useEffect, useCallback } from 'react';
import { Applicant, ApplicantStatus } from '@/types/applicant';
import { RecruiterApplicantService } from '@/services/applicant.service';

export interface UseApplicantsOptions {
  jobId?: string;
  initialPage?: number;
  pageSize?: number;
}

export function useApplicants(options?: UseApplicantsOptions) {
  const [applicants, setApplicants] = useState<Applicant[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState<string>('');
  const [status, setStatus] = useState<string>('');
  const [experience, setExperience] = useState<string>('');
  const [atsMin, setAtsMin] = useState<number>(0);
  const [location, setLocation] = useState<string>('');
  const [selectedJobId, setSelectedJobId] = useState<string>(options?.jobId || '');
  const [sortBy, setSortBy] = useState<'newest' | 'oldest' | 'ats-desc' | 'ats-asc'>('newest');

  const [currentPage, setCurrentPage] = useState<number>(options?.initialPage || 1);
  const [pageSize, setPageSize] = useState<number>(options?.pageSize || 10);
  const [totalCount, setTotalCount] = useState<number>(0);
  const [totalPages, setTotalPages] = useState<number>(1);

  const fetchApplicants = useCallback(async (isMounted?: { current: boolean }) => {
    if (!isMounted || isMounted.current) setLoading(true);
    if (!isMounted || isMounted.current) setError(null);
    try {
      if (selectedJobId) {
        const result = await RecruiterApplicantService.getJobApplications({
          jobId: selectedJobId,
          page: currentPage,
          size: pageSize,
          sortBy: sortBy === 'oldest' ? 'applied_at' : 'applied_at',
          sortOrder: sortBy === 'oldest' ? 'asc' : 'desc',
          status: status || undefined,
        });
        if (!isMounted || isMounted.current) {
          setApplicants(result.items);
          setTotalCount(result.total);
          setTotalPages(result.totalPages);
        }
      } else {
        const items = await RecruiterApplicantService.getApplicants();
        if (!isMounted || isMounted.current) {
          setApplicants(items);
          setTotalCount(items.length);
          setTotalPages(Math.ceil(items.length / pageSize) || 1);
        }
      }
    } catch (err: unknown) {
      const errObj = err as { message?: string };
      if (!isMounted || isMounted.current) {
        setError(errObj?.message || 'Failed to retrieve candidate applicants list');
      }
    } finally {
      if (!isMounted || isMounted.current) setLoading(false);
    }
  }, [selectedJobId, currentPage, pageSize, sortBy, status]);

  useEffect(() => {
    let isMounted = true;
    (async () => {
      if (isMounted) setLoading(true);
      if (isMounted) setError(null);
      try {
        if (selectedJobId) {
          const result = await RecruiterApplicantService.getJobApplications({
            jobId: selectedJobId,
            page: currentPage,
            size: pageSize,
            sortBy: sortBy === 'oldest' ? 'applied_at' : 'applied_at',
            sortOrder: sortBy === 'oldest' ? 'asc' : 'desc',
            status: status || undefined,
          });
          if (isMounted) {
            setApplicants(result.items);
            setTotalCount(result.total);
            setTotalPages(result.totalPages);
          }
        } else {
          const items = await RecruiterApplicantService.getApplicants();
          if (isMounted) {
            setApplicants(items);
            setTotalCount(items.length);
            setTotalPages(Math.ceil(items.length / pageSize) || 1);
          }
        }
      } catch (err: unknown) {
        const errObj = err as { message?: string };
        if (isMounted) setError(errObj?.message || 'Failed to retrieve candidate applicants list');
      } finally {
        if (isMounted) setLoading(false);
      }
    })();
    return () => {
      isMounted = false;
    };
  }, [selectedJobId, currentPage, pageSize, sortBy, status]);

  const handleUpdateStatus = useCallback(
    async (id: string, newStatus: ApplicantStatus | string, note?: string) => {
      try {
        const updated = await RecruiterApplicantService.updateStatus(id, newStatus, note);
        setApplicants((prev) =>
          prev.map((a) => (a.id === id ? { ...a, status: updated.status, updatedDate: updated.updatedDate } : a))
        );
        return { success: true };
      } catch (err: unknown) {
        const errObj = err as { message?: string };
        return { success: false, error: errObj?.message || 'Failed to update applicant status' };
      }
    },
    []
  );

  const getFilteredAndSorted = useCallback(() => {
    // When selectedJobId is active, status and backend pagination are handled by API.
    // Client-side search and filters apply on current page items:
    let result = [...applicants];

    if (search) {
      const q = search.toLowerCase();
      result = result.filter(
        (a) =>
          a.name.toLowerCase().includes(q) ||
          a.email.toLowerCase().includes(q) ||
          a.jobTitle.toLowerCase().includes(q) ||
          a.skills.some((s) => s.toLowerCase().includes(q))
      );
    }

    if (!selectedJobId && status) {
      result = result.filter((a) => a.status.toLowerCase() === status.toLowerCase());
    }

    if (experience) {
      result = result.filter((a) => a.experience.includes(experience));
    }

    if (location) {
      result = result.filter(
        (a) =>
          a.timeline.some((t) => t.notes?.toLowerCase().includes(location.toLowerCase())) ||
          a.name.toLowerCase().includes(location.toLowerCase())
      );
    }

    if (atsMin > 0) {
      result = result.filter((a) => a.atsScore >= atsMin);
    }

    if (sortBy === 'newest') {
      result.sort((a, b) => new Date(b.appliedDate).getTime() - new Date(a.appliedDate).getTime());
    } else if (sortBy === 'oldest') {
      result.sort((a, b) => new Date(a.appliedDate).getTime() - new Date(b.appliedDate).getTime());
    } else if (sortBy === 'ats-desc') {
      result.sort((a, b) => b.atsScore - a.atsScore);
    } else if (sortBy === 'ats-asc') {
      result.sort((a, b) => a.atsScore - b.atsScore);
    }

    return result;
  }, [applicants, search, status, selectedJobId, experience, atsMin, location, sortBy]);

  return {
    applicants: getFilteredAndSorted(),
    rawApplicants: applicants,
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
    location,
    setLocation,
    selectedJobId,
    setSelectedJobId,
    sortBy,
    setSortBy,
    currentPage,
    setCurrentPage,
    pageSize,
    setPageSize,
    totalCount,
    totalPages,
    updateStatus: handleUpdateStatus,
    refetch: fetchApplicants,
  };
}
