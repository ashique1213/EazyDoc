# Patient Profile & Settings

## Patient Profile (`PatientProfile`)

Model: `apps.patients.models.PatientProfile` (`OneToOneField` to `User`).

Allowed self-service fields (`PatientProfileUpdateSerializer`):
- Identity & contact (on `User`): `first_name`, `last_name`, `email`, `phone`
- Demographics & address (on `PatientProfile`): `date_of_birth`, `gender`, `address_line_1`, `address_line_2`, `city`, `state`, `postal_code`
- Emergency contact (on `PatientProfile`): `emergency_contact_name`, `emergency_contact_phone`, `emergency_contact_relation`

Security guards:
- `PatientProfileUpdateSerializer` explicitly rejects requests containing protected account fields (`role`, `status`, `is_verified`, `is_staff`, `is_superuser`, `is_active`) with HTTP `400`.
- Changing `email` resets `is_verified=False` and clears email verification timestamp so re-verification is required.
- Profile photo upload (`POST /api/v1/patients/profile/image/`) reuses `apps.doctors.validators.validate_doctor_photo` (2 MB max size, `.jpg/.jpeg/.png/.webp`, Pillow image signature verification).

## Notification Preferences & Account Settings

Endpoint: `GET/PATCH /api/v1/patients/settings/`

Notification preferences reuse the existing `apps.notifications.models.NotificationPreference` model rather than duplicating storage:
- `email_enabled`
- `in_app_enabled`
- `appointment_reminders_enabled`
- `appointment_updates_enabled`
- `payment_updates_enabled`
- `clinic_announcements_enabled`
- `review_responses_enabled` (enforced in `NotificationService.send_notification` for `NotificationType.REVIEW_RESPONSE_ADDED`).

Password Management:
- `POST /api/v1/patients/settings/change-password/` validates `current_password`, enforces Django password validators, and logs an audit event (`PATIENT_SENSITIVE` throttled at `20/hour`).
