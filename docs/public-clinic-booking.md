# Public Clinic Booking Engine & API Specification

## 1. Overview

The public clinic booking engine enables patient discovery and booking through:
1. Platform Discovery (`/clinics/{slug}`): The directory search portal.
2. Branded Vanity Portals (`{subdomain}.eazydoc.com` or custom domain `booking.careclinic.com`): Dedicated standalone clinic booking experiences with complete white-label styling.

---

## 2. API Endpoints

### 2.1 Retrieve Public Clinic Profile
- **Endpoint**: `GET /api/v1/public/clinics/{clinic_id_or_slug}/`
- **Access**: Public (`AllowAny`).
- **Response Format**:
  ```json
  {
    "id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
    "name": "CareMax Downtown",
    "slug": "caremax-downtown",
    "branch_code": "BLR-01",
    "is_main_branch": true,
    "organization_name": "CareMax Health Network",
    "organization_slug": "caremax-health-network",
    "description": "Multi-speciality facility in Central Bengaluru.",
    "email": "downtown@caremax.com",
    "phone": "+91 80 4567 8901",
    "address_line_1": "12 Residency Road",
    "city": "Bengaluru",
    "state": "Karnataka",
    "pincode": "560025",
    "country": "India",
    "timezone": "Asia/Kolkata",
    "branding": {
      "display_name": "CareMax Downtown Clinic",
      "tagline": "Compassionate Care, Everyday",
      "primary_color": "#0284c7",
      "secondary_color": "#0f172a",
      "accent_color": "#06b6d4",
      "logo_url": "https://cdn.caremax.com/logo.png",
      "header_banner_url": "https://cdn.caremax.com/banner.jpg",
      "website_url": "https://www.caremax.com",
      "social_links": {
        "facebook": "https://facebook.com/caremax",
        "instagram": "https://instagram.com/caremax"
      },
      "footer_text": "© 2026 CareMax Group. All rights reserved.",
      "is_custom_branding_enabled": true
    },
    "settings": {
      "booking_lead_time_hours": 2,
      "cancellation_lead_time_hours": 4,
      "allow_patient_cancellation": true,
      "public_booking_enabled": true,
      "auto_confirm_appointments": true
    },
    "doctors": [
      {
        "doctor_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
        "doctor_clinic_id": "b2c3d4e5-f6a7-8901-2345-678901abcdef",
        "full_name": "Dr. Sarah Jenkins",
        "specialization": "Cardiology",
        "qualifications": "MBBS, MD (Cardiology)",
        "years_of_experience": 14,
        "languages": "English, Hindi, Kannada",
        "bio": "Consultant Cardiologist specializing in preventive heart health.",
        "profile_photo": "https://cdn.caremax.com/doctors/sarah.jpg",
        "is_verified": true,
        "consultation_fee": "800.00",
        "follow_up_fee": "500.00",
        "appointment_duration_minutes": 15
      }
    ]
  }
  ```

### 2.2 Query Doctor Availability Slots with Cross-Branch Conflict Filtering
- **Endpoint**: `GET /api/v1/public/clinics/{clinic_id}/doctors/{doctor_id}/availability/?date=YYYY-MM-DD`
- **Slot Evaluation Logic**:
  1. Computes all standard recurring shift intervals for the doctor at this branch on `date`.
  2. Subdivides shift into slots based on `appointment_duration_minutes`.
  3. Checks doctor leave / unavailabilities for the target date.
  4. Checks administrative blocked slots.
  5. Queries all existing active appointments (`BOOKED`, `CONFIRMED`) for this doctor **across all branches**.
  6. Enforces cross-clinic travel buffer (minimum 30 minutes between appointments at different physical locations).
  7. Returns only valid, unbooked slots.
