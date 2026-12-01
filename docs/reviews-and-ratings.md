# Patient Reviews and Ratings Architecture

## Overview

EazyDoc implements a verified-booking **Patient Reviews and Ratings** module (`apps.reviews`) integrated with the existing multi-tenant clinic, branch, organization, doctor, appointment, analytics, and Celery notification systems.

Reviews represent **public patient service feedback** tied strictly 1-to-1 to a completed appointment—not medical records or protected clinical notes.

---

## Core Data Models (`apps/reviews/models.py`)

### 1. `PatientReview`
- **`appointment`**: `OneToOneField("appointments.Appointment", on_delete=models.PROTECT)` — enforces at most one review per appointment at the database level.
- **`patient`**: `ForeignKey(User)` — always derived from `appointment.patient`.
- **`doctor`**: `ForeignKey("doctors.Doctor")` — derived from `appointment.doctor`.
- **`clinic`**: `ForeignKey("clinics.Clinic")` — physical clinic branch where the appointment took place (`appointment.clinic`).
- **`organization`**: `ForeignKey("clinics.ClinicOrganization", null=True)` — parent organization of `clinic` when multi-branch.
- **Ratings**:
  - `overall_rating` (required integer `1..5`, DB `CheckConstraint`)
  - `communication_rating` (optional integer `1..5`, DB `CheckConstraint`)
  - `punctuality_rating` (optional integer `1..5`, DB `CheckConstraint`)
  - `service_rating` (optional integer `1..5`, DB `CheckConstraint`)
- **Content & Privacy**: `review_title` (`max_length=150`), `review_text` (`max_length=2000`), `is_anonymous` (`BooleanField`).
- **Lifecycle**: `status` (`PUBLISHED`, `HIDDEN`, `FLAGGED`, `REMOVED`), `is_verified_booking=True`, `edit_window_expires_at` (`created_at + REVIEW_EDIT_WINDOW_DAYS`, default 7 days).

### 2. `ReviewResponse`
- **`review`**: `OneToOneField(PatientReview)` — enforces one active official response per review.
- **`responder` / `responder_role` / `response_text`**: stores official doctor or clinic owner reply (`max_length=1500`). Cannot alter patient ratings.

### 3. `ReviewReport`
- Tracks user-submitted reports (`SPAM`, `ABUSIVE_LANGUAGE`, `FAKE_REVIEW`, `PERSONAL_INFO`, `IRRELEVANT`, `OTHER`).
- `UniqueConstraint(fields=["review", "reported_by"])` prevents duplicate reporting by the same user.

### 4. `ReviewAuditLog`
- Append-only audit log capturing `CREATED`, `EDITED`, `ADMIN_EDITED`, `HIDDEN`, `RESTORED`, `REMOVED`, `FLAGGED`, `REPORTED`, `REPORT_RESOLVED`, `RESPONSE_CREATED`, `RESPONSE_EDITED`.

---

## Review Eligibility & Business Rules

1. **Completed Visits Only**: Only appointments with `status == COMPLETED` are eligible. `PENDING_CONFIRMATION`, `CONFIRMED`, `CANCELLED`, `NO_SHOW`, and `RESCHEDULE_REQUIRED` are rejected.
2. **Ownership Verification**: Only `appointment.patient` (`role == PATIENT`) may review the appointment; another patient receives HTTP `403`.
3. **One Review Per Appointment**: Verified via `select_for_update()` and DB `OneToOneField` (`409 Conflict` on duplicate attempts).
4. **Entity Integrity & Anti-Spoofing**: Doctor, clinic branch, and organization relationships are resolved strictly from the backend `Appointment` record—any client-supplied doctor/clinic IDs are ignored.
5. **Active Entities Only**: Suspended doctors, suspended clinics, or suspended organizations cannot receive new reviews. Doctors cannot review themselves.
6. **Configurable Edit Window**: Controlled by `settings.REVIEW_EDIT_WINDOW_DAYS` (default `7`). After expiration, patient edits are rejected (`400 Bad Request`); exceptional Super Admin edits require a documented reason and are audited as `ADMIN_EDITED`.

---

## Rating Aggregation & Separation Rules

All public rating computations use database-level aggregation (`Avg`, `Count` with conditional `Q` filters) and **strictly filter `status == PUBLISHED`**:

- **Doctor Rating**: Aggregates all `PUBLISHED` reviews across every clinic/branch where the doctor practiced.
- **Branch Rating**: Aggregates all `PUBLISHED` reviews tied to a specific `Clinic` branch (`clinic_id`).
- **Organization Rating**: Aggregates `PUBLISHED` reviews across all branches belonging to a `ClinicOrganization` (`clinic__organization_id`). Because every review belongs to exactly one `Clinic` branch, reviews are never double-counted.
- **Hidden / Flagged / Removed Exclusion**: Moderated reviews are excluded from all public averages, star distributions, search cards, and public analytics.

---

## Notifications Integration

Review notifications reuse `apps.notifications.services.NotificationService` and Celery email workers (`send_email_notification_task`) via `transaction.on_commit(...)`:
- `REVIEW_SUBMITTED`: Confirmation sent to patient.
- `REVIEW_RECEIVED`: Privacy-safe alert sent to doctor and clinic owner (never exposes patient email or phone).
- `REVIEW_RESPONSE_ADDED`: Sent to authoring patient when a doctor or clinic responds.
- `REVIEW_MODERATED`: Sent to authoring patient when moderation status changes.
