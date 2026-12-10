// DEV_MODE=false → real backend APIs are used for auth, profile, experience, education, skills
export const DEV_MODE = false;

// Some features (resume upload, projects, portfolio) don't have backend endpoints yet.
// These services always fall back to local/mock data regardless of DEV_MODE.
export const RESUME_BACKEND_READY = true;
export const PROJECTS_BACKEND_READY = false;
export const PORTFOLIO_BACKEND_READY = false;
export const NOTIFICATIONS_BACKEND_READY = true;

