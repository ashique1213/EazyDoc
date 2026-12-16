import type { AppointmentStatus, PaymentStatus } from "@/features/appointments/types";
import type { PaginatedResponse } from "@/features/discovery/types";

export interface DoctorClinicBrief {
  id: string;
  name: string;
  slug?: string;
  branch_code?: string;
  is_main_branch?: boolean;
  organization_name?: string | null;
  address_line_1: string;
  address_line_2?: string | null;
  city: string;
  state: string;
  pincode: string;
  phone: string;
  status?: string;
  timezone: string;
  is_publicly_bookable?: boolean;
}

export interface DoctorPortalClinicAssociation {
  id: string;
  status: "INVITED" | "ACTIVE" | "REJECTED" | "REMOVED" | "SUSPENDED";
  consultation_fee: string;
  follow_up_fee: string;
  appointment_duration_minutes: number;
  invitation_message: string;
  invited_by_name: string | null;
  accepted_at: string | null;
  rejected_at: string | null;
  removed_at: string | null;
  created_at: string;
  active_shifts_count: number;
  schedule_status: "CONFIGURED" | "UNCONFIGURED";
  clinic: DoctorClinicBrief;
}

export interface DoctorAppointmentHistoryItem {
  id: string;
  event_type: string;
  previous_status: string;
  new_status: string;
  actor_name: string;
  actor_role: string;
  reason: string;
  is_exception: boolean;
  created_at: string;
}

export interface DoctorAppointmentItem {
  id: string;
  booking_reference: string;
  status: AppointmentStatus;
  payment_status: PaymentStatus;
  consultation_type: string;
  consultation_fee: string;
  currency: string;
  start_at: string;
  end_at: string;
  local_date: string;
  local_start_time: string;
  local_end_time: string;
  duration_minutes: number;
  reschedule_required: boolean;
  cancellation_reason: string;
  cancelled_at: string | null;
  patient_note: string;
  can_confirm: boolean;
  can_complete: boolean;
  can_mark_no_show: boolean;
  can_report_unavailability: boolean;
  patient: {
    display_name: string;
    first_name: string;
    last_name_initial: string;
    phone?: string | null;
  };
  clinic: DoctorClinicBrief;
  history?: DoctorAppointmentHistoryItem[];
  created_at: string;
  updated_at: string;
}

export interface DoctorAppointmentsFilterParams {
  category?: "today" | "upcoming" | "completed" | "cancelled" | "no_show" | "all";
  clinic_id?: string;
  status?: string;
  payment_status?: string;
  date?: string;
  date_from?: string;
  date_to?: string;
  search?: string;
  page?: number;
  page_size?: number;
}

export interface DoctorTodayShiftItem {
  schedule_id: string;
  clinic_id: string;
  clinic_name: string;
  branch_code?: string;
  timezone: string;
  start_time: string;
  end_time: string;
  slot_duration_minutes: number;
  buffer_minutes: number;
}

export interface DoctorDashboardResponse {
  success: boolean;
  selected_clinic_id: string | null;
  kpis: {
    total_appointments: number;
    today_appointments: number;
    upcoming_appointments: number;
    completed_appointments: number;
    cancelled_appointments: number;
    no_show_appointments: number;
    active_clinics_count: number;
    average_rating: number;
    total_published_reviews: number;
    estimated_consultation_earnings: string;
    earnings_currency: string;
    earnings_is_estimate: boolean;
    settlement_status: string;
  };
  today_appointments: DoctorAppointmentItem[];
  today_shifts: DoctorTodayShiftItem[];
  upcoming_appointments: DoctorAppointmentItem[];
  recent_reviews: Array<{
    id: string;
    overall_rating: number;
    review_title: string;
    review_text: string;
    author_display: string;
    clinic_name: string;
    has_response: boolean;
    created_at: string;
  }>;
  clinic_associations: DoctorPortalClinicAssociation[];
  recent_notifications: Array<{
    id: string;
    title: string;
    message: string;
    notification_type: string;
    is_read: boolean;
    action_url: string;
    created_at: string;
  }>;
}

