# Doctor Portal & Professional Dashboard

## Overview

The Doctor Portal enables authenticated `DOCTOR` users to manage multi-clinic schedules, clinic invitations, consultations, time-off requests, verified patient feedback, professional credentials, and estimated earnings from a single global doctor profile (`apps.doctors.models.Doctor`).

## Dashboard Metrics & Clinic Filtering

Endpoint: `GET /api/v1/doctors/me/dashboard/?clinic_id=<optional>`

Calculates metrics directly from PostgreSQL/SQLite database aggregates (scoped by `doctor` and optionally narrowed to a verified affiliated `clinic_id`):
- `total_appointments`, `today_appointments` (evaluated in each clinic's operating timezone), `upcoming_appointments`, `completed_appointments`, `cancelled_appointments`, `no_show_appointments`
- `active_clinics_count`
- `average_rating` and `total_published_reviews` (published reviews only)
- `estimated_consultation_earnings` (`earnings_is_estimate=true`, pending clinic payout)

Includes today's shifts, today's consultations, upcoming appointments, recent published reviews, active/invited clinic associations, and recent notifications.

## Multi-Clinic Associations

- `GET /api/v1/doctors/me/clinics/` — lists `INVITED`, `ACTIVE`, `REJECTED`, `REMOVED`, and `SUSPENDED` affiliations with clinic address, fees, slot duration, and `schedule_status` (`CONFIGURED` vs `UNCONFIGURED`).
- `GET /api/v1/doctors/me/clinic-invitations/`
- `POST /api/v1/doctors/me/clinic-invitations/<association_id>/accept/`
- `POST /api/v1/doctors/me/clinic-invitations/<association_id>/reject/`
- `POST /api/v1/doctors/me/clinics/<association_id>/leave/` — ends an `ACTIVE` affiliation (`REMOVED`), deactivates shifts solely on that clinic, preserves historical appointments, and blocks departure if future active appointments remain unresolved.

## Frontend Navigation

- `/doctor` — Modern multi-clinic dashboard (`DoctorPage`)
- `/doctor/appointments` & `/doctor/appointments/:appointmentId` — Categorized list, filters, visit workflow, and audit history
- `/doctor/schedules` — Master schedule, leaves, and Day/Week/Month slot availability calendar
- `/doctor/clinics` — Associations, invitations, and leave workflow
- `/doctor/time-off` — Time-off request form and status tracking
- `/doctor/earnings` — Estimated earnings charts and clinic/date/month breakdowns
- `/doctor/reviews` — Verified patient review dashboard and responses
- `/doctor/profile`, `/doctor/verification`, `/doctor/notifications`, `/doctor/settings`
