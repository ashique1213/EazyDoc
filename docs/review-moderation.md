# Review Moderation & Trust Policy

## Overview

EazyDoc enforces fair, auditable moderation governed exclusively by **Super Administrators**. Clinics and doctors **cannot** hide, edit, or delete negative patient feedback simply because they disagree with it.

---

## Moderation Lifecycle

| Status | Public Visibility | Included in Public Ratings | Editable by Patient |
|---|---|---|---|
| `PUBLISHED` | Visible publicly | Yes | Within 7-day window |
| `FLAGGED` | Excluded from public feeds | No | Within 7-day window |
| `HIDDEN` | Hidden from public feeds | No | No |
| `REMOVED` | Permanently suppressed publicly | No | No |

Review rows are **never deleted** during moderation—all state changes preserve full history, ratings, timestamps, and audit logs.

---

## Reporting Workflow

1. Authenticated users may submit a report via `POST /api/v1/reviews/{id}/report/` with one of:
   - `SPAM`
   - `ABUSIVE_LANGUAGE`
   - `FAKE_REVIEW`
   - `PERSONAL_INFO`
   - `IRRELEVANT`
   - `OTHER`
2. Duplicate reports from the same user on the same review are blocked (`409 Conflict` + DB `UniqueConstraint`).
3. Submitting a single report does **not** automatically hide a review; instead, it queues the report (`PENDING`) for Super Admin triage to prevent malicious review suppression.

---

## Super Admin Moderation Workflow

Via the Super Admin Moderation Console (`/admin/reviews`) and APIs:
1. Inspect KPIs: total, published, flagged, hidden, removed reviews, pending reports, average platform rating.
2. Filter reviews by status, rating, clinic, doctor, search keyword, or `reported_only=true`.
3. Moderate a review (`PATCH /api/v1/admin/reviews/{id}/moderate/`) to `PUBLISHED`, `HIDDEN`, `FLAGGED`, or `REMOVED` with a **mandatory** `moderation_reason`.
4. Resolve reports (`PATCH /api/v1/admin/reports/{id}/resolve/`) as `REVIEWED`, `DISMISSED`, or `ACTION_TAKEN` with optional atomic review status update.
5. Inspect complete `ReviewAuditLog` history (`GET /api/v1/admin/reviews/{id}/audit-logs/`), mirrored to global `AuditLog`.

---

## Financial & Appointment Isolation

Moderation actions strictly update `PatientReview` moderation fields and `ReviewAuditLog`. They **never** modify `Appointment`, `Payment`, or `CommissionRecord` records.
