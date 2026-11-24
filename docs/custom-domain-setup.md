# Custom Domain & Subdomain Setup Guide

## 1. Overview & Architecture

EazyDoc supports two distinct domain mapping mechanisms for clinic branches:
1. **Platform Subdomains**: Instant subdomain allocations under the primary domain (e.g., `caremax.eazydoc.com`). Automatically verified and active immediately upon creation.
2. **Custom Apex / Vanity Domains**: Fully independent custom domains (e.g., `booking.caremax.com` or `careclinic.in`). Require DNS TXT challenge verification prior to activation.

---

## 2. DNS Verification Challenge Protocol

To prevent domain hijacking and unauthorized vanity URLs, custom domains follow a strict verification protocol:

```mermaid
sequenceDiagram
    autonumber
    actor Owner as Clinic Owner
    participant App as EazyDoc Platform
    participant DNS as Customer DNS Provider
    
    Owner->>App: Register Domain (booking.caremax.com)
    App-->>Owner: Return Pending Domain + Verification Token (eazydoc-verify-abc123xyz)
    Owner->>DNS: Create TXT Record (_eazydoc-challenge.booking.caremax.com = eazydoc-verify-abc123xyz)
    Owner->>App: POST /domains/{id}/verify/
    App->>DNS: Query TXT Record
    alt Token Matches
        App-->>Owner: Domain VERIFIED & Activated
    else Token Missing or Mismatch
        App-->>Owner: Verification FAILED (Retry after DNS propagation)
    end
```

### DNS Record Parameters:
- **Type**: `TXT`
- **Host / Name**: `_eazydoc-challenge` (or `_eazydoc-challenge.booking.caremax.com`)
- **Value**: `eazydoc-verify-{unique_token}`
- **TTL**: 300 seconds (or Automatic)

---

## 3. Host Header Validation & Anti-Cache Poisoning

To mitigate cache poisoning, host header spoofing, and malicious origin attacks:
1. Incoming HTTP requests are stripped of port numbers.
2. The domain is queried against active `ClinicDomain` records where `verification_status="VERIFIED"` and `is_active=True`.
3. If no matching verified domain or valid platform subdomain exists, Django responds with HTTP 400 Bad Request or HTTP 404 Not Found.
4. Unverified custom domains are never routed to tenant booking portals.

---

## 4. API Endpoints

### 4.1 Register Domain
- **Endpoint**: `POST /api/v1/clinics/{clinic_id}/domains/`
- **Payload**:
  ```json
  {
    "domain_name": "booking.caremax.com",
    "is_subdomain": false
  }
  ```
- **Response**: Returns domain record with status `PENDING` and assigned `verification_token`.

### 4.2 Verify Domain
- **Endpoint**: `POST /api/v1/clinics/{clinic_id}/domains/{domain_id}/verify/`
- **Response**:
  ```json
  {
    "success": true,
    "message": "Domain verified successfully.",
    "domain": {
      "id": "d1e2f3a4-b5c6-7890-1234-567890abcdef",
      "domain_name": "booking.caremax.com",
      "verification_status": "VERIFIED",
      "is_active": true
    }
  }
  ```

### 4.3 Delete Domain
- **Endpoint**: `DELETE /api/v1/clinics/{clinic_id}/domains/{domain_id}/`
- **Response**: HTTP 204 No Content.
