# Doctor Appointment Workflow

## Listing & Filtering

Endpoint: `GET /api/v1/doctors/me/appointments/`

Query parameters:
- `category`: `today`, `upcoming`, `completed`, `cancelled`, `no_show`, or `all`
- `clinic_id` (validated against the doctor's clinic associations)
- `status`, `payment_status`, `date`, `date_from`, `date_to`, `search`

Detail endpoint: `GET /api/v1/doctors/me/appointments/<appointment_id>/`
Returns local clinic-timezone schedule strings (`local_date`, `local_start_time`, `local_end_time`), consultation fee snapshot, payment status, permitted operational patient info, and `AppointmentHistory` entries.

## Enforced State Transitions

1. **Confirm Visit** (`POST /api/v1/doctors/me/appointments/<id>/confirm/`):
   - Permitted from `PENDING_CONFIRMATION` or `RESCHEDULE_REQUIRED` -> `CONFIRMED`.
   - Rejects `CANCELLED`, `COMPLETED`, `NO_SHOW`, or duplicate `CONFIRMED` with HTTP `409 Conflict`.
2. **Complete Consultation** (`POST /api/v1/doctors/me/appointments/<id>/complete/`):
   - Permitted from `CONFIRMED` or `RESCHEDULE_REQUIRED` -> `COMPLETED`.
   - Rejects duplicate completion (`COMPLETED`), `CANCELLED`, `NO_SHOW`, and `PENDING_CONFIRMATION`.
3. **Mark No-Show** (`POST /api/v1/doctors/me/appointments/<id>/no-show/`):
   - Permitted from `CONFIRMED` -> `NO_SHOW`; invalidates scheduled pre-visit reminders.
4. **Report Unavailability** (`POST /api/v1/doctors/me/appointments/<id>/report-unavailability/`):
   - Transitions appointment to `RESCHEDULE_REQUIRED`, notifies patient, and grants exception rescheduling rights.

Every transition locks the appointment row with `select_for_update()` inside `transaction.atomic()`, appends an `AppointmentHistory` record with actor & role, and emits an audit log event.
