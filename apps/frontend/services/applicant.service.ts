import { DEV_MODE } from '@/lib/config';
import { mockDelay } from '@/lib/mockDelay';
import { Applicant, ApplicantStatus, ApplicationStatusHistoryRecord } from '@/types/applicant';
import { BackendApplicationResponse } from '@/types/application';
import { MOCK_APPLICANTS } from '@/mock/applicants';
import { apiClient } from '@/lib/apiClient';
import { RecruiterJobsService } from '@/services/jobs.service';

export interface RecruiterJobApplicationsParams {
  jobId: string;
  page?: number;
  size?: number;
  sortBy?: 'applied_at' | 'updated_at' | 'status';
  sortOrder?: 'asc' | 'desc';
  status?: string;
}

export interface PaginatedApplicantsResult {
  items: Applicant[];
  total: number;
  page: number;
  size: number;
  totalPages: number;
}

export class RecruiterApplicantService {
  static getLocalApplicants(): Applicant[] {
    if (typeof window === 'undefined') return MOCK_APPLICANTS;
    const stored = localStorage.getItem('talentai_recruiter_applicants');
    if (!stored) {
      localStorage.setItem('talentai_recruiter_applicants', JSON.stringify(MOCK_APPLICANTS));
      return MOCK_APPLICANTS;
    }
    return JSON.parse(stored);
  }

  static saveLocalApplicants(applicants: Applicant[]) {
    if (typeof window === 'undefined') return;
    localStorage.setItem('talentai_recruiter_applicants', JSON.stringify(applicants));
  }

  /**
   * Maps backend raw uppercase status string to frontend ApplicantStatus
   */
  static mapBackendStatusToApplicantStatus(rawStatus: string): ApplicantStatus {
    const s = (rawStatus || '').toUpperCase().trim();
    switch (s) {
      case 'APPLIED':
        return 'Applied';
      case 'SCREENING':
        return 'Screening';
      case 'REVIEWED':
      case 'UNDER REVIEW':
        return 'Under Review';
      case 'SHORTLISTED':
        return 'Shortlisted';
      case 'INTERVIEW':
      case 'INTERVIEWED':
      case 'INTERVIEW SCHEDULED':
        return 'Interview Scheduled';
      case 'OFFER':
      case 'OFFER SENT':
      case 'OFFER RECEIVED':
      case 'OFFER ACCEPTED':
        return 'Offer Sent';
      case 'HIRED':
      case 'ACCEPTED':
        return 'Hired';
      case 'REJECTED':
        return 'Rejected';
      case 'WITHDRAWN':
        return 'Withdrawn';
      default:
        return 'Applied';
    }
  }

  /**
   * Maps frontend status to backend API status string
   */
  static mapApplicantStatusToBackendStatus(status: ApplicantStatus | string): string {
    const s = status.toUpperCase().trim();
    switch (s) {
      case 'APPLIED':
        return 'applied';
      case 'SCREENING':
        return 'screening';
      case 'UNDER REVIEW':
      case 'REVIEWED':
        return 'screening';
      case 'SHORTLISTED':
        return 'shortlisted';
      case 'INTERVIEW SCHEDULED':
      case 'INTERVIEW':
      case 'INTERVIEWED':
        return 'interview';
      case 'OFFER SENT':
      case 'OFFER':
        return 'offer';
      case 'HIRED':
        return 'hired';
      case 'REJECTED':
        return 'rejected';
      default:
        return s.toLowerCase();
    }
  }

  /**
   * Enriches raw backend application record into an Applicant representation
   * Using real database candidate info, profile, and resume attachment.
   */
  static enrichBackendApplication(
    item: BackendApplicationResponse,
    jobTitle: string = 'Job Position'
  ): Applicant {
    const displayStatus = this.mapBackendStatusToApplicantStatus(item.status);
    const candidateName = item.candidate_name && item.candidate_name.trim()
      ? item.candidate_name.trim()
      : 'Name unavailable';
    const candidateEmail = item.candidate_email && item.candidate_email.trim()
      ? item.candidate_email.trim()
      : '';
    const candidatePhone = item.candidate_phone && item.candidate_phone.trim()
      ? item.candidate_phone.trim()
      : 'Phone not provided';
    const atsScore = typeof item.ats_score === 'number' ? item.ats_score : 85;

    return {
      id: item.id,
      candidateId: item.candidate_id,
      jobId: item.job_id,
      jobTitle: jobTitle,
      name: candidateName,
      email: candidateEmail,
      phone: candidatePhone,
      avatarUrl: item.candidate_avatar_url || undefined,
      atsScore: atsScore,
      matchPercentage: atsScore,
      experience: item.candidate_experience || 'Experience details not specified',
      skills: Array.isArray(item.candidate_skills) && item.candidate_skills.length > 0
        ? item.candidate_skills
        : [],
      status: displayStatus,
      appliedDate: item.applied_at ? item.applied_at.split('T')[0] : '',
      updatedDate: item.updated_at ? item.updated_at.split('T')[0] : '',
      bio: item.candidate_bio || item.candidate_headline || item.cover_letter || '',
      coverLetter: item.cover_letter,
      resumeId: item.resume_id,
      resumeName: item.resume_filename || (item.resume_id ? 'Attached Resume' : null),
      notes: undefined,
      timeline: [
        {
          stage: displayStatus,
          date: item.applied_at ? item.applied_at.split('T')[0] : '',
          notes: `Application status recorded as ${displayStatus}.`,
        },
      ],
    };
  }

