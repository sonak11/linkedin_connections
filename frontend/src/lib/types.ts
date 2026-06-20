export interface Company {
  id: string;
  name: string;
  domain?: string;
  industry?: string;
  linkedin_url?: string;
  careers_url?: string;
  priority_score: number;
  is_target: boolean;
}

export interface JobListing {
  id: string;
  company: { id: string; name: string };
  title: string;
  location?: string;
  remote_type?: string;
  role_type?: string;
  sponsorship_available?: boolean;
  application_url?: string;
  deadline?: string;
  source?: string;
  match_score?: number;
  is_flagged: boolean;
  discovered_at: string;
}

export interface Contact {
  id: string;
  company_id: string;
  company_name?: string;
  full_name: string;
  role?: string;
  team?: string;
  linkedin_url?: string;
  email?: string;
  university?: string;
  is_rutgers_alum: boolean;
  is_recruiter: boolean;
  is_engineering_manager: boolean;
  connection_status: "not_connected" | "pending" | "connected" | "rejected";
  priority_score: number;
  profile_headline?: string;
  mutual_connections: number;
  ai_ml_team: boolean;
}

export interface ProspectScore {
  contact: Contact;
  score: number;
  score_breakdown: Record<string, number>;
  generated_note: string;
  character_count: number;
  confidence: number;
}

export interface ConnectionRequest {
  request_id: string;
  contact: {
    id: string;
    name: string;
    role: string;
    company: string;
    linkedin_url?: string;
    priority_score: number;
    is_rutgers_alum: boolean;
    is_recruiter: boolean;
  };
  note: string;
  character_count: number;
  confidence_score: number;
  created_at: string;
}

export type ApplicationStatus =
  | "interested"
  | "networking"
  | "referral_requested"
  | "referral_received"
  | "applied"
  | "oa_received"
  | "interview"
  | "offer"
  | "rejected"
  | "withdrawn";

export interface Application {
  id: string;
  company: { id: string; name: string };
  role: string;
  role_type?: string;
  status: ApplicationStatus;
  applied_date?: string;
  interview_date?: string;
  recruiter_name?: string;
  referral_name?: string;
  referral_used: boolean;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface FollowUp {
  id: string;
  contact_id: string;
  contact_name: string;
  contact_role?: string;
  follow_up_type: string;
  day_offset?: number;
  scheduled_date?: string;
  draft_message?: string;
  status: string;
}

export interface DashboardStats {
  total_applications: number;
  applications_by_status: Record<string, number>;
  active_networking_contacts: number;
  total_connections_sent: number;
  total_connections_accepted: number;
  connection_acceptance_rate: number;
  total_messages_sent: number;
  total_responses_received: number;
  response_rate: number;
  referrals_requested: number;
  referrals_received: number;
  interviews_scheduled: number;
  offers_received: number;
  interview_conversion_rate: number;
  offer_conversion_rate: number;
  jobs_discovered_today: number;
  jobs_discovered_week: number;
  high_match_jobs: number;
  pending_follow_ups: number;
  connections_sent_today: number;
}
