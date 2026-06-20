import axios from "axios";

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const API = `${BASE}/api/v1`;

export const api = axios.create({ baseURL: API });

// Dashboard
export const getDashboardStats = () => api.get("/analytics/dashboard").then((r) => r.data);
export const getWeeklyTrend = () => api.get("/analytics/weekly-trend").then((r) => r.data);
export const getConversionFunnel = () => api.get("/analytics/funnel").then((r) => r.data);

// Discovery
export const runDiscovery = () => api.post("/discovery/run").then((r) => r.data);
export const getJobs = (params?: Record<string, unknown>) =>
  api.get("/discovery/jobs", { params }).then((r) => r.data);
export const getFlaggedJobs = () => api.get("/discovery/jobs/flagged").then((r) => r.data);
export const dismissJob = (id: string) => api.patch(`/discovery/jobs/${id}/dismiss`).then((r) => r.data);
export const flagJob = (id: string) => api.patch(`/discovery/jobs/${id}/flag`).then((r) => r.data);

// Networking
export const getProspects = (companyId?: string) =>
  api.get("/networking/prospects", { params: { company_id: companyId } }).then((r) => r.data);
export const getContacts = (params?: Record<string, unknown>) =>
  api.get("/networking/contacts", { params }).then((r) => r.data);
export const getPendingRequests = () =>
  api.get("/networking/connection-requests/pending").then((r) => r.data);
export const approveRequest = (id: string) =>
  api.post(`/networking/connection-requests/${id}/approve`).then((r) => r.data);
export const rejectRequest = (id: string) =>
  api.post(`/networking/connection-requests/${id}/reject`).then((r) => r.data);
export const generateNote = (contactId: string) =>
  api.post(`/networking/generate-note?contact_id=${contactId}`).then((r) => r.data);
export const sendApprovedConnections = () =>
  api.post("/networking/automation/send-approved").then((r) => r.data);

// Applications
export const getApplications = (params?: Record<string, unknown>) =>
  api.get("/applications/", { params }).then((r) => r.data);
export const createApplication = (data: Record<string, unknown>) =>
  api.post("/applications/", data).then((r) => r.data);
export const updateApplication = (id: string, data: Record<string, unknown>) =>
  api.patch(`/applications/${id}`, data).then((r) => r.data);
export const deleteApplication = (id: string) =>
  api.delete(`/applications/${id}`).then((r) => r.data);
export const getCompanyResearch = (applicationId: string) =>
  api.get(`/applications/${applicationId}/research`).then((r) => r.data);

// Follow-ups
export const getPendingFollowUps = () => api.get("/follow-ups/pending").then((r) => r.data);
export const generateDrafts = () => api.post("/follow-ups/generate-drafts").then((r) => r.data);
export const sendFollowUp = (id: string, message?: string) =>
  api.post(`/follow-ups/${id}/send`, null, { params: { message } }).then((r) => r.data);
export const skipFollowUp = (id: string) =>
  api.post(`/follow-ups/${id}/skip`).then((r) => r.data);
export const editDraft = (id: string, message: string) =>
  api.patch(`/follow-ups/${id}/edit-draft`, null, { params: { message } }).then((r) => r.data);

// Companies
export const getCompanies = () => api.get("/companies/").then((r) => r.data);
