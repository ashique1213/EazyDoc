# White-Label & Custom Branding Guide

## 1. Overview

EazyDoc provides complete white-label customization capabilities for clinics and hospital networks. Clinics on supported subscription plans (Professional and Enterprise) can replace standard platform styling with their own corporate visual identity.

---

## 2. Branding Elements & Asset Specifications

| Element | Format / Constraint | Description |
|---|---|---|
| `display_name` | Max 255 chars | Brand name displayed on public booking headers and receipts. |
| `tagline` | Max 255 chars | Subtitle or marketing slogan. |
| `primary_color` | Hex `#RRGGBB` | Brand primary color (buttons, header accents, active pills). Must pass regex `^#[0-9A-Fa-f]{6}$`. |
| `secondary_color` | Hex `#RRGGBB` | Secondary dark background or accent tone. |
| `accent_color` | Hex `#RRGGBB` | Highlight, badge, or call-to-action color. |
| `logo_url` | Direct HTTPS URL | Clinic logo (square or circular aspect ratio, min 200x200px). Sanitized against `javascript:`/`data:` schemes. |
| `header_banner_url` | Direct HTTPS URL | Hero background image for public booking portals (recommended 1200x400px). |
| `website_url` | Direct HTTPS URL | Link to external corporate homepage. |
| `social_links` | JSON Map | Supported networks: `facebook`, `twitter`, `instagram`, `linkedin`, `youtube`. |
| `footer_text` | Max 255 chars | Custom copyright and legal disclaimer copy. |
| `is_custom_branding_enabled` | Boolean | Master switch to activate custom theme tokens on public landing pages. |

---

## 3. Security & URL Sanitization Protocol

To prevent cross-site scripting (XSS), phishing, and open-redirect vulnerabilities:
1. **Hex Validation**: Colors must strictly match `^#[0-9A-Fa-f]{6}$`. Input values like `red`, `rgb(0,0,0)`, or CSS injections are rejected immediately with HTTP 400.
2. **URL Sanitization**: All asset and social URLs are parsed via `urllib.parse.urlparse`. Only `http` and `https` schemes are accepted; `javascript:`, `vbscript:`, or `data:` URLs cause validation failure.

---

## 4. API Endpoints

### 4.1 Retrieve Branding Profile
- **Endpoint**: `GET /api/v1/clinics/{clinic_id}/branding/`
- **Response**:
  ```json
  {
    "id": "c1f2e3d4-b5a6-4789-0123-456789abcdef",
    "clinic_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
    "clinic_name": "CareMax Downtown",
    "display_name": "CareMax Downtown Clinic",
    "tagline": "Specialized Cardiac & Pediatric Care",
    "description": "Multi-speciality medical centre equipped with modern diagnostic facilities.",
    "primary_color": "#0284c7",
    "secondary_color": "#0f172a",
    "accent_color": "#06b6d4",
    "logo_url": "https://cdn.caremax.com/logos/main.png",
    "header_banner_url": "https://cdn.caremax.com/banners/hero.jpg",
    "website_url": "https://www.caremax.com",
    "social_links": {
      "facebook": "https://facebook.com/caremaxhealth",
      "instagram": "https://instagram.com/caremaxhealth"
    },
    "footer_text": "© 2026 CareMax Healthcare. All rights reserved.",
    "is_custom_branding_enabled": true
  }
  ```

### 4.2 Update Branding Profile
- **Endpoint**: `PUT /api/v1/clinics/{clinic_id}/branding/`
- **Entitlement Check**: Verified via `EntitlementService.can_use_white_label(clinic)`. Rejection occurs if plan does not permit white-labeling.
