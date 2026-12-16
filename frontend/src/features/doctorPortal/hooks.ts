import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { doctorPortalApi } from "./api";
import type {
  DoctorAppointmentsFilterParams,
  DoctorTimeOffCreatePayload,
} from "./types";

export const doctorPortalKeys = {
  all: ["doctorPortal"] as const,
  dashboard: (clinicId?: string) => [...doctorPortalKeys.all, "dashboard", clinicId ?? "all"] as const,
  appointments: (params?: DoctorAppointmentsFilterParams) =>
    [...doctorPortalKeys.all, "appointments", params] as const,
  appointmentDetail: (id?: string) => [...doctorPortalKeys.all, "appointment", id] as const,
  schedules: (clinicId?: string) => [...doctorPortalKeys.all, "schedules", clinicId ?? "all"] as const,
  availability: (startDate: string, endDate: string, clinicId?: string) =>
    [...doctorPortalKeys.all, "availability", startDate, endDate, clinicId ?? "all"] as const,
  timeOff: (clinicId?: string, status?: string) =>
    [...doctorPortalKeys.all, "time-off", clinicId ?? "all", status ?? "all"] as const,
  earnings: (clinicId?: string, dateFrom?: string, dateTo?: string) =>
    [...doctorPortalKeys.all, "earnings", clinicId ?? "all", dateFrom ?? "", dateTo ?? ""] as const,
  earningsBreakdown: (clinicId?: string, dateFrom?: string, dateTo?: string) =>
    [...doctorPortalKeys.all, "earnings-breakdown", clinicId ?? "all", dateFrom ?? "", dateTo ?? ""] as const,
};

export function useDoctorDashboard(clinicId?: string) {
  return useQuery({
    queryKey: doctorPortalKeys.dashboard(clinicId),
    queryFn: () => doctorPortalApi.getDashboard(clinicId),
  });
}

export function useLeaveDoctorClinic() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ associationId, reason }: { associationId: string; reason?: string }) =>
      doctorPortalApi.leaveClinicAssociation(associationId, reason),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["doctorClinics"] });
      qc.invalidateQueries({ queryKey: doctorPortalKeys.all });
    },
  });
}

export function useDoctorAppointments(params?: DoctorAppointmentsFilterParams) {
  return useQuery({
    queryKey: doctorPortalKeys.appointments(params),
    queryFn: () => doctorPortalApi.getAppointments(params),
  });
}

export function useDoctorAppointmentDetail(appointmentId?: string) {
  return useQuery({
    queryKey: doctorPortalKeys.appointmentDetail(appointmentId),
    queryFn: () => doctorPortalApi.getAppointmentDetail(appointmentId!),
    enabled: Boolean(appointmentId),
  });
}

export function useConfirmDoctorAppointment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ appointmentId, reason }: { appointmentId: string; reason?: string }) =>
      doctorPortalApi.confirmAppointment(appointmentId, reason),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: doctorPortalKeys.all });
    },
  });
}

export function useCompleteDoctorAppointment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (appointmentId: string) => doctorPortalApi.completeAppointment(appointmentId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: doctorPortalKeys.all });
      qc.invalidateQueries({ queryKey: ["appointments"] });
    },
  });
}

export function useMarkNoShowDoctorAppointment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (appointmentId: string) => doctorPortalApi.markNoShowAppointment(appointmentId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: doctorPortalKeys.all });
      qc.invalidateQueries({ queryKey: ["appointments"] });
    },
  });
}

export function useDoctorSchedulesOverview(clinicId?: string) {
  return useQuery({
    queryKey: doctorPortalKeys.schedules(clinicId),
    queryFn: () => doctorPortalApi.getSchedulesOverview(clinicId),
  });
}

export function useDoctorAvailabilityCalendar(
  startDate: string,
  endDate: string,
  clinicId?: string,
  enabled = true
) {
  return useQuery({
    queryKey: doctorPortalKeys.availability(startDate, endDate, clinicId),
    queryFn: () =>
      doctorPortalApi.getAvailabilityCalendar({
        start_date: startDate,
        end_date: endDate,
        clinic_id: clinicId || undefined,
      }),
    enabled: enabled && Boolean(startDate && endDate),
  });
}

export function useDoctorTimeOffRequests(clinicId?: string, status?: string) {
  return useQuery({
    queryKey: doctorPortalKeys.timeOff(clinicId, status),
    queryFn: () =>
      doctorPortalApi.getTimeOffRequests({
        clinic_id: clinicId || undefined,
        status: status || undefined,
      }),
  });
}

export function useSubmitDoctorTimeOff() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: DoctorTimeOffCreatePayload) => doctorPortalApi.submitTimeOffRequest(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: doctorPortalKeys.all });
    },
  });
}

export function useCancelDoctorTimeOff() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (requestId: string) => doctorPortalApi.cancelTimeOffRequest(requestId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: doctorPortalKeys.all });
    },
  });
}

export function useDoctorEarningsOverview(clinicId?: string, dateFrom?: string, dateTo?: string) {
  return useQuery({
    queryKey: doctorPortalKeys.earnings(clinicId, dateFrom, dateTo),
    queryFn: () =>
      doctorPortalApi.getEarningsOverview({
        clinic_id: clinicId || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      }),
  });
}

export function useDoctorEarningsBreakdown(clinicId?: string, dateFrom?: string, dateTo?: string) {
  return useQuery({
    queryKey: doctorPortalKeys.earningsBreakdown(clinicId, dateFrom, dateTo),
    queryFn: () =>
      doctorPortalApi.getEarningsBreakdown({
        clinic_id: clinicId || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      }),
  });
}
