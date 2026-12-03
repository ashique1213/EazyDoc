import type { AppointmentStatus, PaymentStatus } from "@/features/appointments/types";
import type { PaginatedResponse } from "@/features/discovery/types";

export interface PatientDoctorCard {
  id: string;
  full_name: string;
  specialization: string;
  qualifications: string;
  profile_photo: string | null;
  years_of_experience: number;
}

export interface PatientClinicBranch {
  id: string;
  name: string;
  slug: string;
  branch_code: string;
  organization_name: string | null;
  address_line_1: string;
  address_line_2: string | null;
  city: string;
  state: string;
  pincode: string;
  country: string;
  phone: string;
  timezone: string;
}

export interface PatientAppointmentItem {
  id: string;
  booking_reference: string;
  consultation_type: string;
  status: AppointmentStatus;
  payment_status: PaymentStatus;
  payment_method: string | null;
  refund_status: string;
  refund_message: string;
  receipt_available: boolean;
  start_at: string;
  end_at: string;
  local_date: string;
  local_start_time: string;
  local_end_time: string;
  duration_minutes: number;
  consultation_fee: string;
  currency: string;
  patient_note: string;
  cancellation_reason: string;
  cancelled_at: string | null;
  reschedule_required: boolean;
  cancellation_cutoff: string | null;
  is_cancellable: boolean;
  cancellation_ineligible_reason: string;
  is_reschedulable: boolean;
  reschedule_ineligible_reason: string;
  has_review: boolean;
  review_id: string | null;
  can_review: boolean;
  review_editable: boolean;
  doctor: PatientDoctorCard;
  clinic: PatientClinicBranch;
  created_at: string;
  updated_at: string;
}

export interface PatientActivityItem {
  id: string;
  category: string;
  title: string;
  description: string;
  related_object_type: string;
  related_object_id: string;
  action_url: string;
  is_read: boolean;
  created_at: string;
}

export interface PatientDashboardResponse {
  success: boolean;
  kpis: {
    total_appointments: number;
    upcoming_appointments: number;
    completed_appointments: number;
    cancelled_appointments: number;
    no_show_appointments: number;
    pending_payments: number;
    saved_doctors: number;
  };
  upcoming_appointments: PatientAppointmentItem[];
  recent_activity: PatientActivityItem[];
}

export interface PatientAppointmentsFilterParams {
  category?: "upcoming" | "completed" | "cancelled" | "no_show" | "all";
  status?: string;
  payment_status?: string;
  doctor_id?: string;
  clinic_id?: string;
  date_from?: string;
  date_to?: string;
  search?: string;
  ordering?: string;
  page?: number;
  page_size?: number;
}

export interface CalendarEventItem {
  id: string;
  booking_reference: string;
  status: AppointmentStatus;
  payment_status: PaymentStatus;
  doctor_id: string;
  doctor_name: string;
  specialization: string;
  clinic_id: string;
  clinic_name: string;
  branch_code: string;
  clinic_timezone: string;
  start_at: string;
  end_at: string;
  local_date: string;
  local_start_time: string;
  local_end_time: string;
}

export interface PatientCalendarResponse {
  success: boolean;
  start_date: string;
  end_date: string;
  count: number;
  events: CalendarEventItem[];
}

export interface AppointmentReceiptPayload {
  document_type: "PAYMENT_RECEIPT" | "BOOKING_CONFIRMATION";
  receipt_available: boolean;
  receipt_unavailable_reason: string;
  booking_confirmation: {
    booking_reference: string;
    appointment_id: string;
    appointment_status: AppointmentStatus;
    payment_status: PaymentStatus;
    patient_name: string;
    doctor_name: string;
    doctor_specialization: string;
    clinic_name: string;
    branch_code: string;
    organization_name: string | null;
    clinic_address: string;
    clinic_phone: string;
    clinic_timezone: string;
    appointment_date: string;
    appointment_time: string;
    consultation_fee: string;
    currency: string;
    booked_at: string;
  };
  payment_receipt: {
    receipt_number: string;
    payment_id: string;
    transaction_reference: string;
    order_reference: string;
    payment_method: string;
    gateway_name: string;
    amount_paid: string;
    currency: string;
    status: PaymentStatus;
    paid_at: string;
    refund_status: string;
    refund_message: string;
  } | null;
}

