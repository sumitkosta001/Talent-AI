export type ApplicationStatus =
  | 'Applied'
  | 'Application Viewed'
  | 'Under Review'
  | 'Screening'
  | 'Resume Shortlisted'
  | 'Shortlisted'
  | 'Assessment Pending'
  | 'Technical Interview'
  | 'HR Interview'
  | 'Final Interview'
  | 'Interview'
  | 'Offer Received'
  | 'Offer Accepted'
  | 'Offer Declined'
  | 'Hired'
  | 'Rejected'
  | 'Withdrawn'
  | 'Archived';

export interface Recruiter {
  name: string;
  email: string;
  phone?: string;
  avatar?: string;
}

export interface ApplicationTimeline {
  status: ApplicationStatus;
  date: string;
  time?: string;
  description: string;
  note?: string;
  isSystemEvent?: boolean;
  completed: boolean;
}

export interface Interview {
  id: string;
  date: string;
  time: string;
  type: 'Technical' | 'HR' | 'Managerial' | 'Online' | 'Offline';
  interviewer: string;
  link?: string;
  prepNotes?: string;
  status: 'Scheduled' | 'Completed' | 'Cancelled';
}

export interface Offer {
  salary: string;
  joiningDate: string;
  location: string;
  employmentType: string;
  deadline: string;
  letterUrl?: string;
  status: 'Pending' | 'Accepted' | 'Declined';
}

export interface Application {
  id: string;
  jobId: string;
  jobTitle: string;
  company: string;
  logo: string;
  logoColor: string;
  location: string;
  employmentType: string;
  salary: string;
  appliedDate: string;
  lastUpdated: string;
  status: ApplicationStatus;
  atsScore: number;
  matchPercentage: number;
  recruiter: Recruiter;
  notes?: string;
  timeline: ApplicationTimeline[];
  interview?: Interview;
  offer?: Offer;
  rejectionReason?: string;
  rejectionFeedback?: string;
  rejectionImprovement?: string[];
  archived?: boolean;
  resumeId?: string | null;
  resumeName?: string | null;
  coverLetter?: string | null;
  candidateOfferResponse?: 'accepted' | 'declined' | null;
  offerResponseAt?: string | null;
  offerResponseNote?: string | null;
}

export interface ApplicationFilter {
  search: string;
  status: string;
  location: string;
  company: string;
  appliedDate: string;
  workplace: 'All' | 'Remote' | 'Hybrid' | 'On-site';
  salaryMin: number;
  interviewStage: string;
}

export interface Analytics {
  applicationsPerMonth: { month: string; count: number }[];
  statusDistribution: { status: string; count: number }[];
  averageAtsScore: number;
  successRate: number;
  responseRate: number;
  interviewRatio: number;
}

export interface ApplicationSubmitPayload {
  resume_id?: string | null;
  cover_letter?: string | null;
}

export interface BackendApplicationResponse {
  id: string;
  candidate_id: string;
  job_id: string;
  resume_id?: string | null;
  status: string;
  cover_letter?: string | null;
  applied_at: string;
  updated_at: string;
  withdrawn_at?: string | null;
  candidate_name?: string | null;
  candidate_email?: string | null;
  candidate_phone?: string | null;
  candidate_headline?: string | null;
  candidate_bio?: string | null;
  candidate_location?: string | null;
  candidate_avatar_url?: string | null;
  candidate_skills?: string[] | null;
  candidate_experience?: string | null;
  ats_score?: number | null;
  resume_filename?: string | null;
  resume_mime_type?: string | null;
  resume_file_size_bytes?: number | null;
  candidate_offer_response?: string | null;
  offer_response_at?: string | null;
  offer_response_note?: string | null;
}

export interface BackendApplicationPaginatedResponse {
  items: BackendApplicationResponse[];
  total: number;
  page: number;
  size: number;
  total_pages: number;
}