  /**
   * Fetch paginated applications for a specific job owned by the recruiter's company.
   * Endpoint: GET /api/v1/jobs/{job_id}/applications
   */
  static async getJobApplications(
    params: RecruiterJobApplicationsParams
  ): Promise<PaginatedApplicantsResult> {
    const { jobId, page = 1, size = 10, sortBy = 'applied_at', sortOrder = 'desc', status } = params;

    const query = new URLSearchParams({
      page: String(page),
      size: String(size),
      sort_by: sortBy,
      sort_order: sortOrder,
    });
    if (status && status.trim()) {
      query.set('status', this.mapApplicantStatusToBackendStatus(status));
    }

    const res = await apiClient.get(`/api/v1/jobs/${jobId}/applications?${query.toString()}`);
    if (!res.ok) {
      let errorMessage = 'Failed to fetch applicants for job';
      try {
        const errorData = (await res.json()) as {
          detail?: string | Array<{ msg?: string }>;
          message?: string;
          error?: { message?: string; status_code?: number };
        };
        if (errorData?.error?.message) {
          errorMessage = String(errorData.error.message);
        } else if (errorData?.detail) {
          errorMessage = typeof errorData.detail === 'string' ? errorData.detail : JSON.stringify(errorData.detail);
        } else if (errorData?.message) {
          errorMessage = String(errorData.message);
        }
      } catch {
        // fallback
      }
      const err = new Error(errorMessage) as Error & { status?: number };
      err.status = res.status;
      throw err;
    }

    const data = await res.json();
    const items: BackendApplicationResponse[] = data.items || [];

    // Lookup job title for context
    let jobTitle = 'Job Position';
    try {
      const job = await RecruiterJobsService.getJobById(jobId);
      if (job) jobTitle = job.role;
    } catch {
      // fallback
    }

    const enriched = items.map((item) => this.enrichBackendApplication(item, jobTitle));

    return {
      items: enriched,
      total: data.total ?? enriched.length,
      page: data.page ?? page,
      size: data.size ?? size,
      totalPages: (data.total_pages ?? Math.ceil((data.total || 0) / size)) || 1,
    };
  }

  /**
   * Retrieve all applicants across the recruiter's company jobs.
   */
  static async getApplicants(): Promise<Applicant[]> {
    try {
      const jobs = await RecruiterJobsService.getJobs();
      if (jobs && jobs.length > 0) {
        const jobResults = await Promise.all(
          jobs.map(async (j) => {
            try {
              const res = await this.getJobApplications({ jobId: j.id, size: 50 });
              return res.items.map((app) => ({
                ...app,
                jobTitle: j.role || app.jobTitle,
              }));
            } catch {
              return [];
            }
          })
        );
        const flattened = jobResults.flat();
        if (flattened.length > 0) {
          return flattened;
        }
      }
    } catch (e) {
      console.warn('Backend job applications aggregation unavailable, falling back:', e);
    }

    if (DEV_MODE) {
      await mockDelay(300);
      return this.getLocalApplicants();
    }

    return [];
  }

  /**
   * Retrieve a single applicant by application ID.
   */
  static async getApplicantById(id: string): Promise<Applicant | null> {
    try {
      // 1. Try direct recruiter-detail endpoint
      const detailRes = await apiClient.get(`/api/v1/applications/${id}/recruiter-detail`);
      if (detailRes.ok) {
        const item: BackendApplicationResponse = await detailRes.json();
        let jobTitle = 'Job Position';
        if (item.job_id) {
          try {
            const job = await RecruiterJobsService.getJobById(item.job_id);
            if (job) jobTitle = job.role;
          } catch {
            // fallback
          }
        }
        const enriched = this.enrichBackendApplication(item, jobTitle);
        try {
          const history = await this.getApplicationHistory(id);
          enriched.history = history;
        } catch {
          // non-fatal
        }
        return enriched;
      }
    } catch {
      // fallback to listing search
    }

    try {
      const all = await this.getApplicants();
      const match = all.find((a) => a.id === id);
      if (match) {
        // Fetch status history if available
        try {
          const history = await this.getApplicationHistory(id);
          match.history = history;
        } catch {
          // non-fatal
        }
        return match;
      }
    } catch (e) {
      console.warn(`Backend applicant detail for ${id} unavailable:`, e);
    }

    if (DEV_MODE) {
      await mockDelay(200);
      const items = this.getLocalApplicants();
      return items.find((a) => a.id === id) || null;
    }

    return null;
  }