export interface FavoriteDoctorLocation {
  clinic_id: string;
  clinic_name: string;
  city: string;
  consultation_fee: string;
}

export interface FavoriteDoctorItem {
  id: string;
  doctor_id: string;
  full_name: string;
  specialization: string;
  qualifications: string;
  years_of_experience: number;
  profile_photo: string | null;
  is_currently_available: boolean;
  availability_notice: string;
  average_rating: number;
  review_count: number;
  min_consultation_fee: string | null;
  practice_locations: FavoriteDoctorLocation[];
  created_at: string;
}

export type GenderChoice = "" | "MALE" | "FEMALE" | "OTHER" | "PREFER_NOT_TO_SAY";
export type ReviewDisplayPreference = "FIRST_LAST_INITIAL" | "FIRST_NAME" | "ANONYMOUS";

export interface PatientProfileData {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone: string | null;
  role: string;
  is_email_verified: boolean;
  phone_verified: boolean;
  phone_verified_at: string | null;
  profile_image: string | null;
  date_of_birth: string | null;
  gender: GenderChoice;
  address_line_1: string;
  address_line_2: string;
  city: string;
  state: string;
  postal_code: string;
  emergency_contact_name: string;
  emergency_contact_phone: string;
  emergency_contact_relation: string;
  review_display_preference: ReviewDisplayPreference;
  default_anonymous_reviews: boolean;
  updated_at: string;
}

export interface PatientProfileUpdatePayload {
  first_name?: string;
  last_name?: string;
  email?: string;
  phone?: string | null;
  date_of_birth?: string | null;
  gender?: GenderChoice;
  address_line_1?: string;
  address_line_2?: string;
  city?: string;
  state?: string;
  postal_code?: string;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  emergency_contact_relation?: string;
}

export interface AccountDeletionRequestItem {
  id: string;
  status: "PENDING" | "APPROVED" | "REJECTED" | "CANCELLED";
  reason: string;
  identity_confirmed: boolean;
  retention_acknowledged: boolean;
  requested_at: string;
  reviewed_at: string | null;
}

export interface PatientSettingsData {
  account: {
    email: string;
    is_email_verified: boolean;
    phone: string | null;
    phone_verified: boolean;
  };
  notifications: {
    email_enabled: boolean;
    in_app_enabled: boolean;
    appointment_reminders_enabled: boolean;
    appointment_updates_enabled: boolean;
    payment_updates_enabled: boolean;
    clinic_announcements_enabled: boolean;
    review_responses_enabled: boolean;
    updated_at: string;
  };
  privacy: {
    review_display_preference: ReviewDisplayPreference;
    default_anonymous_reviews: boolean;
  };
  deletion_request: AccountDeletionRequestItem | null;
}

export interface PatientSettingsUpdatePayload {
  email_enabled?: boolean;
  in_app_enabled?: boolean;
  appointment_reminders_enabled?: boolean;
  appointment_updates_enabled?: boolean;
  payment_updates_enabled?: boolean;
  clinic_announcements_enabled?: boolean;
  review_responses_enabled?: boolean;
  review_display_preference?: ReviewDisplayPreference;
  default_anonymous_reviews?: boolean;
}

export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
}

export interface AccountDeletionPayload {
  password: string;
  reason?: string;
  confirm_deletion: boolean;
  deactivate_immediately?: boolean;
}

export type PatientActivityPageResponse = Omit<PaginatedResponse<PatientActivityItem>, "next" | "previous">;
