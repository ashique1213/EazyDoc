import { apiClient } from "@/services/api";
import type {
  DoctorAppointmentItem,
  DoctorAppointmentsFilterParams,
  DoctorAppointmentsPageResponse,
  DoctorAvailabilityCalendarResponse,
  DoctorDashboardResponse,
  DoctorEarningsBreakdownResponse,
  DoctorEarningsOverviewResponse,
  DoctorSchedulesOverviewResponse,
  DoctorTimeOffCreatePayload,
  DoctorTimeOffRequestItem,
} from "./types";

export const doctorPortalApi = {
  getDashboard: async (clinicId?: string): Promise<DoctorDashboardResponse> => {
    const params = clinicId ? { clinic_id: clinicId } : undefined;
    const res = await apiClient.get<DoctorDashboardResponse>("/doctors/me/dashboard/", { params });
    return res.data;
  },

  leaveClinicAssociation: async (associationId: string, reason?: string): Promise<void> => {
    await apiClient.post(`/doctors/me/clinics/${associationId}/leave/`, {
      reason: reason ?? "",
    });
  },

  getAppointments: async (
    params?: DoctorAppointmentsFilterParams
  ): Promise<DoctorAppointmentsPageResponse> => {
    const cleanParams: Record<string, string | number> = {};
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null && v !== "" && v !== "ALL") {
          cleanParams[k] = v;
        }
      });
    }
    const res = await apiClient.get<DoctorAppointmentsPageResponse>("/doctors/me/appointments/", {
      params: cleanParams,
    });
    return res.data;
  },

  getAppointmentDetail: async (appointmentId: string): Promise<DoctorAppointmentItem> => {
    const res = await apiClient.get<{ success: boolean; data: DoctorAppointmentItem }>(
      `/doctors/me/appointments/${appointmentId}/`
    );
    return res.data.data;
  },

  confirmAppointment: async (appointmentId: string, reason?: string): Promise<DoctorAppointmentItem> => {
    const res = await apiClient.post<{ success: boolean; data: DoctorAppointmentItem }>(
      `/doctors/me/appointments/${appointmentId}/confirm/`,
      { reason: reason ?? "" }
    );
    return res.data.data;
  },

  completeAppointment: async (appointmentId: string): Promise<DoctorAppointmentItem> => {
    const res = await apiClient.post<{ success: boolean; data: DoctorAppointmentItem }>(
      `/doctors/me/appointments/${appointmentId}/complete/`
    );
    return res.data.data;
  },

  markNoShowAppointment: async (appointmentId: string): Promise<DoctorAppointmentItem> => {
    const res = await apiClient.post<{ success: boolean; data: DoctorAppointmentItem }>(
      `/doctors/me/appointments/${appointmentId}/no-show/`
    );
    return res.data.data;
  },

  getSchedulesOverview: async (clinicId?: string): Promise<DoctorSchedulesOverviewResponse> => {
    const params = clinicId ? { clinic_id: clinicId } : undefined;
    const res = await apiClient.get<DoctorSchedulesOverviewResponse>("/doctors/me/schedules/", { params });
    return res.data;
  },

  getAvailabilityCalendar: async (params: {
    start_date: string;
    end_date: string;
    clinic_id?: string;
  }): Promise<DoctorAvailabilityCalendarResponse> => {
    const res = await apiClient.get<DoctorAvailabilityCalendarResponse>("/doctors/me/availability/", {
      params,
    });
    return res.data;
  },

  getTimeOffRequests: async (params?: {
    clinic_id?: string;
    status?: string;
  }): Promise<DoctorTimeOffRequestItem[]> => {
    const res = await apiClient.get<{ success: boolean; data: DoctorTimeOffRequestItem[] }>(
      "/doctors/me/time-off/",
      { params }
    );
    return res.data.data;
  },

  submitTimeOffRequest: async (
    payload: DoctorTimeOffCreatePayload
  ): Promise<{
    affected_appointments_count: number;
    data: DoctorTimeOffRequestItem;
  }> => {
    const res = await apiClient.post<{
      success: boolean;
      affected_appointments_count: number;
      data: DoctorTimeOffRequestItem;
    }>("/doctors/me/time-off/", payload);
    return {
      affected_appointments_count: res.data.affected_appointments_count,
      data: res.data.data,
    };
  },

  cancelTimeOffRequest: async (requestId: string): Promise<DoctorTimeOffRequestItem> => {
    const res = await apiClient.delete<{ success: boolean; data: DoctorTimeOffRequestItem }>(
      `/doctors/me/time-off/${requestId}/`
    );
    return res.data.data;
  },

  getEarningsOverview: async (params?: {
    clinic_id?: string;
    date_from?: string;
    date_to?: string;
  }): Promise<DoctorEarningsOverviewResponse> => {
    const res = await apiClient.get<DoctorEarningsOverviewResponse>("/doctors/me/earnings/", { params });
    return res.data;
  },

  getEarningsBreakdown: async (params?: {
    clinic_id?: string;
    date_from?: string;
    date_to?: string;
  }): Promise<DoctorEarningsBreakdownResponse> => {
    const res = await apiClient.get<DoctorEarningsBreakdownResponse>("/doctors/me/earnings/breakdown/", {
      params,
    });
    return res.data;
  },
};
