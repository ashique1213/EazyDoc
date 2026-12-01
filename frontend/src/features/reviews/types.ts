import type { PaginatedResponse } from "@/features/discovery/types";

export type ReviewStatus = "PUBLISHED" | "HIDDEN" | "FLAGGED" | "REMOVED";

export type ReviewReportReason =
  | "SPAM"
  | "ABUSIVE_LANGUAGE"
  | "FAKE_REVIEW"
  | "PERSONAL_INFO"
  | "IRRELEVANT"
  | "OTHER";

export type ReviewReportStatus =
  | "PENDING"
  | "REVIEWED"
  | "DISMISSED"
  | "ACTION_TAKEN";

export interface ReviewResponseItem {
  id: string;
  responder_display_name: string;
  responder_role: string;
  response_text: string;
  created_at: string;
  updated_at: string;
}

export interface ReviewItem {
  id: string;
  author_display_name: string;
  is_anonymous: boolean;
  is_verified_booking: boolean;
  overall_rating: number;
  communication_rating: number | null;
  punctuality_rating: number | null;
  service_rating: number | null;
  review_title: string;
  review_text: string;
  doctor_id: string;
  doctor_name: string;
  doctor_specialization: string;
  clinic_id: string;
  branch_id: string;
  clinic_name: string;
  branch_name: string;
  branch_code: string;
  organization_id: string | null;
  organization_name: string | null;
  response: ReviewResponseItem | null;
  created_at: string;
  updated_at: string;
  // Authenticated / privileged fields
  appointment_id?: string;
  appointment_date?: string;
  status?: ReviewStatus;
  is_editable?: boolean;
  edit_window_expires_at?: string;
  moderation_reason?: string;
}

export interface ReviewReportItem {
  id: string;
  review_id: string;
  review_snippet: string;
  review_status: ReviewStatus;
  review_overall_rating: number;
  doctor_name: string;
  clinic_id: string;
  clinic_name: string;
  reporter_display: string;
  reason: ReviewReportReason;
  description: string;
  status: ReviewReportStatus;
  moderation_note: string;
  created_at: string;
  resolved_at: string | null;
}

export interface AdminReviewItem extends ReviewItem {
  patient_email: string;
  moderated_by_email: string | null;
  moderated_at: string | null;
  pending_reports_count: number;
  total_reports_count: number;
  reports: ReviewReportItem[];
}

export interface ReviewAuditLogItem {
  id: string;
  review_id: string;
  actor_name: string;
  actor_role: string;
  action: string;
  previous_status: string;
  new_status: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface RatingDistributionItem {
  stars: number;
  count: number;
  percentage: number;
}

export interface RatingSummary {
  scope: "DOCTOR" | "BRANCH" | "ORGANIZATION";
  average_rating: number;
  total_reviews: number;
  dimension_averages: {
    communication: number | null;
    punctuality: number | null;
    service: number | null;
  };
  star_counts: Record<"5" | "4" | "3" | "2" | "1", number>;
  rating_distribution: RatingDistributionItem[];
  doctor_id?: string;
  doctor_name?: string;
  branch_id?: string;
  clinic_name?: string;
  branch_code?: string;
  organization_id?: string;
  organization_name?: string;
  organization?: (RatingSummary & { id: string; name: string }) | null;
  branches?: Array<{
    branch_id: string;
    branch_name: string;
    branch_code: string;
    average_rating: number;
    total_reviews: number;
  }>;
}

export interface CreateReviewPayload {
  appointment_id: string;
  overall_rating: number;
  communication_rating?: number | null;
  punctuality_rating?: number | null;
  service_rating?: number | null;
  review_title?: string;
  review_text: string;
  is_anonymous?: boolean;
}

export interface UpdateReviewPayload {
  overall_rating?: number;
  communication_rating?: number | null;
  punctuality_rating?: number | null;
  service_rating?: number | null;
  review_title?: string;
  review_text?: string;
  is_anonymous?: boolean;
}

export interface ReportReviewPayload {
  reason: ReviewReportReason;
  description?: string;
}

export interface ReviewResponsePayload {
  response_text: string;
}

export interface ModerateReviewPayload {
  status: ReviewStatus;
  moderation_reason: string;
}

export interface ResolveReportPayload {
  status: "REVIEWED" | "DISMISSED" | "ACTION_TAKEN";
  moderation_note?: string;
  review_action?: ReviewStatus | null;
}

export interface DoctorReviewDashboardResponse {
  success: boolean;
  summary: RatingSummary & {
    responded_count: number;
    awaiting_response_count: number;
    response_rate_pct: number;
    clinic_breakdown: Array<{
      clinic_id: string;
      clinic_name: string;
      city: string;
      average_rating: number;
      total_reviews: number;
    }>;
  };
  reviews: {
    count: number;
    total_pages: number;
    current_page: number;
    page_size: number;
    results: ReviewItem[];
  };
}

export interface ClinicReviewDashboardResponse {
  success: boolean;
  clinic: {
    id: string;
    name: string;
    branch_code: string;
    organization_id: string | null;
    organization_name: string | null;
  };
  branch_rating: RatingSummary;
  organization_rating: {
    organization_id: string;
    organization_name: string;
    average_rating: number;
    total_reviews: number;
    star_counts: Record<string, number>;
  } | null;
  response_metrics: {
    responded_count: number;
    awaiting_response_count: number;
    response_rate_pct: number;
  };
  branch_comparison: Array<{
    branch_id: string;
    branch_name: string;
    branch_code: string;
    average_rating: number;
    total_reviews: number;
  }>;
  doctor_comparison: Array<{
    doctor_id: string;
    doctor_name: string;
    specialization: string;
    average_rating: number;
    total_reviews: number;
    response_rate_pct: number;
  }>;
  reports: ReviewReportItem[];
  reviews: {
    count: number;
    total_pages: number;
    current_page: number;
    page_size: number;
    results: ReviewItem[];
  };
}

export interface AdminReviewListResponse extends PaginatedResponse<AdminReviewItem> {
  kpis: {
    total_reviews: number;
    published_reviews: number;
    flagged_reviews: number;
    hidden_reviews: number;
    removed_reviews: number;
    pending_reports: number;
    average_platform_rating: number;
  };
}

export interface ReviewAnalyticsData {
  period: {
    name: string;
    start_date: string;
    end_date: string;
    days_count: number;
  };
  summary: RatingSummary & {
    responded_count: number;
    awaiting_response_count: number;
    response_rate_pct: number;
  };
  moderation: {
    total: number;
    published: number;
    hidden: number;
    flagged: number;
    removed: number;
    pending_reports: number;
  };
  daily_trend: Array<{
    date: string;
    review_count: number;
    average_rating: number;
  }>;
  doctor_comparisons: Array<{
    doctor_id: string;
    doctor_name: string;
    specialization: string;
    average_rating: number;
    review_count: number;
    response_rate_pct: number;
  }>;
  branch_comparisons: Array<{
    clinic_id: string;
    clinic_name: string;
    city: string;
    branch_code: string;
    average_rating: number;
    review_count: number;
    response_rate_pct: number;
  }>;
}
