export type ApplicantStatus =
  | 'Applied'
  | 'Screening'
  | 'Under Review'
  | 'Shortlisted'
  | 'Interview Scheduled'
  | 'Offer Sent'
  | 'Hired'
  | 'Rejected'
  | 'Withdrawn'
  | 'Archived';

export interface ApplicationStatusHistoryRecord {
  id?: string;
  previous_status?: string | null;
  new_status?: string | null;
  status?: string | null;
  changed_at: string;
  changed_by?: string | null;
  note?: string | null;
}

export interface Applicant {
  id: string;
  candidateId?: string;
  jobId: string;
  jobTitle: string;
  name: string;
  email: string;
  phone: string;
  avatarUrl?: string;
  atsScore: number;
  matchPercentage: number;
  experience: string;
  skills: string[];
  status: ApplicantStatus;
  appliedDate: string;
  updatedDate?: string;
  bio?: string;
  coverLetter?: string | null;
  resumeId?: string | null;
  resumeName?: string | null;
  resumeUrl?: string;
  notes?: string;
  timeline: {
    stage: string;
    date: string;
    notes?: string;
  }[];
  history?: ApplicationStatusHistoryRecord[];
}

