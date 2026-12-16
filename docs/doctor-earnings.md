# Doctor Earnings & Financial Definitions

## Endpoints

- `GET /api/v1/doctors/me/earnings/?clinic_id=<optional>&date_from=&date_to=`
- `GET /api/v1/doctors/me/earnings/breakdown/?clinic_id=<optional>&date_from=&date_to=`

## Accounting Rules

1. **Completed Consultations Only**: Gross consultation value aggregates `Appointment.consultation_fee` across appointments with `status=COMPLETED` matching optional clinic/date filters.
2. **Verified Payment Distinction**: Collected amounts aggregate `Payment.amount` strictly where `Payment.status == PAID`. Failed, pending, or initiated payments do not count toward collected earnings.
3. **Commission & Clinic Share Separation**: `platform_commission_amount` and `clinic_calculated_share` sum historical `CommissionRecord` snapshots associated with those verified payments (`gross_amount == commission_amount + clinic_share`).
4. **Estimated Earnings Label**: Because doctor payouts are settled off-platform by affiliated clinics and no doctor payout ledger exists, all net amounts carry `is_estimate: true`, `paid_out_amount: "0.00"`, and `settlement_status: "ESTIMATE_PENDING_PAYOUT"`. SaaS subscription billing (`apps.subscriptions`) is excluded entirely.
