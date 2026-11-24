# Multi-Clinic, Multi-Branch & White-Label Architecture

## 1. Overview & Architectural Goals

The EazyDoc platform originally established single-location clinic management with doctors, schedules, appointments, payments, and subscriptions. As healthcare organizations grow, medical practices expand into multi-location provider networks (hospital groups, dental chains, polyclinic franchises).

This architecture document defines the **Multi-Clinic Expansion, Multi-Branch Hierarchy, White-Label Custom Branding, and Custom Domain Management** system.

### Core Goals:
1. **Zero Breaking Changes:** Preserve all existing foreign keys referencing `Clinic` (`Appointment`, `Payment`, `DoctorClinic`, `DoctorSchedule`, `ClinicSubscription`, `ClinicInvoice`, etc.). An individual physical facility remains a `Clinic` row acting as a physical branch.
2. **Organization-Branch Hierarchy:** Introduce `ClinicOrganization` as the top-level legal entity and subscription holder, linking multiple physical `Clinic` branches.
3. **Multi-Branch Doctor Practice:** Support doctors practicing at multiple physical branches of the same organization or across different organizations, with distinct consultation fees, slot durations, and localized schedules, while preventing cross-branch booking conflicts.
4. **Autonomous Operational Settings with Inheritance:** Allow branches to inherit default organization operational rules while permitting branch-specific lead times, cancellation policies, and operating hours.
5. **White-Label & Multi-Tenant Branding:** Enable custom logos, brand colors (hex code validation), typography, and public pages.
6. **Secure Custom Domains & Subdomains:** Support path-based, subdomain-based (`{subdomain}.eazydoc.com`), and verified apex/custom domain routing (`booking.careclinic.com`) with strict host header sanitization, DNS TXT verification, and SSL-readiness.
7. **Strict Multi-Tenant Isolation:** Ensure branch staff and clinic managers access only data belonging to their assigned branches, while organization owners maintain group-wide visibility and aggregate reporting.

---

## 2. Organization and Branch Relationships

```mermaid
erDiagram
    User ||--o{ ClinicOrganization : "owns"
    ClinicOrganization ||--o{ Clinic : "operates (branches)"
    ClinicOrganization ||--o{ ClinicSubscription : "subscribes"
    Clinic ||--o{ DoctorClinic : "associates doctors"
    Doctor ||--o{ DoctorClinic : "practices at"
    DoctorClinic ||--o{ DoctorSchedule : "branch schedules"
    DoctorClinic ||--o{ Appointment : "appointments"
    Clinic ||--o{ ClinicStaff : "branch staff"
    Clinic ||--|| ClinicBranding : "branding profile"
    Clinic ||--|| BranchSettings : "operational rules"
    Clinic ||--o{ ClinicDomain : "custom domains"
    Clinic ||--o{ BranchApprovalAudit : "review history"
```

### 2.1 Entity Model Breakdown

1. **`ClinicOrganization`**:
   - Represents the legal entity, holding company, or healthcare group.
   - Holds the master subscription plan and billing relationship.
   - Attributes:
     - `name`: Organization brand/legal name.
     - `slug`: Unique URL-friendly slug (`slugify(name)`).
     - `owner`: Foreign key to `User` (the primary account owner).
     - `business_registration_number`: Corporate CIN/LLPIN/Registration code.
     - `tax_id`: Tax ID / GSTIN.
     - `status`: `ACTIVE`, `PENDING_VERIFICATION`, `SUSPENDED`.
     - `phone`, `email`, `website`.
     - `created_at`, `updated_at`.

2. **`Clinic` (as Physical Branch)**:
   - Maintains full backward compatibility with all existing appointments, payments, and schedules.
   - Augmented with:
     - `organization`: Foreign key to `ClinicOrganization` (nullable for legacy/standalone clinics, auto-linked during migration).
     - `branch_code`: Alphanumeric branch code (e.g. `MUM-01`, `BLR-CENTRAL`, `DXB-02`).
     - `is_main_branch`: Boolean designating the flagship/headquarters branch.
   - Status transitions: `DRAFT` -> `PENDING` -> `APPROVED` / `REJECTED` -> `SUSPENDED` / `INACTIVE`.

