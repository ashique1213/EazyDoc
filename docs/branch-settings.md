# Branch Operational Settings & Policies

## 1. Overview

Each physical branch maintains its own operational rules and booking policies via `BranchSettings`. This enables fine-grained control over patient lead times, cancellation allowances, and discovery visibility without impacting sibling facilities.

---

## 2. Configuration Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `booking_lead_time_hours` | Positive Integer | `2` | Minimum advance notice (in hours) required before an appointment can be booked online. Prevents last-minute walk-in collisions. |
| `cancellation_lead_time_hours` | Positive Integer | `4` | Minimum hours before appointment start time to allow penalty-free cancellation by patients. |
| `allow_patient_cancellation` | Boolean | `true` | Master switch allowing patients to self-cancel appointments through the patient portal. |
| `public_booking_enabled` | Boolean | `true` | When `false`, the branch remains listed for informational purposes, but public slot selection is disabled. Useful during renovations or emergency closures. |
| `auto_confirm_appointments` | Boolean | `true` | When `true`, appointments are immediately transitioned to `CONFIRMED` upon payment completion. When `false`, they enter `BOOKED` status pending staff confirmation. |

---

## 3. API Endpoints

### 3.1 Retrieve Settings
- **Endpoint**: `GET /api/v1/clinics/{clinic_id}/settings/`
- **Response**:
  ```json
  {
    "id": "e4f8b1a2-3c4d-4e5f-6a7b-8c9d0e1f2a3b",
    "clinic_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
    "booking_lead_time_hours": 2,
    "cancellation_lead_time_hours": 4,
    "allow_patient_cancellation": true,
    "public_booking_enabled": true,
    "auto_confirm_appointments": true,
    "created_at": "2026-11-20T10:00:00Z",
    "updated_at": "2026-11-24T12:00:00Z"
  }
  ```

### 3.2 Update Settings
- **Endpoint**: `PUT /api/v1/clinics/{clinic_id}/settings/`
- **Permission**: Requires `CLINIC_OWNER`, `ORGANIZATION_ADMIN`, or staff with `MANAGE_CLINIC_PROFILE`.
- **Payload**:
  ```json
  {
    "booking_lead_time_hours": 3,
    "cancellation_lead_time_hours": 6,
    "public_booking_enabled": true
  }
  ```
