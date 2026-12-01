# Review Security, Privacy & Permissions Matrix

## Role-Based Access Control (RBAC)

| Action | Patient | Doctor | Clinic Owner | Other Clinic Owner | Super Admin |
|---|---|---|---|---|---|
| Submit review for own `COMPLETED` appointment | Allowed | Denied (`403`) | Denied (`403`) | Denied (`403`) | Denied (`403`) |
| Submit review for another patient's appointment | Denied (`403`) | Denied (`403`) | Denied (`403`) | Denied (`403`) | Denied (`403`) |
| Edit own review within 7-day window | Allowed | Denied (`403`) | Denied (`403`) | Denied (`403`) | Allowed (with audited reason) |
| Edit another user's review | Denied (`403`) | Denied (`403`) | Denied (`403`) | Denied (`403`) | Allowed (with audited reason) |
| Respond (`POST`/`PATCH`) to review for own service/clinic | Denied (`403`) | Own reviews only | Owned branch/org only | Denied (`403`) | Denied on respond (`CanRespondToReview`) |
| View Clinic Review Dashboard / Analytics | Denied (`403`) | Denied (`403`) | Owned branch/org only | Denied (`403`) | Allowed on `/admin/...` |
| Report a review | Allowed (1x/review) | Allowed (1x/review) | Allowed (1x/review) | Allowed (1x/review) | Allowed |
| Moderate (`HIDDEN`/`FLAGGED`/`REMOVED`/`PUBLISHED`) | Denied (`403`) | Denied (`403`) | Denied (`403`) | Denied (`403`) | Allowed (mandatory reason) |
| Resolve Reports & View Audit Logs | Denied (`403`) | Denied (`403`) | Denied (`403`) | Denied (`403`) | Allowed |

---

## Privacy & XSS Protections

1. **Zero PII Leakage in Public APIs**:
   - `PublicReviewSerializer` excludes `patient.email`, `patient.phone`, `patient_id`, `appointment_id`, and `booking_reference`.
   - Display names are formatted via `get_public_author_display()` as `"FirstName L."` or `"Verified Patient"` when `is_anonymous=True`.
   - Doctors and clinic owners reviewing feedback also never see patient email/phone in review payloads.
2. **Stored XSS Prevention**:
   - All text inputs (`review_title`, `review_text`, `response_text`, `description`, `moderation_reason`) pass through `sanitize_user_text()`, which strips HTML tags, unescapes nested entity payloads, removes `javascript:`/`data:text/html` protocol vectors, and strips control bytes.
   - React renders all review text strictly as escaped text nodes without `dangerouslySetInnerHTML`.
3. **Abuse & Spam Controls**:
   - Scoped DRF throttles: `review_create` (`10/hour`), `review_report` (`15/hour`), `review_response` (`30/hour`).
   - Database constraints prevent duplicate appointment reviews and duplicate user reports.
