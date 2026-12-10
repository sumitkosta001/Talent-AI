import { DEV_MODE } from '@/lib/config';
import { mockDelay } from '@/lib/mockDelay';
import {
  Application,
  Analytics,
  BackendApplicationResponse,
  BackendApplicationPaginatedResponse,
  ApplicationSubmitPayload,
} from '@/types/application';
import { Job } from '@/types/job';
import { MOCK_APPLICATIONS } from '@/mock/applications';
import { MOCK_ANALYTICS } from '@/mock/analytics';
import { apiClient } from '@/lib/apiClient';
import { JobsService } from '@/services/jobs.service';

export class ApplicationService {
  static getLocalApplications(): Application[] {
    if (typeof window === 'undefined') return MOCK_APPLICATIONS;
    const stored = localStorage.getItem('talentai_applications');
    if (!stored) {
      localStorage.setItem('talentai_applications', JSON.stringify(MOCK_APPLICATIONS));
      return MOCK_APPLICATIONS;
    }
    return JSON.parse(stored);
  }

  static saveLocalApplications(apps: Application[]) {
    if (typeof window === 'undefined') return;
    localStorage.setItem('talentai_applications', JSON.stringify(apps));
  }

  static async getApplications(): Promise<Application[]> {
    if (DEV_MODE) {
      await mockDelay(300);
      return this.getLocalApplications();
    }

    try {
      const res = await apiClient.get('/api/v1/applications/me?page=1&size=100');
      if (res.ok) {
        const data = await res.json();
        const items: BackendApplicationResponse[] = data.items || [];
        if (items.length === 0) {
          return [];
        }
        const jobCache = new Map<string, Job | null>();
        const enriched = await Promise.all(
          items.map((item) => this.enrichBackendApplication(item, jobCache))
        );
        return enriched;
      }
    } catch {
      // Fallback to local applications if API unavailable or unauthenticated
    }
    return this.getLocalApplications();
  }

  static isWithdrawable(status: string): boolean {
    if (!status) return false;
    const s = status.toUpperCase().trim();
    return s === 'APPLIED' || s === 'REVIEWED' || s === 'UNDER REVIEW';
  }

