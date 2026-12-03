import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { patientsApi } from "./api";
import type {
  AccountDeletionPayload,
  ChangePasswordPayload,
  PatientAppointmentsFilterParams,
  PatientProfileUpdatePayload,
  PatientSettingsUpdatePayload,
} from "./types";

export const patientKeys = {
  all: ["patients"] as const,
  dashboard: () => [...patientKeys.all, "dashboard"] as const,
  activity: (page?: number) => [...patientKeys.all, "activity", page] as const,
  appointments: (params?: PatientAppointmentsFilterParams) =>
    [...patientKeys.all, "appointments", params] as const,
  appointmentDetail: (id?: string) => [...patientKeys.all, "appointment-detail", id] as const,
  calendar: (startDate: string, endDate: string) =>
    [...patientKeys.all, "calendar", startDate, endDate] as const,
  receipt: (appointmentId?: string) => [...patientKeys.all, "receipt", appointmentId] as const,
  favorites: () => [...patientKeys.all, "favorites"] as const,
  profile: () => [...patientKeys.all, "profile"] as const,
  settings: () => [...patientKeys.all, "settings"] as const,
};

export function usePatientDashboard() {
  return useQuery({
    queryKey: patientKeys.dashboard(),
    queryFn: () => patientsApi.getDashboard(),
  });
}

export function usePatientActivity(page = 1) {
  return useQuery({
    queryKey: patientKeys.activity(page),
    queryFn: () => patientsApi.getActivity({ page }),
  });
}

export function usePatientAppointments(params?: PatientAppointmentsFilterParams) {
  return useQuery({
    queryKey: patientKeys.appointments(params),
    queryFn: () => patientsApi.getAppointments(params),
  });
}

export function usePatientAppointmentDetail(appointmentId?: string) {
  return useQuery({
    queryKey: patientKeys.appointmentDetail(appointmentId),
    queryFn: () => patientsApi.getAppointmentDetail(appointmentId!),
    enabled: Boolean(appointmentId),
  });
}

export function usePatientCalendar(startDate: string, endDate: string) {
  return useQuery({
    queryKey: patientKeys.calendar(startDate, endDate),
    queryFn: () => patientsApi.getCalendarEvents(startDate, endDate),
    enabled: Boolean(startDate && endDate),
  });
}

export function useAppointmentReceipt(appointmentId?: string) {
  return useQuery({
    queryKey: patientKeys.receipt(appointmentId),
    queryFn: () => patientsApi.getAppointmentReceipt(appointmentId!),
    enabled: Boolean(appointmentId),
  });
}

export function useFavoriteDoctors(enabled = true) {
  return useQuery({
    queryKey: patientKeys.favorites(),
    queryFn: () => patientsApi.getFavorites(),
    enabled,
  });
}

export function useAddFavoriteDoctor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (doctorId: string) => patientsApi.addFavorite(doctorId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: patientKeys.favorites() });
      qc.invalidateQueries({ queryKey: patientKeys.dashboard() });
      qc.invalidateQueries({ queryKey: ["discovery"] });
    },
  });
}

export function useRemoveFavoriteDoctor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (doctorId: string) => patientsApi.removeFavorite(doctorId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: patientKeys.favorites() });
      qc.invalidateQueries({ queryKey: patientKeys.dashboard() });
      qc.invalidateQueries({ queryKey: ["discovery"] });
    },
  });
}

export function usePatientProfile() {
  return useQuery({
    queryKey: patientKeys.profile(),
    queryFn: () => patientsApi.getProfile(),
  });
}

export function useUpdatePatientProfile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: PatientProfileUpdatePayload) => patientsApi.updateProfile(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: patientKeys.profile() });
      qc.invalidateQueries({ queryKey: patientKeys.settings() });
    },
  });
}

export function useUploadPatientProfileImage() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => patientsApi.uploadProfileImage(file),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: patientKeys.profile() });
    },
  });
}

export function usePatientSettings() {
  return useQuery({
    queryKey: patientKeys.settings(),
    queryFn: () => patientsApi.getSettings(),
  });
}

export function useUpdatePatientSettings() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: PatientSettingsUpdatePayload) => patientsApi.updateSettings(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: patientKeys.settings() });
      qc.invalidateQueries({ queryKey: patientKeys.profile() });
      qc.invalidateQueries({ queryKey: ["notifications", "preferences"] });
    },
  });
}

export function useChangePatientPassword() {
  return useMutation({
    mutationFn: (payload: ChangePasswordPayload) => patientsApi.changePassword(payload),
  });
}

export function useSubmitAccountDeletion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: AccountDeletionPayload) => patientsApi.submitDeletionRequest(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: patientKeys.settings() });
    },
  });
}