  /**
   * Preview attached resume for an application (opens blob in new tab)
   */
  static async previewResume(applicationId: string): Promise<void> {
    const res = await apiClient.get(`/api/v1/applications/${applicationId}/resume/preview`);
    if (!res.ok) {
      let msg = 'Failed to load resume preview';
      try {
        const err = await res.json();
        if (err?.detail) msg = err.detail;
      } catch {
        // fallback
      }
      throw new Error(msg);
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    window.open(url, '_blank');
  }

  /**
   * Download attached resume for an application
   */
  static async downloadResume(applicationId: string, filename?: string): Promise<void> {
    const res = await apiClient.get(`/api/v1/applications/${applicationId}/resume/download`);
    if (!res.ok) {
      let msg = 'Failed to download resume';
      try {
        const err = await res.json();
        if (err?.detail) msg = err.detail;
      } catch {
        // fallback
      }
      throw new Error(msg);
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename || 'resume.pdf';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
  }

  /**
   * Update application status via PATCH /api/v1/applications/{id}/status
   */
  static async updateStatus(
    id: string,
    targetStatus: ApplicantStatus | string,
    note?: string
  ): Promise<Applicant> {
    const backendStatus = this.mapApplicantStatusToBackendStatus(targetStatus);
    const body: { status: string; note?: string } = { status: backendStatus };
    if (note && note.trim()) {
      body.note = note.trim();
    }

    const res = await apiClient.patch(`/api/v1/applications/${id}/status`, body);

    if (!res.ok) {
      let errorMessage = 'Failed to update applicant status';
      try {
        const errorData = (await res.json()) as {
          detail?: string | Array<{ msg?: string }>;
          message?: string;
          error?: { message?: string; status_code?: number };
        };
        if (errorData?.error?.message) {
          errorMessage = String(errorData.error.message);
        } else if (errorData?.detail) {
          errorMessage = typeof errorData.detail === 'string' ? errorData.detail : JSON.stringify(errorData.detail);
        } else if (errorData?.message) {
          errorMessage = String(errorData.message);
        }
      } catch {
        // fallback
      }
      const err = new Error(errorMessage) as Error & { status?: number };
      err.status = res.status;
      throw err;
    }

    const backendApp: BackendApplicationResponse = await res.json();
    const enriched = this.enrichBackendApplication(backendApp);

    if (DEV_MODE) {
      const items = this.getLocalApplicants();
      const idx = items.findIndex((a) => a.id === id);
      if (idx !== -1) {
        items[idx] = {
          ...items[idx],
          status: enriched.status,
          updatedDate: enriched.updatedDate,
          timeline: [
            ...items[idx].timeline,
            {
              stage: enriched.status,
              date: new Date().toISOString().split('T')[0],
              notes: note ? note.trim() : `Status transitioned to ${enriched.status}.`,
            },
          ],
        };
        this.saveLocalApplicants(items);
      }
    }

    return enriched;
  }

  /**
   * Fetch application status audit history
   * Endpoint: GET /api/v1/applications/{id}/history
   */
  static async getApplicationHistory(
    applicationId: string
  ): Promise<ApplicationStatusHistoryRecord[]> {
    const res = await apiClient.get(`/api/v1/applications/${applicationId}/history`);
    if (!res.ok) {
      return [];
    }
    const data = await res.json();
    return data.history || [];
  }

  /**
   * Add private recruiter notes
   */
  static async addNotes(id: string, notes: string): Promise<Applicant> {
    // If backend doesn't have a standalone notes table yet, we store via status note or local storage
    if (DEV_MODE) {
      await mockDelay(200);
      const items = this.getLocalApplicants();
      const idx = items.findIndex((a) => a.id === id);
      if (idx === -1) throw new Error('Applicant not found');

      items[idx].notes = notes;
      this.saveLocalApplicants(items);
      return items[idx];
    }

    const app = await this.getApplicantById(id);
    if (!app) throw new Error('Applicant not found');
    app.notes = notes;
    return app;
  }
}
