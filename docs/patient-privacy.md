# Patient Privacy, Data Export & Deletion Workflow

## Review Display Anonymity

Patients control how their name appears on public reviews via `PatientProfile.review_display_preference` (`FIRST_LAST_INITIAL`, `FIRST_NAME`, `ANONYMOUS`) and `default_anonymous_reviews`.

`apps.reviews.services.get_public_author_display` honors per-review `is_anonymous` first, then checks the patient's `PatientProfile` preference:
- `ANONYMOUS` or `default_anonymous_reviews=True`: returns `"Verified Patient"`.
- `FIRST_NAME`: returns `"<FirstName>"`.
- `FIRST_LAST_INITIAL` (default): returns `"<FirstName> <LastInitial>."`.

## Personal Data Export

Endpoint: `GET /api/v1/patients/account/export/` (throttled under `patient_sensitive: 20/hour`).

Returns a patient-scoped JSON export containing:
- User & `PatientProfile` fields
- Notification & privacy preferences
- Saved doctors list
- Appointment history with clinic timezone details
- Payment summaries (sanitized without gateway secrets)
- Submitted reviews

## Non-Destructive Account Deletion Workflow

Model: `apps.patients.models.AccountDeletionRequest`
Endpoint: `GET / POST /api/v1/patients/account/deletion-request/`

Requirements & Compliance Rules:
1. Requires password verification (`password`) and explicit confirmation checkbox (`confirm_deletion=true`).
2. Creates a tracked `AccountDeletionRequest` (`PENDING` / `APPROVED` / `REJECTED` / `CANCELLED`) with `retention_acknowledged=True`.
3. When `deactivate_immediately=true` is selected, sets `user.is_active=False` to block login access while **never deleting** `Appointment`, `AppointmentHistory`, `Payment`, commission, or audit log records required for medical, financial, and tax retention.
