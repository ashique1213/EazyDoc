export interface BranchSummary {
  id: string;
  name: string;
  slug: string;
  branch_code: string;
  is_main_branch: boolean;
  email: string;
  phone: string;
  city: string;
  state: string;
  pincode: string;
  status: "DRAFT" | "PENDING" | "APPROVED" | "REJECTED" | "SUSPENDED";
  is_verified: boolean;
  active_doctor_count: number;
  created_at: string;
}

export interface ClinicOrganization {
  id: string;
  name: string;
  slug: string;
  owner?: {
    id: string;
    email: string;
    first_name: string;
    last_name: string;
  };
  legal_name: string;
  business_registration_number: string;
  tax_id: string;
  phone: string;
  email: string;
  website: string;
  status: "ACTIVE" | "PENDING_VERIFICATION" | "SUSPENDED" | "INACTIVE";
  branch_count: number;
  branches: BranchSummary[];
  created_at: string;
  updated_at: string;
}

export interface BranchCreatePayload {
  name: string;
  branch_code?: string;
  email: string;
  phone: string;
  address_line_1: string;
  address_line_2?: string;
  city: string;
  state: string;
  pincode: string;
  country?: string;
  description?: string;
  timezone?: string;
}

export interface ClinicBranding {
  id: string;
  clinic_id: string;
  clinic_name: string;
  display_name: string;
  tagline: string;
  description: string;
  primary_color: string;
  secondary_color: string;
  accent_color: string;
  logo_url: string;
  header_banner_url: string;
  website_url: string;
  social_links: {
    facebook?: string;
    twitter?: string;
    instagram?: string;
    linkedin?: string;
    youtube?: string;
  };
  footer_text: string;
  is_custom_branding_enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface BranchSettings {
  id: string;
  clinic_id: string;
  booking_lead_time_hours: number;
  cancellation_lead_time_hours: number;
  allow_patient_cancellation: boolean;
  public_booking_enabled: boolean;
  auto_confirm_appointments: boolean;
  created_at: string;
  updated_at: string;
}

export interface ClinicDomain {
  id: string;
  clinic_id: string;
  clinic_name: string;
  domain_name: string;
  is_subdomain: boolean;
  verification_token: string;
  verification_status: "PENDING" | "VERIFIED" | "FAILED";
  verified_at: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface BranchAnalytics {
  clinic_id: string;
  clinic_name: string;
  branch_code: string;
  is_main_branch: boolean;
  organization_name: string | null;
  appointments: {
    total: number;
    completed: number;
    cancelled: number;
    confirmed: number;
    completion_rate_pct: number;
    cancellation_rate_pct: number;
  };
  financials: {
    total_gross_revenue: number;
    platform_commission: number;
    net_clinic_revenue: number;
    currency: string;
  };
  capacity: {
    active_doctors: number;
    utilization_rate_pct: number;
  };
}

export interface BranchApprovalAudit {
  id: string;
  action: "SUBMIT" | "APPROVE" | "REJECT" | "SUSPEND" | "REACTIVATE";
  performed_by_email: string;
  notes: string;
  created_at: string;
}
