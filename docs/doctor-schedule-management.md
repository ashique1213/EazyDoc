# Doctor Schedule & Time-Off Management

## Authoritative Slot Engine Reuse

Endpoints:
- `GET /api/v1/doctors/me/schedules/?clinic_id=<optional>` — returns active recurring `DoctorSchedule` shifts (day, start/end times, buffer minutes, slot duration), upcoming `BlockedSlot` entries, and active `DoctorUnavailability` windows.
- `GET /api/v1/doctors/me/availability/?clinic_id=<optional>&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&view=day|week|month` — bounded up to 42 days, invoking `apps.schedules.services.generate_doctor_availability_slots` per clinic association so slot durations, cross-clinic travel buffers, booked appointments, blocked slots, and approved leaves match booking behavior exactly.

## Time-Off Request & Clinic Approval Workflow

Model: `apps.schedules.models.DoctorTimeOffRequest`

Statuses: `PENDING` -> `APPROVED` / `REJECTED` / `CANCELLED`.
Leave types: `FULL_DAY`, `PARTIAL_DAY`, `MULTI_DAY`, `TEMPORARY_UNAVAILABILITY`.

### Doctor Endpoints
- `GET / POST /api/v1/doctors/me/time-off/`
- `GET / PATCH / DELETE /api/v1/doctors/me/time-off/<request_id>/` (allows withdrawing `PENDING` requests)

### Clinic Review Endpoints
- `GET /api/v1/clinics/<clinic_id>/time-off-requests/`
- `POST /api/v1/clinics/<clinic_id>/time-off-requests/<request_id>/approve/`
- `POST /api/v1/clinics/<clinic_id>/time-off-requests/<request_id>/reject/`

When a clinic approves a request:
1. A synced `DoctorUnavailability` entry is atomically created for `(doctor, clinic)`.
2. Overlapping active appointments are never silently cancelled — they enter `RESCHEDULE_REQUIRED` via `report_doctor_unavailability_for_appointment` so patients are notified and permitted exception rescheduling.
3. The doctor receives an idempotent `TIME_OFF_APPROVED` (or `TIME_OFF_REJECTED`) notification.