  static async getMyApplications(
    page: number = 1,
    size: number = 10
  ): Promise<BackendApplicationPaginatedResponse> {
    const res = await apiClient.get(`/api/v1/applications/me?page=${page}&size=${size}`);
    if (!res.ok) {
      let errorMessage = 'Failed to fetch candidate applications';
      try {
        const errorData = (await res.json()) as { detail?: string | Array<{ msg?: string; message?: string }>; message?: string };
        if (errorData?.detail) {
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
    return res.json();
  }

  static async enrichBackendApplication(
    item: BackendApplicationResponse,
    jobCache?: Map<string, Job | null>
  ): Promise<Application> {
    let job: Job | null = null;
    if (jobCache && jobCache.has(item.job_id)) {
      job = jobCache.get(item.job_id) || null;
    } else {
      try {
        job = await JobsService.getJobById(item.job_id);
        if (jobCache) jobCache.set(item.job_id, job);
      } catch {
        // job could be unlisted or private
      }
    }

    const rawStatus = (item.status || 'APPLIED').toUpperCase();
    const candidateOfferResp = item.candidate_offer_response
      ? (item.candidate_offer_response.toLowerCase() as 'accepted' | 'declined')
      : null;

    let displayStatus: Application['status'] = 'Applied';
    switch (rawStatus) {
      case 'HIRED':
      case 'ACCEPTED':
        displayStatus = 'Hired';
        break;
      case 'OFFER':
      case 'OFFER RECEIVED':
        if (candidateOfferResp === 'accepted') {
          displayStatus = 'Offer Accepted';
        } else if (candidateOfferResp === 'declined') {
          displayStatus = 'Offer Declined';
        } else {
          displayStatus = 'Offer Received';
        }
        break;
      case 'OFFER ACCEPTED':
        displayStatus = 'Offer Accepted';
        break;
      case 'OFFER DECLINED':
        displayStatus = 'Offer Declined';
        break;
      case 'INTERVIEW':
      case 'INTERVIEWED':
        displayStatus = 'Interview';
        break;
      case 'SHORTLISTED':
        displayStatus = 'Shortlisted';
        break;
      case 'SCREENING':
        displayStatus = 'Screening';
        break;
      case 'REVIEWED':
        displayStatus = 'Under Review';
        break;
      case 'REJECTED':
        displayStatus = 'Rejected';
        break;
      case 'WITHDRAWN':
        displayStatus = 'Withdrawn';
        break;
      default:
        displayStatus = 'Applied';
    }

    return {
      id: item.id,
      jobId: item.job_id,
      jobTitle: job?.role || 'Job Position',
      company: job?.company || 'Company',
      logo: job?.logo || (job?.company ? job.company.charAt(0).toUpperCase() : 'AI'),
      logoColor: job?.logoColor || 'bg-blue-600',
      location: job?.location || 'Remote',
      employmentType: job?.type || job?.workMode || 'Full-time',
      salary: job?.salary || 'Competitive',
      appliedDate: item.applied_at ? item.applied_at.split('T')[0] : '',
      lastUpdated: item.updated_at ? item.updated_at.split('T')[0] : '',
      status: displayStatus,
      atsScore: 85,
      matchPercentage: 88,
      resumeId: item.resume_id,
      coverLetter: item.cover_letter,
      candidateOfferResponse: candidateOfferResp,
      offerResponseAt: item.offer_response_at,
      offerResponseNote: item.offer_response_note,
      offer: rawStatus === 'OFFER' || rawStatus === 'OFFER RECEIVED' || rawStatus === 'OFFER ACCEPTED' || rawStatus === 'OFFER DECLINED' || rawStatus === 'HIRED' || rawStatus === 'ACCEPTED'
        ? {
            salary: job?.salary || 'Competitive',
            joiningDate: 'Within 30 Days',
            location: job?.location || 'Remote',
            employmentType: job?.type || job?.workMode || 'Full-time',
            deadline: '7 days',
            status: candidateOfferResp === 'accepted' ? 'Accepted' : candidateOfferResp === 'declined' ? 'Declined' : 'Pending',
          }
        : undefined,
      recruiter: {
        name: 'TalentAI Coordinator',
        email: 'support@talentai.com',
      },
      timeline: [
        {
          status: displayStatus,
          date: item.applied_at ? item.applied_at.split('T')[0] : '',
          description: `Application is currently ${displayStatus}.`,
          completed: true,
        },
      ],
    };
  }

  static async getApplicationHistory(
    id: string
  ): Promise<Array<{ status: string; previous_status?: string; changed_at: string; note?: string }>> {
    if (DEV_MODE) {
      return [];
    }
    try {
      const res = await apiClient.get(`/api/v1/applications/${id}/history`);
      if (res.ok) {
        const data = await res.json();
        return data.history || [];
      }
    } catch {
      // Ignore or return empty
    }
    return [];
  }

  static async getApplicationById(id: string): Promise<Application | null> {
    if (DEV_MODE) {
      await mockDelay(200);
      const apps = this.getLocalApplications();
      const match = apps.find(a => a.id === id);
      return match || null;
    }

    const res = await apiClient.get(`/api/v1/applications/${id}`);
    if (!res.ok) {
      if (res.status === 404) return null;
      let errorMessage = 'Failed to fetch application detail';
      try {
        const errorData = (await res.json()) as { detail?: string };
        if (errorData?.detail) errorMessage = errorData.detail;
      } catch {
        // fallback
      }
      const err = new Error(errorMessage) as Error & { status?: number };
      err.status = res.status;
      throw err;
    }
    const backendApp: BackendApplicationResponse = await res.json();
    const enriched = await this.enrichBackendApplication(backendApp);

    // Fetch durable audit history to build timeline
    try {
      const historyItems = await this.getApplicationHistory(id);
      if (historyItems && historyItems.length > 0) {
        enriched.timeline = historyItems.map((h) => {
          const rawStatus = (h.status || '').toUpperCase();
          let displayStatus: Application['status'] = 'Applied';
          switch (rawStatus) {
            case 'HIRED':
            case 'ACCEPTED':
              displayStatus = 'Hired';
              break;
            case 'OFFER':
              if (h.note && h.note.toLowerCase().includes('accepted the offer')) {
                displayStatus = 'Offer Accepted';
              } else if (h.note && h.note.toLowerCase().includes('declined the offer')) {
                displayStatus = 'Offer Declined';
              } else {
                displayStatus = 'Offer Received';
              }
              break;
            case 'INTERVIEW':
            case 'INTERVIEWED':
              displayStatus = 'Interview';
              break;
            case 'SHORTLISTED':
              displayStatus = 'Shortlisted';
              break;
            case 'SCREENING':
              displayStatus = 'Screening';
              break;
            case 'REVIEWED':
              displayStatus = 'Under Review';
              break;
            case 'REJECTED':
              displayStatus = 'Rejected';
              break;
            case 'WITHDRAWN':
              displayStatus = 'Withdrawn';
              break;
            default:
              displayStatus = 'Applied';
          }

          let desc = `Application status changed to ${displayStatus}.`;
          if (displayStatus === 'Applied') {
            desc = 'Application submitted successfully.';
          } else if (displayStatus === 'Offer Received') {
            desc = 'Job offer extended by recruiter.';
          } else if (displayStatus === 'Offer Accepted') {
            desc = 'Candidate accepted the job offer.';
          } else if (displayStatus === 'Offer Declined') {
            desc = 'Candidate declined the job offer.';
          } else if (displayStatus === 'Hired') {
            desc = 'Hiring confirmed by recruiter.';
          }

          const isDefaultSystemNote =
            !h.note || h.note === 'Initial application submission';
          const auditNote = isDefaultSystemNote ? undefined : h.note;

          const dateStr = h.changed_at ? h.changed_at.split('T')[0] : '';
          const timeStr = h.changed_at ? new Date(h.changed_at).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }) : undefined;

          return {
            status: displayStatus,
            date: dateStr,
            time: timeStr,
            description: desc,
            note: auditNote,
            isSystemEvent: isDefaultSystemNote,
            completed: true,
          };
        });
      }
    } catch {
      // Keep basic timeline if history fails
    }

    return enriched;
  }

  static async withdrawApplication(id: string, reason?: string): Promise<Application> {
    if (DEV_MODE) {
      await mockDelay(400);
      const apps = this.getLocalApplications();
      const matchIndex = apps.findIndex(a => a.id === id);
      if (matchIndex === -1) throw new Error('Application not found');
      
      const app = apps[matchIndex];
      app.status = 'Withdrawn';
      app.lastUpdated = new Date().toISOString().split('T')[0];
      app.timeline = [
        ...app.timeline,
        {
          status: 'Withdrawn',
          date: app.lastUpdated,
          time: new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
          description: `Application withdrawn by candidate.${reason ? ` Reason: ${reason}` : ''}`,
          completed: true,
        }
      ];

      apps[matchIndex] = app;
      this.saveLocalApplications(apps);
      return app;
    }

    const res = await apiClient.post(`/api/v1/applications/${id}/withdraw`);
    if (!res.ok) {
      let errorMessage = 'Failed to withdraw application';
      try {
        const errorData = (await res.json()) as { detail?: string };
        if (errorData?.detail) errorMessage = errorData.detail;
      } catch {
        // fallback
      }
      const err = new Error(errorMessage) as Error & { status?: number };
      err.status = res.status;
      throw err;
    }

    const backendApp: BackendApplicationResponse = await res.json();
    return this.enrichBackendApplication(backendApp);
  }

  /**
   * Submit candidate response (accepted/declined) to an offer.
   */
  static async respondToOffer(
    id: string,
    decision: 'accepted' | 'declined',
    note?: string
  ): Promise<Application> {
    if (DEV_MODE) {
      await mockDelay(400);
      const apps = this.getLocalApplications();
      const matchIndex = apps.findIndex((a) => a.id === id);
      if (matchIndex === -1) throw new Error('Application not found');

      const app = apps[matchIndex];
      app.status = decision === 'accepted' ? 'Offer Accepted' : 'Offer Declined';
      app.candidateOfferResponse = decision;
      app.offerResponseAt = new Date().toISOString();
      app.offerResponseNote = note || null;
      if (app.offer) {
        app.offer.status = decision === 'accepted' ? 'Accepted' : 'Declined';
      }
      app.lastUpdated = new Date().toISOString().split('T')[0];
      app.timeline = [
        ...app.timeline,
        {
          status: app.status,
          date: app.lastUpdated,
          time: new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
          description: `Offer ${decision} by candidate.${note ? ` Note: ${note}` : ''}`,
          completed: true,
        },
      ];

      apps[matchIndex] = app;
      this.saveLocalApplications(apps);
      return app;
    }

    const payload: { response: string; note?: string } = { response: decision };
    if (note && note.trim()) {
      payload.note = note.trim();
    }

    const res = await apiClient.post(`/api/v1/applications/${id}/offer-response`, payload);
    if (!res.ok) {
      let errorMessage = 'Failed to submit offer response';
      try {
        const errorData = (await res.json()) as { detail?: string | Array<{ msg?: string; message?: string }>; message?: string };
        if (errorData?.detail) {
          if (Array.isArray(errorData.detail)) {
            errorMessage = errorData.detail.map((d) => d.msg || d.message || '').join(', ');
          } else {
            errorMessage = String(errorData.detail);
          }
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
    return this.enrichBackendApplication(backendApp);
  }

  static async archiveApplication(id: string): Promise<Application> {
    if (DEV_MODE) {
      await mockDelay(300);
      const apps = this.getLocalApplications();
      const matchIndex = apps.findIndex(a => a.id === id);
      if (matchIndex === -1) throw new Error('Application not found');

      const app = apps[matchIndex];
      app.archived = true;
      app.status = 'Archived';
      app.lastUpdated = new Date().toISOString().split('T')[0];

      apps[matchIndex] = app;
      this.saveLocalApplications(apps);
      return app;
    }

    const res = await fetch(`/api/applications/${id}/archive`, { method: 'PATCH' });
    if (!res.ok) throw new Error('Failed to archive application');
    return res.json();
  }

  static async restoreApplication(id: string): Promise<Application> {
    if (DEV_MODE) {
      await mockDelay(300);
      const apps = this.getLocalApplications();
      const matchIndex = apps.findIndex(a => a.id === id);
      if (matchIndex === -1) throw new Error('Application not found');

      const app = apps[matchIndex];
      app.archived = false;
      // Revert status to Under Review or Applied
      app.status = 'Under Review';
      app.lastUpdated = new Date().toISOString().split('T')[0];

      apps[matchIndex] = app;
      this.saveLocalApplications(apps);
      return app;
    }

    const res = await fetch(`/api/applications/${id}/restore`, { method: 'PATCH' });
    if (!res.ok) throw new Error('Failed to restore application');
    return res.json();
  }

  static async getAnalytics(): Promise<Analytics> {
    if (DEV_MODE) {
      await mockDelay(300);
      return MOCK_ANALYTICS;
    }

    const res = await fetch('/api/applications/analytics');
    if (!res.ok) throw new Error('Failed to fetch analytics');
    return res.json();
  }

  static async applyForJob(
    jobId: string,
    jobTitle: string,
    company: string,
    logo: string,
    logoColor: string,
    salary: string,
    location: string
  ): Promise<Application> {
    if (DEV_MODE) {
      await mockDelay(400);
      const apps = this.getLocalApplications();
      
      const newApp: Application = {
        id: `app-${jobId}-${Date.now()}`,
        jobId,
        jobTitle,
        company,
        logo,
        logoColor,
        location,
        employmentType: 'Full-time',
        salary,
        appliedDate: new Date().toISOString().split('T')[0],
        lastUpdated: new Date().toISOString().split('T')[0],
        status: 'Applied',
        atsScore: 85,
        matchPercentage: 88,
        recruiter: {
          name: 'TalentAI Coordinator',
          email: 'support@talentai.com',
        },
        timeline: [
          { status: 'Applied', date: new Date().toISOString().split('T')[0], time: '12:00 PM', description: 'Application submitted successfully.', completed: true }
        ]
      };
      
      this.saveLocalApplications([newApp, ...apps]);
      return newApp;
    }

    return this.submitApplication(jobId).then((backendApp) => {
      const newApp: Application = {
        id: backendApp.id,
        jobId,
        jobTitle,
        company,
        logo,
        logoColor,
        location,
        employmentType: 'Full-time',
        salary,
        appliedDate: backendApp.applied_at ? backendApp.applied_at.split('T')[0] : new Date().toISOString().split('T')[0],
        lastUpdated: backendApp.updated_at ? backendApp.updated_at.split('T')[0] : new Date().toISOString().split('T')[0],
        status: 'Applied',
        atsScore: 85,
        matchPercentage: 88,
        recruiter: {
          name: 'TalentAI Coordinator',
          email: 'support@talentai.com',
        },
        timeline: [
          { status: 'Applied', date: new Date().toISOString().split('T')[0], time: '12:00 PM', description: 'Application submitted successfully.', completed: true }
        ]
      };
      const apps = this.getLocalApplications();
      this.saveLocalApplications([newApp, ...apps]);
      return newApp;
    });
  }

  /**
   * Submit candidate application to POST /api/v1/jobs/{job_id}/applications
   * Uses centralized apiClient.
   */
  static async submitApplication(
    jobId: string,
    payload: ApplicationSubmitPayload = {}
  ): Promise<BackendApplicationResponse> {
    const body: Record<string, unknown> = {};
    if (payload.resume_id) {
      body.resume_id = payload.resume_id;
    }
    if (payload.cover_letter !== undefined && payload.cover_letter !== null) {
      const trimmed = payload.cover_letter.trim();
      if (trimmed) {
        body.cover_letter = trimmed;
      }
    }

    const res = await apiClient.post(`/api/v1/jobs/${jobId}/applications`, body);

    if (!res.ok) {
      let errorMessage = 'Failed to submit application';
      try {
        const errorData = (await res.json()) as {
          detail?: string | Array<{ msg?: string; message?: string }>;
          message?: string;
        };
        if (errorData?.detail) {
          if (Array.isArray(errorData.detail)) {
            errorMessage = errorData.detail.map((d) => d.msg || d.message || '').join(', ');
          } else {
            errorMessage = String(errorData.detail);
          }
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

    return res.json();
  }
}
