# Patient Appointment Management, Calendar & Receipts

## Filtering & Self-Service Actions

Endpoint: `GET /api/v1/patients/appointments/`

Supported query parameters:
- `category`: `upcoming`, `completed`, `cancelled`, `no_show`, or `all`
- `status`: specific `AppointmentStatus` value
- `payment_status`: `PAID`, `PENDING`, `FAILED`, `REFUND_PENDING`, `REFUNDED`, `PARTIALLY_REFUNDED`
- `doctor_id`, `clinic_id`: filter by specific provider or clinic branch
- `date_from`, `date_to`: YYYY-MM-DD bounds
- `search`: matches booking reference (`EZD-...`), doctor name, or clinic name
- `ordering`: `start_at`, `-start_at`, `created_at`, `-created_at`
- `page`, `page_size`

Endpoint: `GET /api/v1/patients/appointments/<appointment_id>/`
Returns complete appointment metadata including `clinic.timezone`, `local_date`, `local_start_time`, `local_end_time`, `cancellation_cutoff`, `is_cancellable`, `cancellation_ineligible_reason`, `is_reschedulable`, `reschedule_ineligible_reason`, `refund_status`, `refund_message`, `receipt_available`, and review eligibility flags.

## Cutoff & Rescheduling Enforcement

Patient-initiated cancellations and reschedules reuse `apps.appointments.services`:
- Standard cutoff: `11:59:59 PM` on the day before the appointment in `clinic.timezone`.
- Authorized exceptions (`reschedule_required=True` or `RESCHEDULE_REQUIRED` status) bypass cutoff restrictions when triggered by doctor/clinic unavailability.
- All cutoff checks, slot availability validation, and state transitions are enforced atomically on the backend.

## Multi-Timezone Appointment Calendar

Endpoint: `GET /api/v1/patients/appointments/calendar/?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`

- Bounded to a maximum 93-day window.
- Fetches with a +/-1 UTC day buffer around requested bounds and converts each appointment to `clinic.timezone` via Python `zoneinfo` before returning `local_date`, `local_start_time`, `local_end_time`, and `clinic_timezone`.
- Rendered in `AppointmentCalendar` (`/patient/calendar` and List/Calendar toggle on `/my-appointments`) supporting Month grid, Week view, and Agenda list fallback.

## Booking Confirmations & Payment Receipts

Endpoint: `GET /api/v1/patients/appointments/<appointment_id>/receipt/`
- `?download=pdf`: returns a server-generated PDF (`application/pdf`, `%PDF-1.4`).
- `?download=html`: returns a printable HTML document.
- Default (no `download` parameter): returns structured JSON (`booking_confirmation` + optional `payment_receipt`).

Verification rule:
- Official `PAYMENT_RECEIPT` data is only included when a `Payment` record exists with `status` in `{PAID, REFUNDED, PARTIALLY_REFUNDED}`.
- Pending, unpaid, or failed appointments return `document_type="BOOKING_CONFIRMATION"`, `receipt_available=false`, and `payment_receipt=null`.
