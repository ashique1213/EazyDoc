# Organization & Branch Management Guide

## 1. Overview & Conceptual Architecture

EazyDoc supports multi-location healthcare enterprises through a two-tier hierarchy:
- **`ClinicOrganization`**: The legal and commercial parent entity (e.g., "Apollo Clinics Group", "SmileCare Dental Network"). It holds the group subscription, tax registration (GSTIN/Tax ID), and master account ownership.
- **`Clinic` (as Physical Branch)**: An individual physical healthcare facility (e.g., "Apollo Clinics - Indiranagar Branch", "SmileCare - Downtown Clinic"). Maintains localized appointments, reception desks, doctor schedules, and physical consultation suites.

---

## 2. Organization Provisioning Workflow

### 2.1 Entity Creation
An authenticated user with role `CLINIC_OWNER` or a `SUPER_ADMIN` creates an organization:
- **Endpoint**: `POST /api/v1/organizations/`
- **Payload**:
  ```json
  {
    "name": "Metro Health Network",
    "legal_name": "Metro Health Services Pvt Ltd",
    "business_registration_number": "U85110KA2021PTC145678",
    "tax_id": "29ABCDE1234F1Z5",
    "phone": "+91 80 4567 8900",
    "email": "corporate@metrohealth.com",
    "website": "https://www.metrohealth.com"
  }
  ```
- **Slug Generation**: Unique alphanumeric slug automatically generated from the organization name (`metro-health-network`).

### 2.2 Backward Compatibility & Legacy Single Clinics
Existing clinics created before multi-clinic expansion are automatically linked to a default organization via `OrganizationService.get_or_create_default_organization()`.
- The legacy clinic becomes the flagship branch (`is_main_branch=True`).
- Its internal branch code defaults to `MAIN-01`.
- Historical appointments, payments, doctor affiliations, and subscriptions remain 100% intact.

---

## 3. Branch Provisioning & Code Assignment

### 3.1 Branch Registration
To register a new branch under an organization:
- **Endpoint**: `POST /api/v1/organizations/{org_id}/branches/`
- **Payload**:
  ```json
  {
    "name": "Koramangala Facility",
    "branch_code": "BLR-02",
    "email": "koramangala@metrohealth.com",
    "phone": "+91 80 4567 8902",
    "address_line_1": "80 Feet Road, 4th Block",
    "city": "Bengaluru",
    "state": "Karnataka",
    "pincode": "560034",
    "country": "India",
    "timezone": "Asia/Kolkata"
  }
  ```

### 3.2 Branch Codes
- Each branch has a distinct alphanumeric code (e.g., `BLR-01`, `MUM-WEST`, `DXB-04`).
- If left blank during creation, the system auto-generates a code using the branch name prefix and numeric sequence: `slugify(name)[:4].upper() + f"-{count + 1:02d}"`.

### 3.3 Default Asset Instantiation
Upon creation, the service automatically generates:
1. `BranchSettings`: Default lead times (2h booking, 4h cancellation), auto-confirmation enabled.
2. `ClinicBranding`: Inherits organization name and initial color palette.
3. `BranchApprovalAudit`: Initial `SUBMIT` action entry with creator identity.

---

## 4. Branch Verification & Review Lifecycle

Physical branches must undergo platform verification before accepting appointments:

```mermaid
stateDiagram-v2
    [*] --> DRAFT : Owner creates draft
    DRAFT --> PENDING : Submit for review
    PENDING --> APPROVED : Super Admin approves
    PENDING --> REJECTED : Super Admin rejects (with notes)
    REJECTED --> PENDING : Owner resubmits
    APPROVED --> SUSPENDED : Admin suspends
    SUSPENDED --> APPROVED : Admin reactivates
```

### Review Endpoints:
- `POST /api/v1/admin/clinics/{id}/approve/`
- `POST /api/v1/admin/clinics/{id}/reject/` (requires `notes` reason)
- `POST /api/v1/admin/clinics/{id}/suspend/` (requires `notes` reason)
- `POST /api/v1/admin/clinics/{id}/reactivate/`
- `GET /api/v1/clinics/{id}/audits/`: Audit timeline of all actions taken on the branch.