export interface DoctorSchedulesOverviewResponse {
  success: boolean;
  clinics: DoctorPortalClinicAssociation[];
  schedules: Array<{
    id: string;
    doctor_clinic_id: string;
    clinic_id: string;
    clinic_name: string;
    clinic_timezone: string;
    day_of_week: number;
    day_name: string;
    start_time: string;
    end_time: string;
    effective_from: string | null;
    effective_until: string | null;
    slot_duration_minutes: number;
    buffer_minutes: number;
    max_patients_per_slot: number;
    is_active: boolean;
  }>;
  blocked_slots: Array<{
    id: string;
    clinic_id: string;
    clinic_name: string;
    date: string;
    start_time: string;
    end_time: string | null;
    reason: string;
  }>;
  unavailabilities: Array<{
    id: string;
    clinic_id: string | null;
    clinic_name: string;
    start_datetime: string;
    end_datetime: string;
    reason: string;
    reason_display: string;
    notes: string;
  }>;
}

export interface DoctorAvailabilitySlot {
  schedule_id: string;
  start_time: string;
  end_time: string;
  start_datetime_utc: string;
  end_datetime_utc: string;
  duration_minutes: number;
  is_available: boolean;
  reason: string | null;
}

export interface DoctorAvailabilityCalendarResponse {
  success: boolean;
  start_date: string;
  end_date: string;
  days: Array<{
    date: string;
    day_of_week: number;
    day_name: string;
    total_slots: number;
    available_slots_count: number;
    booked_slots_count: number;
    blocked_or_leave_count: number;
    clinics: Array<{
      clinic_id: string;
      clinic_name: string;
      timezone: string;
      total_slots: number;
      available_slots_count: number;
      booked_slots_count: number;
      blocked_or_leave_count: number;
      is_eligible: boolean;
      eligibility_error: string | null;
      slots: DoctorAvailabilitySlot[];
    }>;
  }>;
}

export type TimeOffLeaveType =
  | "FULL_DAY"
  | "PARTIAL_DAY"
  | "MULTI_DAY"
  | "TEMPORARY_UNAVAILABILITY";

export type TimeOffReasonCategory =
  | "SICK_LEAVE"
  | "EMERGENCY"
  | "CONFERENCE"
  | "PERSONAL"
  | "CLINIC_CLOSURE"
  | "OTHER";

export type TimeOffRequestStatus = "PENDING" | "APPROVED" | "REJECTED" | "CANCELLED";

export interface DoctorTimeOffRequestItem {
  id: string;
  doctor_id: string;
  doctor_name: string;
  clinic_id: string;
  clinic_name: string;
  branch_code: string;
  clinic_timezone: string;
  doctor_clinic_id: string;
  leave_type: TimeOffLeaveType;
  leave_type_display: string;
  start_datetime: string;
  end_datetime: string;
  reason: TimeOffReasonCategory;
  reason_display: string;
  notes: string;
  status: TimeOffRequestStatus;
  status_display: string;
  reviewed_by_name: string | null;
  reviewed_at: string | null;
  review_notes: string;
  unavailability_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface DoctorTimeOffCreatePayload {
  clinic_id: string;
  leave_type: TimeOffLeaveType;
  start_datetime: string;
  end_datetime: string;
  reason: TimeOffReasonCategory;
  notes?: string;
}

export interface DoctorEarningsOverviewResponse {
  success: boolean;
  selected_clinic_id: string | null;
  summary: {
    completed_consultations: number;
    gross_consultation_value: string;
    collected_payment_amount: string;
    pending_payment_value: string;
    refunded_amount: string;
    platform_commission_amount: string;
    clinic_calculated_share: string;
    estimated_doctor_earnings: string;
    paid_out_amount: string;
    currency: string;
    is_estimate: boolean;
    settlement_status: string;
    disclaimer: string;
  };
  payment_status_counts: {
    paid: number;
    pending: number;
    not_required: number;
    refunded: number;
  };
}

export interface DoctorEarningsBreakdownResponse {
  success: boolean;
  by_clinic: Array<{
    clinic_id: string;
    clinic_name: string;
    branch_code: string;
    consultations: number;
    gross_value: string;
    collected_amount: string;
    platform_commission: string;
    estimated_earnings: string;
  }>;
  by_date: Array<{
    date: string;
    consultations: number;
    gross_value: string;
    collected_amount: string;
    estimated_earnings: string;
  }>;
  by_month: Array<{
    month: string;
    consultations: number;
    gross_value: string;
    collected_amount: string;
    estimated_earnings: string;
  }>;
}

export type DoctorAppointmentsPageResponse = PaginatedResponse<DoctorAppointmentItem>;
