# Doctor Portal Permissions & Security

## Role & Object-Level Authorization

- All `/api/v1/doctors/me/*` routes require `IsAuthenticatedUser` + `IsDoctor` (`request.user.role == "DOCTOR"`) and look up the single global `Doctor` profile linked to `request.user`.
- Clinic filtering parameters (`?clinic_id=...`) are checked against `DoctorClinic.objects.filter(doctor=doctor, clinic_id=clinic_id)` — unaffiliated clinic IDs fail with `403 Forbidden`.
- Appointment endpoints verify `appointment.doctor_id == doctor.id` before returning details or permitting confirm/complete/no-show transitions.
- Time-off request endpoints enforce `time_off.doctor_id == doctor.id` for doctors and `check_clinic_access(user, clinic, ClinicStaffPermission.MANAGE_SCHEDULES)` on clinic review endpoints.

## Profile, Verification & Privacy Safeguards

- `DoctorPortalProfileView.patch` explicitly rejects modifications to `role`, `is_verified`, `verification_status`, `verified_by`, `verified_at`, `is_staff`, and `is_superuser`.
- Changing `registration_number` or `registration_council` on a `VERIFIED` profile automatically resets `verification_status` to `PENDING` (`is_verified=False`), removing public eligibility until Super Admin re-verifies.
- Private verification documents (`DoctorDocument`) remain excluded from public serializers.
- Patient phone numbers are excluded from list views and surfaced only on detail views for active scheduled consultations (`CONFIRMED`, `PENDING_CONFIRMATION`, `RESCHEDULE_REQUIRED`).
- Sensitive portal endpoints use DRF user throttling (`doctor_sensitive: 30/hour`).
