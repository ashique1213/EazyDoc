# Patient Reviews & Ratings API Reference

All endpoints are mounted under `/api/v1/`.

---

## Patient & Review Resource Endpoints

### `POST /api/v1/reviews/`
- **Auth**: `PATIENT` (rate-limited via `review_create`: 10/hour)
- **Body**:
  - `appointment_id` (UUID, required — must be `COMPLETED` and owned by user)
  - `overall_rating` (int `1..5`, required)
  - `communication_rating`, `punctuality_rating`, `service_rating` (int `1..5`, optional)
  - `review_title` (string `<=150`, optional)
  - `review_text` (string `10..2000`, required)
  - `is_anonymous` (bool, optional, default `false`)
- **Responses**: `201 Created`, `400 Bad Request`, `403 Forbidden`, `409 Conflict` (duplicate)

### `GET /api/v1/reviews/my-reviews/`
- **Auth**: `PATIENT`
- **Query params**: `status`, `rating`, `ordering` (`newest`, `oldest`, `highest`, `lowest`), `search`, `page`

### `GET /api/v1/reviews/{id}/`
- **Auth**: Authenticated (authoring patient, reviewed doctor, owning clinic/org owner, branch staff, Super Admin; or any authenticated user when `PUBLISHED`)

### `PATCH /api/v1/reviews/{id}/`
- **Auth**: Authoring `PATIENT` (within `REVIEW_EDIT_WINDOW_DAYS`) or `SUPER_ADMIN` (requires `moderation_reason`)

### `POST /api/v1/reviews/{id}/report/`
- **Auth**: Authenticated user (`review_report` throttle: 15/hour)
- **Body**: `{ "reason": "SPAM|ABUSIVE_LANGUAGE|FAKE_REVIEW|PERSONAL_INFO|IRRELEVANT|OTHER", "description": "..." }`

---

## Doctor & Clinic Responses

### `POST /api/v1/reviews/{id}/response/`
### `PATCH /api/v1/reviews/{id}/response/`
- **Auth**: Associated `DOCTOR` or owning `CLINIC_OWNER` (`review_response` throttle: 30/hour)
- **Body**: `{ "response_text": "..." }` (`5..1500` chars)
- **Rules**: `POST` enforces 1 response (`409` if exists); `PATCH` edits existing response with `RESPONSE_EDITED` audit entry.

---

## Public Doctor, Clinic & Branch Endpoints

*(Also exposed under `/api/v1/public/...`)*

### `GET /api/v1/doctors/{doctor_id}/reviews/`
- **Auth**: Public (`AllowAny`)
- **Query params**: `rating`, `clinic_id`, `ordering`, `search`, `page`
- **Privacy**: Exposes `author_display_name` (`"First L."` or `"Verified Patient"`). Never exposes email, phone, user ID, or appointment ID.

### `GET /api/v1/doctors/{doctor_id}/rating/`
- **Auth**: Public (`AllowAny`)
- **Returns**: `average_rating`, `total_reviews`, `dimension_averages`, `star_counts` (`5`..`1`), `rating_distribution`.

### `GET /api/v1/clinics/{clinic_id}/reviews/`
- **Auth**: Public (`AllowAny`) — accepts either a physical `Clinic` branch UUID or a `ClinicOrganization` UUID.

### `GET /api/v1/clinics/{clinic_id}/rating/`
- **Auth**: Public (`AllowAny`) — returns branch rating summary (with optional `organization` summary) or organization summary with `branches` breakdown.

### `GET /api/v1/branches/{branch_id}/reviews/`
### `GET /api/v1/branches/{branch_id}/rating/`
- **Auth**: Public (`AllowAny`) — strictly scoped to the specified physical `Clinic` branch.

---

## Dashboards, Moderation & Analytics

- `GET /api/v1/reviews/doctor-dashboard/` (`DOCTOR`)
- `GET /api/v1/reviews/clinic-dashboard/{clinic_id}/` (`CLINIC_OWNER`, supports `?scope=branch|organization`)
- `GET /api/v1/admin/reviews/` (`SUPER_ADMIN`)
- `PATCH /api/v1/admin/reviews/{id}/moderate/` (`SUPER_ADMIN`)
- `GET /api/v1/admin/reviews/{id}/audit-logs/` (`SUPER_ADMIN`)
- `GET /api/v1/admin/reports/` (`SUPER_ADMIN`)
- `PATCH /api/v1/admin/reports/{id}/resolve/` (`SUPER_ADMIN`)
- `GET /api/v1/admin/analytics/reviews/` (`SUPER_ADMIN`)
- `GET /api/v1/clinics/{clinic_id}/analytics/reviews/` (`CLINIC_OWNER` / authorized `STAFF`)
