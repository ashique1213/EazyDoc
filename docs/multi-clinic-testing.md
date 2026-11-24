# Multi-Clinic, White-Label & Custom Domain Test Suite

## 1. Overview & Testing Strategy

The test suite for multi-clinic expansion verifies tenant isolation, doctor multi-practice integrity, subscription quotas, white-label validation, custom domain verification, and cross-branch scheduling conflict prevention.

---

## 2. Test Matrix & Scenarios

| Test Case | Scenario / Invariant | Expected Outcome |
|---|---|---|
| `test_create_organization_and_branches` | Owner registers organization and provisions initial branches | Organization created with unique slug, branches provisioned with sequential codes (`MUM-01`, `MUM-02`). |
| `test_branch_subscription_limit_enforcement` | Free plan org attempts to add a 2nd branch | Blocked by `EntitlementService` with descriptive upgrade message. |
| `test_doctor_multi_branch_association` | Doctor affiliated at Branch A and Branch B with different fees | Branch A stores fee ₹500, Branch B stores fee ₹900; durations configured independently. |
| `test_cross_branch_schedule_conflict_prevention` | Doctor booked at Branch A; booking attempted at Branch B for overlapping time | Blocked or detected by `CrossBranchScheduleConflictService`. |
| `test_white_label_branding_hex_validation` | Invalid hex `#XYZ123` submitted for primary color | Rejected with validation error; valid `#0284c7` accepted. |
| `test_white_label_entitlement_gate` | Clinic on Free plan attempts to enable custom theme | Blocked by entitlement check. |
| `test_custom_domain_dns_txt_verification` | Custom domain registered with pending status; verified with challenge token | Domain transitions to `VERIFIED` and `is_active=True`. |
| `test_host_header_sanitization_and_resolution` | Incoming Host header matched to active verified domain vs. unverified | Active verified domain returns clinic; unverified or unregistered host returns `None`. |
| `test_tenant_isolation_staff_access` | Staff member from Branch A attempts to mutate Branch B branding | Blocked with HTTP 403 Forbidden. |
| `test_branch_lifecycle_audit_logging` | Branch submitted, approved, suspended, reactivated | Immutable `BranchApprovalAudit` entries logged with user attribution and timestamps. |

---

## 3. Automated Test Execution

The automated tests are located in:
`backend/tests/test_multi_clinic_and_branding.py`

Execute via:
```bash
python backend/manage.py test tests.test_multi_clinic_and_branding
```
