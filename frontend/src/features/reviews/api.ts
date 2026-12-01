import apiClient from "@/services/api";
import type { PaginatedResponse } from "@/features/discovery/types";
import type { AnalyticsFilterParams } from "@/features/analytics/types";
import type {
  AdminReviewItem,
  AdminReviewListResponse,
  ClinicReviewDashboardResponse,
  CreateReviewPayload,
  DoctorReviewDashboardResponse,
  ModerateReviewPayload,
  RatingSummary,
  ReportReviewPayload,
  ResolveReportPayload,
  ReviewAnalyticsData,
  ReviewAuditLogItem,
  ReviewItem,
  ReviewReportItem,
  ReviewResponseItem,
  ReviewResponsePayload,
  UpdateReviewPayload,
} from "./types";

export interface ReviewListQueryParams {
  page?: number;
  page_size?: number;
  rating?: number | string;
  ordering?: string;
  search?: string;
  clinic_id?: string;
  doctor_id?: string;
  branch_id?: string;
  status?: string;
  awaiting_response?: boolean | string;
  scope?: "branch" | "organization";
}

export const reviewsApi = {
  // Patient endpoints
  createReview: async (payload: CreateReviewPayload): Promise<ReviewItem> => {
    const res = await apiClient.post<ReviewItem>("/reviews/", payload);
    return res.data;
  },

  getMyReviews: async (params?: ReviewListQueryParams): Promise<PaginatedResponse<ReviewItem>> => {
    const res = await apiClient.get<PaginatedResponse<ReviewItem>>("/reviews/my-reviews/", { params });
    return res.data;
  },

  getReviewDetail: async (reviewId: string): Promise<ReviewItem> => {
    const res = await apiClient.get<ReviewItem>(`/reviews/${reviewId}/`);
    return res.data;
  },

  updateReview: async (reviewId: string, payload: UpdateReviewPayload): Promise<ReviewItem> => {
    const res = await apiClient.patch<ReviewItem>(`/reviews/${reviewId}/`, payload);
    return res.data;
  },

  reportReview: async (reviewId: string, payload: ReportReviewPayload): Promise<ReviewReportItem> => {
    const res = await apiClient.post<ReviewReportItem>(`/reviews/${reviewId}/report/`, payload);
    return res.data;
  },

  // Doctor & Clinic Owner responses
  createResponse: async (reviewId: string, payload: ReviewResponsePayload): Promise<ReviewResponseItem> => {
    const res = await apiClient.post<ReviewResponseItem>(`/reviews/${reviewId}/response/`, payload);
    return res.data;
  },

  updateResponse: async (reviewId: string, payload: ReviewResponsePayload): Promise<ReviewResponseItem> => {
    const res = await apiClient.patch<ReviewResponseItem>(`/reviews/${reviewId}/response/`, payload);
    return res.data;
  },

  // Public Doctor, Clinic & Branch reviews and ratings
  getDoctorReviews: async (doctorId: string, params?: ReviewListQueryParams): Promise<PaginatedResponse<ReviewItem>> => {
    const res = await apiClient.get<PaginatedResponse<ReviewItem>>(`/doctors/${doctorId}/reviews/`, { params });
    return res.data;
  },

  getDoctorRating: async (doctorId: string): Promise<RatingSummary> => {
    const res = await apiClient.get<{ success: boolean; data: RatingSummary }>(`/doctors/${doctorId}/rating/`);
    return res.data.data;
  },

  getClinicReviews: async (clinicId: string, params?: ReviewListQueryParams): Promise<PaginatedResponse<ReviewItem>> => {
    const res = await apiClient.get<PaginatedResponse<ReviewItem>>(`/clinics/${clinicId}/reviews/`, { params });
    return res.data;
  },

  getClinicRating: async (clinicId: string): Promise<RatingSummary> => {
    const res = await apiClient.get<{ success: boolean; data: RatingSummary }>(`/clinics/${clinicId}/rating/`);
    return res.data.data;
  },

  getBranchReviews: async (branchId: string, params?: ReviewListQueryParams): Promise<PaginatedResponse<ReviewItem>> => {
    const res = await apiClient.get<PaginatedResponse<ReviewItem>>(`/branches/${branchId}/reviews/`, { params });
    return res.data;
  },

  getBranchRating: async (branchId: string): Promise<RatingSummary> => {
    const res = await apiClient.get<{ success: boolean; data: RatingSummary }>(`/branches/${branchId}/rating/`);
    return res.data.data;
  },

  // Dashboards
  getDoctorDashboard: async (params?: ReviewListQueryParams): Promise<DoctorReviewDashboardResponse> => {
    const res = await apiClient.get<DoctorReviewDashboardResponse>("/reviews/doctor-dashboard/", { params });
    return res.data;
  },

  getClinicDashboard: async (
    clinicId: string,
    params?: ReviewListQueryParams
  ): Promise<ClinicReviewDashboardResponse> => {
    const res = await apiClient.get<ClinicReviewDashboardResponse>(`/reviews/clinic-dashboard/${clinicId}/`, { params });
    return res.data;
  },

  // Super Admin Moderation
  getAdminReviews: async (
    params?: ReviewListQueryParams & { reported_only?: boolean }
  ): Promise<AdminReviewListResponse> => {
    const res = await apiClient.get<AdminReviewListResponse>("/admin/reviews/", { params });
    return res.data;
  },

  getAdminReports: async (params?: {
    status?: string;
    reason?: string;
    search?: string;
    page?: number;
  }): Promise<PaginatedResponse<ReviewReportItem>> => {
    const res = await apiClient.get<PaginatedResponse<ReviewReportItem>>("/admin/reports/", { params });
    return res.data;
  },

  moderateReview: async (reviewId: string, payload: ModerateReviewPayload): Promise<AdminReviewItem> => {
    const res = await apiClient.patch<AdminReviewItem>(`/admin/reviews/${reviewId}/moderate/`, payload);
    return res.data;
  },

  resolveReport: async (reportId: string, payload: ResolveReportPayload): Promise<ReviewReportItem> => {
    const res = await apiClient.patch<ReviewReportItem>(`/admin/reports/${reportId}/resolve/`, payload);
    return res.data;
  },

  getReviewAuditLogs: async (reviewId: string): Promise<ReviewAuditLogItem[]> => {
    const res = await apiClient.get<{ success: boolean; data: ReviewAuditLogItem[] }>(
      `/admin/reviews/${reviewId}/audit-logs/`
    );
    return res.data.data;
  },

  // Review Analytics
  getAdminReviewAnalytics: async (params?: AnalyticsFilterParams): Promise<ReviewAnalyticsData> => {
    const res = await apiClient.get<{ success: boolean; data: ReviewAnalyticsData }>(
      "/admin/analytics/reviews/",
      { params }
    );
    return res.data.data;
  },

  getClinicReviewAnalytics: async (
    clinicId: string,
    params?: AnalyticsFilterParams & { scope?: "branch" | "organization" }
  ): Promise<ReviewAnalyticsData> => {
    const res = await apiClient.get<{ success: boolean; data: ReviewAnalyticsData }>(
      `/clinics/${clinicId}/analytics/reviews/`,
      { params }
    );
    return res.data.data;
  },
};