3. **`ClinicBranding`**:
   - Stores visual identity and white-label assets.
   - Attributes:
     - `clinic`: OneToOneField to `Clinic`.
     - `logo_url`: Validated URL/path to brand logo.
     - `header_banner_url`: Validated URL/path to hero banner.
     - `primary_color`: Hex code with `#` prefix (validated via regex `^#[0-9A-Fa-f]{6}$`).
     - `secondary_color`: Hex code.
     - `accent_color`: Hex code.
     - `display_name`: Branch-facing or brand display name.
     - `tagline` & `description`: Marketing copy.
     - `website_url`: External clinic homepage.
     - `social_links`: JSON field `{facebook, instagram, twitter, linkedin, youtube}`.
     - `footer_text`: Custom copyright / disclaimer string.

4. **`BranchSettings`**:
   - Controls branch operational policies:
     - `booking_lead_time_hours`: Minimum advance hours required for patient booking (default: 2).
     - `cancellation_lead_time_hours`: Minimum notice required for free cancellation (default: 4).
     - `allow_patient_cancellation`: Boolean flag.
     - `public_booking_enabled`: Boolean master switch for public discovery and booking.
     - `auto_confirm_appointments`: Boolean flag.

5. **`ClinicDomain`**:
   - Manages custom routing and vanity URLs:
     - `clinic`: ForeignKey to `Clinic`.
     - `domain_name`: Lowercase canonical domain (e.g. `clinic.mybrand.com` or `healthplus`).
     - `is_subdomain`: Boolean (True if `{slug}.eazydoc.com`, False if independent custom domain).
     - `verification_token`: Secure random alphanumeric string (`eazydoc-verify-{uuid4}`).
     - `verification_status`: `PENDING`, `VERIFIED`, `FAILED`.
     - `verified_at`: Timestamp of DNS TXT verification.
     - `is_active`: Boolean switch.

6. **`BranchApprovalAudit`**:
   - Immutable audit trail for branch state transitions:
     - `clinic`: ForeignKey to `Clinic`.
     - `action`: `SUBMIT`, `APPROVE`, `REJECT`, `SUSPEND`, `REACTIVATE`.
     - `performed_by`: ForeignKey to `User` (Super Admin or Clinic Owner).
     - `notes`: Reason for rejection or administrative review notes.
     - `created_at`: Timestamp.

---

## 3. Ownership, Staff Roles & Permissions

Multi-clinic hierarchy requires granular role-based access control (RBAC):

| Role | Scope | Permitted Actions | Restricted Actions |
|---|---|---|---|
| **Super Admin** | Platform-wide | Approve/reject branches, suspend organizations, override domains, view global analytics | None |
| **Organization Owner** | Organization & all Branches | Create branches (within subscription limits), assign managers, purchase subscriptions, view aggregate analytics | Cannot bypass platform approval or edit other orgs |
| **Organization Admin** | Organization & all Branches | Manage doctors, configure branding, view financial reports, manage staff across all branches | Cannot change ownership or delete organization |
| **Branch Manager** | Single Assigned Branch | Manage branch doctors, view branch appointments, update branch operational settings, view branch revenue | Cannot access sibling branches or change subscription |
| **Receptionist / Desk Staff** | Single Assigned Branch | View branch schedule, check-in patients, book in-person appointments, view daily attendance | Cannot view doctor financial payouts or branch settings |
| **Doctor** | Across Assigned Branches | View own appointments, manage availability per branch, complete consultations | Cannot view other doctors' patient lists or edit branch settings |

---

## 4. Multi-Branch Doctor Relationships & Conflict Prevention

### 4.1 Independent Branch Configuration
Doctors are global entities in `DoctorProfile`. A doctor is linked to a branch via `DoctorClinic`.
- **Fees:** Branch A may set consultation fee at \$100, while Branch B sets \$150.
- **Duration:** Branch A may offer 15-minute slots, while Branch B offers 30-minute slots.
- **Schedules:** `DoctorSchedule` is tied to `doctor_clinic`, ensuring schedules are localized per branch (e.g., Monday/Wednesday at Branch A; Tuesday/Thursday at Branch B).

