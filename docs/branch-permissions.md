# Branch & Multi-Clinic Permissions Matrix

## 1. Overview & Tenant Isolation Principles

EazyDoc enforces strict multi-tenant data isolation across organizations and branches:
1. **Vertical Isolation**: Users from one clinic organization can never view, mutate, or access financial data, appointments, patient lists, or staff records of another organization.
2. **Horizontal Branch Isolation**: Branch-level staff (receptionists, desk staff, branch managers) are restricted to their assigned physical facility. They cannot view or modify sibling branches within the same group.
3. **Doctor Multi-Tenancy**: Doctors practicing at multiple branches access only appointments and patients booked under their care at each respective branch.

---

## 2. Staff Roles & Permission Matrix

| Role | Scope | Key Capabilities | Restricted Actions |
|---|---|---|---|
| **`ORGANIZATION_OWNER`** | Entire Organization & All Branches | Create branches, upgrade subscriptions, manage bank payouts, assign admins, view group analytics | Cannot modify other organizations or bypass super admin approval |
| **`ORGANIZATION_ADMIN`** | Entire Organization & All Branches | Invite doctors across branches, configure branding, view financial summaries, manage staff | Cannot transfer organization ownership or delete organization |
| **`BRANCH_MANAGER`** | Single Assigned Branch | Manage branch doctors, view branch appointments, update branch operational settings, view branch analytics | Cannot access other branches or modify subscription plan |
| **`RECEPTIONIST`** | Single Assigned Branch | View daily calendar, check-in patients, book in-person appointments, mark no-shows | Cannot view doctor financial payouts, change fees, or edit settings |
| **`BILLING_STAFF`** | Single Assigned Branch | View payment transactions, print consultation receipts, process offline payments | Cannot alter doctor schedules or edit branding |
| **`DOCTOR`** | Across Assigned Branches | View own appointments, manage availability per branch, complete consultations | Cannot view other doctors' patient records or edit branch settings |

---

## 3. Granular Permission Identifiers

Staff records (`ClinicStaff`) maintain explicit permission arrays:
- `VIEW_APPOINTMENTS`: Read-only access to branch appointment calendar.
- `MANAGE_APPOINTMENTS`: Permission to confirm, reschedule, cancel, or mark appointments as complete.
- `VIEW_DOCTORS`: Access to doctor roster and profiles.
- `MANAGE_DOCTOR_ASSOCIATIONS`: Ability to send branch invitations and update consultation fee settings.
- `MANAGE_SCHEDULES`: Ability to add, modify, or block shift schedules.
- `VIEW_FINANCIAL_SUMMARY`: Access to branch revenue, gross collections, and net payout ledgers.
- `MANAGE_CLINIC_PROFILE`: Ability to update branch contact info, timezone, and description.
- `MANAGE_STAFF`: Ability to invite, update, or deactivate branch desk personnel.

---

## 4. Anti-Privilege Escalation & Security Controls

1. **Role Boundary Enforcement**: A branch manager cannot promote themselves to organization owner or grant permissions beyond their own scope.
2. **Staff Tenant Isolation**: Every staff query is strictly scoped via `request.user.staff_profile.clinic_id`. Querying resources with mismatched `clinic_id` returns HTTP 403 Forbidden or HTTP 404 Not Found.
3. **IDOR Mitigation**: All branch-specific endpoints require matching `clinic_id` against the authenticated user's ownership or staff profile membership before executing any service action.
