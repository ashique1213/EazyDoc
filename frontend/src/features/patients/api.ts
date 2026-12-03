import apiClient from "@/services/api";
import type { PaginatedResponse } from "@/features/discovery/types";
import type {
  AccountDeletionPayload,
  AccountDeletionRequestItem,
  AppointmentReceiptPayload,
  ChangePasswordPayload,
  FavoriteDoctorItem,
  PatientActivityPageResponse,
  PatientAppointmentItem,
  PatientAppointmentsFilterParams,
  PatientCalendarResponse,
  PatientDashboardResponse,
  PatientProfileData,
  PatientProfileUpdatePayload,
  PatientSettingsData,
  PatientSettingsUpdatePayload,
} from "./types";

export const patientsApi = {
  // Dashboard & Activity
  getDashboard: async (): Promise<PatientDashboardResponse> => {
    const res = await apiClient.get<PatientDashboardResponse>("/patients/dashboard/");
    return res.data;
  },

  getActivity: async (params?: { page?: number; page_size?: number }): Promise<PatientActivityPageResponse> => {
    const res = await apiClient.get<PatientActivityPageResponse>("/patients/activity/", { params });
    return res.data;
  },

  // Self-Service Appointments & Calendar
  getAppointments: async (
    params?: PatientAppointmentsFilterParams
  ): Promise<PaginatedResponse<PatientAppointmentItem>> => {
    const cleanParams: Record<string, string | number> = {};
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null && v !== "" && v !== "ALL") {
          cleanParams[k] = v;
        }
      });
    }
    const res = await apiClient.get<PaginatedResponse<PatientAppointmentItem>>("/patients/appointments/", {
      params: cleanParams,
    });
    return res.data;
  },

  getAppointmentDetail: async (appointmentId: string): Promise<PatientAppointmentItem> => {
    const res = await apiClient.get<PatientAppointmentItem>(`/patients/appointments/${appointmentId}/`);
    return res.data;
  },

  getCalendarEvents: async (startDate: string, endDate: string): Promise<PatientCalendarResponse> => {
    const res = await apiClient.get<PatientCalendarResponse>("/patients/appointments/calendar/", {
      params: { start_date: startDate, end_date: endDate },
    });
    return res.data;
  },

  // Booking Confirmation & Payment Receipt
  getAppointmentReceipt: async (appointmentId: string): Promise<AppointmentReceiptPayload> => {
    const res = await apiClient.get<{ success: boolean; data: AppointmentReceiptPayload }>(
      `/patients/appointments/${appointmentId}/receipt/`
    );
    return res.data.data;
  },

  downloadAppointmentReceiptPdf: async (appointmentId: string, bookingReference: string): Promise<void> => {
    const response = await apiClient.get(`/patients/appointments/${appointmentId}/receipt/`, {
      params: { download: "pdf" },
      responseType: "blob",
    });
    const blob = new Blob([response.data], { type: "application/pdf" });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `eazydoc-receipt-${bookingReference}.pdf`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },

  openAppointmentReceiptHtml: async (appointmentId: string): Promise<void> => {
    const response = await apiClient.get(`/patients/appointments/${appointmentId}/receipt/`, {
      params: { download: "html" },
      responseType: "blob",
    });
    const blob = new Blob([response.data], { type: "text/html" });
    const url = window.URL.createObjectURL(blob);
    window.open(url, "_blank", "noopener,noreferrer");
  },

  // Saved Doctors / Favorites
  getFavorites: async (): Promise<{ count: number; results: FavoriteDoctorItem[] }> => {
    const res = await apiClient.get<{ success: boolean; count: number; results: FavoriteDoctorItem[] }>(
      "/patients/favorites/"
    );
    return { count: res.data.count, results: res.data.results };
  },

  addFavorite: async (doctorId: string): Promise<FavoriteDoctorItem> => {
    const res = await apiClient.post<{ success: boolean; data: FavoriteDoctorItem }>(
      `/patients/favorites/${doctorId}/`
    );
    return res.data.data;
  },

  removeFavorite: async (doctorId: string): Promise<void> => {
    await apiClient.delete(`/patients/favorites/${doctorId}/`);
  },

  // Profile & Photo
  getProfile: async (): Promise<PatientProfileData> => {
    const res = await apiClient.get<{ success: boolean; data: PatientProfileData }>("/patients/profile/");
    return res.data.data;
  },

  updateProfile: async (payload: PatientProfileUpdatePayload): Promise<PatientProfileData> => {
    const res = await apiClient.patch<{ success: boolean; data: PatientProfileData }>(
      "/patients/profile/",
      payload
    );
    return res.data.data;
  },

  uploadProfileImage: async (file: File): Promise<PatientProfileData> => {
    const formData = new FormData();
    formData.append("profile_image", file);
    const res = await apiClient.post<{ success: boolean; data: PatientProfileData }>(
      "/patients/profile/image/",
      formData,
      { headers: { "Content-Type": "multipart/form-data" } }
    );
    return res.data.data;
  },

  // Settings, Password, Export & Account Deletion
  getSettings: async (): Promise<PatientSettingsData> => {
    const res = await apiClient.get<{ success: boolean; data: PatientSettingsData }>("/patients/settings/");
    return res.data.data;
  },

  updateSettings: async (payload: PatientSettingsUpdatePayload): Promise<PatientSettingsData> => {
    const res = await apiClient.patch<{ success: boolean; data: PatientSettingsData }>(
      "/patients/settings/",
      payload
    );
    return res.data.data;
  },

  changePassword: async (payload: ChangePasswordPayload): Promise<{ success: boolean; message: string }> => {
    const res = await apiClient.post<{ success: boolean; message: string }>(
      "/patients/settings/change-password/",
      payload
    );
    return res.data;
  },

  exportAccountData: async (): Promise<Record<string, unknown>> => {
    const res = await apiClient.get<{ success: boolean; data: Record<string, unknown> }>(
      "/patients/account/export/"
    );
    return res.data.data;
  },

  downloadAccountDataExport: async (): Promise<void> => {
    const payload = await patientsApi.exportAccountData();
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", "eazydoc-patient-data-export.json");
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },

  submitDeletionRequest: async (
    payload: AccountDeletionPayload
  ): Promise<{ success: boolean; message: string; data: AccountDeletionRequestItem }> => {
    const res = await apiClient.post<{
      success: boolean;
      message: string;
      data: AccountDeletionRequestItem;
    }>("/patients/account/deletion-request/", payload);
    return res.data;
  },
};