### 4.2 Cross-Branch Scheduling Conflict Prevention
When an appointment is being booked or a schedule slot is being queried, the platform must guarantee that a doctor is never booked at two different branches simultaneously:
1. When generating available slots for Doctor $D$ at Branch $B_1$, the system computes all booked appointments for Doctor $D$ across **all** clinics ($B_1, B_2, \dots, B_n$) where `status` in `['BOOKED', 'CONFIRMED']`.
2. Any slot at $B_1$ overlapping with an existing appointment at any branch is marked unavailable.
3. At the time of booking confirmation, an atomic database transaction re-verifies cross-branch non-overlap using `select_for_update()` on existing appointments for Doctor $D$ in the target time window $[\text{start\_time}, \text{end\_time}]$.

---

## 5. Subscription Entitlements & Non-Destructive Enforcement

Multi-clinic features are tied to the organization's subscription tier:

| Plan Tier | Max Branches | White-Label Branding | Custom Domains | Advanced Analytics |
|---|---|---|---|---|
| **Free** | 1 | No (EazyDoc badge visible) | No | No |
| **Starter** | 2 | Basic (Logo & Primary Color) | No | Basic |
| **Professional** | 5 | Full (Full Colors, Custom Banner, Social Links) | Yes (1 Domain/Branch) | Yes |
| **Enterprise** | Unlimited (`null`) | Full (Zero EazyDoc branding) | Yes (Unlimited) | Yes |

### Non-Destructive Downgrade Policy
- If an organization downgrades (e.g., from Professional with 4 branches to Starter with max 2 branches), existing branches and historical appointment data are **never deleted**.
- Surpassed branches are marked `LOCKED_READ_ONLY` or remain active until renewal grace period ends. New branch creation and new custom domain additions are blocked until either the plan is upgraded or branch count complies.

---

## 6. Custom Domain & Subdomain Architecture

```mermaid
flowchart TD
    Request["Incoming HTTP Request"] --> HostCheck{"Host Header Validation"}
    HostCheck -- "Invalid or Malicious" --> Block["400 Bad Request / Untrusted Host"]
    HostCheck -- "Platform Root (eazydoc.com)" --> MainApp["Main Platform App"]
    HostCheck -- "Subdomain ({subdomain}.eazydoc.com)" --> SubdomainResolver["Resolve Clinic by Subdomain"]
    HostCheck -- "Custom Domain (careclinic.com)" --> CustomResolver["Resolve Clinic by Verified Domain"]
    
    SubdomainResolver --> CheckActive{"Branch Active & Public?"}
    CustomResolver --> CheckActive
    
    CheckActive -- Yes --> ServeBranded["Serve Branded Public Booking Portal"]
    CheckActive -- No --> NotFound["404 Not Found / Suspended"]
```

### 6.1 Domain Verification Workflow
1. User enters domain `booking.citydental.com`.
2. System generates unique verification record:
   - `verification_token`: `eazydoc-verify-c8f2b1a9e3d4`
   - Instructs user to create DNS TXT record: `_eazydoc-challenge.booking.citydental.com` with value `eazydoc-verify-c8f2b1a9e3d4`.
3. User triggers verification (`POST /api/v1/clinics/{id}/domains/{domain_id}/verify/`).
4. Backend service performs secure DNS query (or simulated DNS test) to verify token match.
5. On success, `verification_status` becomes `VERIFIED` and `is_active` is enabled.

### 6.2 Host Header Security & Cache Poisoning Prevention
- Django's `ALLOWED_HOSTS` or a custom secure middleware validates incoming Host headers against active verified domains cached in Redis.
- Unregistered or unverified hosts are rejected with HTTP 400 immediately, mitigating cache poisoning and routing hijack vulnerabilities.

---

## 7. Public Clinic Booking Engine & Asset Sanitization

Public booking endpoints (`/api/v1/public/clinics/{slug}/`) expose:
- Clinic metadata and location (lat/long, address, phone, email).
- Active verified branding (colors, logo, description, social links).
- Active doctors with approved verification and active schedules at this branch.
- Available booking slots with cross-branch conflict suppression.

### Security & Sanitization
- All branding color codes must conform to strict `#RRGGBB` format.
- All URLs (`website_url`, `social_links`, `logo_url`) are sanitized to reject `javascript:`, `data:`, or malicious schemes.
- Public responses never leak internal organization financials, staff credentials, or platform commission rates.
