import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { AnalyticsFilterParams } from "@/features/analytics/types";
import { reviewsApi, type ReviewListQueryParams } from "./api";
import type {
  CreateReviewPayload,
  ModerateReviewPayload,
  ReportReviewPayload,
  ResolveReportPayload,
  ReviewResponsePayload,
  UpdateReviewPayload,
} from "./types";

export const reviewKeys = {
  all: ["reviews"] as const,
  myReviews: (params?: ReviewListQueryParams) => [...reviewKeys.all, "my", params] as const,
  detail: (reviewId?: string) => [...reviewKeys.all, "detail", reviewId] as const,
  doctorReviews: (doctorId?: string, params?: ReviewListQueryParams) =>
    [...reviewKeys.all, "doctor", doctorId, params] as const,
  doctorRating: (doctorId?: string) => [...reviewKeys.all, "doctor-rating", doctorId] as const,
  clinicReviews: (clinicId?: string, params?: ReviewListQueryParams) =>
    [...reviewKeys.all, "clinic", clinicId, params] as const,
  clinicRating: (clinicId?: string) => [...reviewKeys.all, "clinic-rating", clinicId] as const,
  branchReviews: (branchId?: string, params?: ReviewListQueryParams) =>
    [...reviewKeys.all, "branch", branchId, params] as const,
  branchRating: (branchId?: string) => [...reviewKeys.all, "branch-rating", branchId] as const,
  doctorDashboard: (params?: ReviewListQueryParams) =>
    [...reviewKeys.all, "doctor-dashboard", params] as const,
  clinicDashboard: (clinicId?: string, params?: ReviewListQueryParams) =>
    [...reviewKeys.all, "clinic-dashboard", clinicId, params] as const,
  adminReviews: (params?: ReviewListQueryParams & { reported_only?: boolean }) =>
    [...reviewKeys.all, "admin-reviews", params] as const,
  adminReports: (params?: Record<string, string | number | undefined>) =>
    [...reviewKeys.all, "admin-reports", params] as const,
  auditLogs: (reviewId?: string) => [...reviewKeys.all, "audit-logs", reviewId] as const,
  adminAnalytics: (params?: AnalyticsFilterParams) =>
    [...reviewKeys.all, "admin-analytics", params] as const,
  clinicAnalytics: (clinicId?: string, params?: AnalyticsFilterParams & { scope?: "branch" | "organization" }) =>
    [...reviewKeys.all, "clinic-analytics", clinicId, params] as const,
};

export function useMyReviews(params?: ReviewListQueryParams) {
  return useQuery({
    queryKey: reviewKeys.myReviews(params),
    queryFn: () => reviewsApi.getMyReviews(params),
  });
}

export function useReviewDetail(reviewId?: string) {
  return useQuery({
    queryKey: reviewKeys.detail(reviewId),
    queryFn: () => reviewsApi.getReviewDetail(reviewId!),
    enabled: Boolean(reviewId),
  });
}

export function useDoctorReviews(doctorId?: string, params?: ReviewListQueryParams) {
  return useQuery({
    queryKey: reviewKeys.doctorReviews(doctorId, params),
    queryFn: () => reviewsApi.getDoctorReviews(doctorId!, params),
    enabled: Boolean(doctorId),
  });
}

export function useDoctorRating(doctorId?: string) {
  return useQuery({
    queryKey: reviewKeys.doctorRating(doctorId),
    queryFn: () => reviewsApi.getDoctorRating(doctorId!),
    enabled: Boolean(doctorId),
  });
}

export function useClinicReviews(clinicId?: string, params?: ReviewListQueryParams) {
  return useQuery({
    queryKey: reviewKeys.clinicReviews(clinicId, params),
    queryFn: () => reviewsApi.getClinicReviews(clinicId!, params),
    enabled: Boolean(clinicId),
  });
}

export function useClinicRating(clinicId?: string) {
  return useQuery({
    queryKey: reviewKeys.clinicRating(clinicId),
    queryFn: () => reviewsApi.getClinicRating(clinicId!),
    enabled: Boolean(clinicId),
  });
}

