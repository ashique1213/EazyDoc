# Patient Portal Architecture & Overview

## Overview

The EazyDoc Patient Portal gives authenticated `PATIENT` accounts a unified self-service workspace to view dashboard KPIs, monitor recent account activity, manage appointments across multiple clinics and timezones, bookmark saved doctors, download server-generated booking confirmations and payment receipts, and control profile, notification, and privacy settings.

All patient portal endpoints enforce `IsAuthenticatedUser` + `IsPatient` permissions and scope every database query strictly to `request.user`.

## Key Features & Frontend Routes

| Feature | Route | Primary Component / Page |
| --- | --- | --- |
| Dashboard Overview & Recent Activity | `/patient` | `PatientPage` (`frontend/src/pages/PatientPage.tsx`) |
| Appointment Self-Service & Filters | `/my-appointments`, `/patient/appointments` | `PatientAppointmentsPage` |
| Monthly / Weekly / Agenda Calendar | `/patient/calendar` | `AppointmentCalendar`, `PatientCalendarPage` |
| Appointment Details, Cutoffs & Receipts | `/appointments/:appointmentId` | `AppointmentDetailPage`, `AppointmentReceiptSection` |
| Saved Doctors (Favorites) | `/patient/favorites` | `SavedDoctorsPage`, `SavedDoctorCard` |
| Profile & Verified Photo Upload | `/patient/profile` | `PatientProfilePage`, `PatientProfileForm` |
| Settings, Notifications, Privacy & Data Export | `/patient/settings` | `PatientSettingsPage`, `NotificationPreferences` |
| Patient Reviews | `/patient/reviews` | `PatientReviewsPage` |

## Dashboard & Activity Endpoints

- `GET /api/v1/patients/dashboard/`
  Returns patient-scoped KPI counts (`total_appointments`, `upcoming_appointments`, `completed_appointments`, `cancelled_appointments`, `no_show_appointments`, `pending_payments`, `saved_doctors`), the next 5 upcoming appointments, and the latest recent activity entries derived from `AppointmentHistory`, `Payment`, `PatientReview`, `ReviewResponse`, and `Notification` records.
- `GET /api/v1/patients/activity/`
  Paginated chronological feed of patient activity events.

## Saved Doctors (Favorites)

- Model: `apps.patients.models.PatientFavoriteDoctor` with `UniqueConstraint(fields=["patient", "doctor"], name="unique_patient_favorite_doctor")`.
- Endpoints:
  - `GET /api/v1/patients/favorites/`
  - `POST /api/v1/patients/favorites/<doctor_id>/`
  - `DELETE /api/v1/patients/favorites/<doctor_id>/`
- Discovery Integration: `GET /api/v1/public/doctors/` and `GET /api/v1/public/doctors/<doctor_id>/` include `is_favorited` computed cleanly in batch for authenticated `PATIENT` requests.
- Business Rules: Only verified, active doctors (`DoctorVerificationStatus.VERIFIED`, `is_verified=True`, `user.is_active=True`) can be bookmarked; previously saved doctors who are later suspended or deactivated display `is_currently_available=false` with an informative notice and booking disabled.