export function useBranchReviews(branchId?: string, params?: ReviewListQueryParams) {
  return useQuery({
    queryKey: reviewKeys.branchReviews(branchId, params),
    queryFn: () => reviewsApi.getBranchReviews(branchId!, params),
    enabled: Boolean(branchId),
  });
}

export function useBranchRating(branchId?: string) {
  return useQuery({
    queryKey: reviewKeys.branchRating(branchId),
    queryFn: () => reviewsApi.getBranchRating(branchId!),
    enabled: Boolean(branchId),
  });
}

export function useDoctorReviewDashboard(params?: ReviewListQueryParams) {
  return useQuery({
    queryKey: reviewKeys.doctorDashboard(params),
    queryFn: () => reviewsApi.getDoctorDashboard(params),
  });
}

export function useClinicReviewDashboard(clinicId?: string | null, params?: ReviewListQueryParams) {
  return useQuery({
    queryKey: reviewKeys.clinicDashboard(clinicId ?? undefined, params),
    queryFn: () => reviewsApi.getClinicDashboard(clinicId!, params),
    enabled: Boolean(clinicId),
  });
}

export function useAdminReviews(params?: ReviewListQueryParams & { reported_only?: boolean }) {
  return useQuery({
    queryKey: reviewKeys.adminReviews(params),
    queryFn: () => reviewsApi.getAdminReviews(params),
  });
}

export function useAdminReports(params?: { status?: string; reason?: string; search?: string; page?: number }) {
  return useQuery({
    queryKey: reviewKeys.adminReports(params),
    queryFn: () => reviewsApi.getAdminReports(params),
  });
}

export function useReviewAuditLogs(reviewId?: string) {
  return useQuery({
    queryKey: reviewKeys.auditLogs(reviewId),
    queryFn: () => reviewsApi.getReviewAuditLogs(reviewId!),
    enabled: Boolean(reviewId),
  });
}

export function useAdminReviewAnalytics(params?: AnalyticsFilterParams) {
  return useQuery({
    queryKey: reviewKeys.adminAnalytics(params),
    queryFn: () => reviewsApi.getAdminReviewAnalytics(params),
  });
}

export function useClinicReviewAnalytics(
  clinicId?: string | null,
  params?: AnalyticsFilterParams & { scope?: "branch" | "organization" }
) {
  return useQuery({
    queryKey: reviewKeys.clinicAnalytics(clinicId ?? undefined, params),
    queryFn: () => reviewsApi.getClinicReviewAnalytics(clinicId!, params),
    enabled: Boolean(clinicId),
  });
}

export function useCreateReview() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateReviewPayload) => reviewsApi.createReview(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: reviewKeys.all });
      qc.invalidateQueries({ queryKey: ["appointments"] });
    },
  });
}

export function useUpdateReview() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ reviewId, payload }: { reviewId: string; payload: UpdateReviewPayload }) =>
      reviewsApi.updateReview(reviewId, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: reviewKeys.all });
    },
  });
}

export function useReportReview() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ reviewId, payload }: { reviewId: string; payload: ReportReviewPayload }) =>
      reviewsApi.reportReview(reviewId, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: reviewKeys.all });
    },
  });
}

export function useSubmitReviewResponse() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      reviewId,
      payload,
      isEdit,
    }: {
      reviewId: string;
      payload: ReviewResponsePayload;
      isEdit: boolean;
    }) =>
      isEdit
        ? reviewsApi.updateResponse(reviewId, payload)
        : reviewsApi.createResponse(reviewId, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: reviewKeys.all });
    },
  });
}

export function useModerateReview() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ reviewId, payload }: { reviewId: string; payload: ModerateReviewPayload }) =>
      reviewsApi.moderateReview(reviewId, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: reviewKeys.all });
    },
  });
}

export function useResolveReport() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ reportId, payload }: { reportId: string; payload: ResolveReportPayload }) =>
      reviewsApi.resolveReport(reportId, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: reviewKeys.all });
    },
  });
}
