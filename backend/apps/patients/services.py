import html
import logging
from datetime import timedelta
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import status
from rest_framework.exceptions import APIException, NotFound, PermissionDenied, ValidationError

from apps.accounts.models import User, UserRole, UserStatus
from apps.accounts.services import create_verification_token
from apps.appointments.models import Appointment, AppointmentHistory, AppointmentStatus
from apps.appointments.services import (
    check_patient_cancellation_eligibility,
    check_patient_rescheduling_eligibility,
    get_appointment_cancellation_cutoff,
)
from apps.audit_logs.services import log_audit_event
from apps.clinics.models import ClinicStatus, DoctorClinicStatus
from apps.doctors.models import Doctor, DoctorVerificationStatus
from apps.notifications.models import Notification, NotificationPreference
from apps.payments.models import Payment, PaymentStatus
from apps.reviews.models import PatientReview
from .models import (
    AccountDeletionRequest,
    DeletionRequestStatus,
    PatientFavoriteDoctor,
    PatientProfile,
)

logger = logging.getLogger("apps.patients")


class PatientConflictException(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = _("A conflict occurred while processing the request.")
    default_code = "conflict"


def get_refund_status_summary(appointment: Appointment, payment: Optional[Payment]) -> Dict[str, Any]:
    """
    Computes honest, verified refund and payment display messages based strictly on
    persisted Appointment & Payment records. Never promises an unconfirmed refund.
    """
    p_status = payment.status if payment else appointment.payment_status
    if p_status == PaymentStatus.REFUNDED:
        return {
            "refund_status": "REFUNDED",
            "refund_message": "Your payment has been refunded to your original payment method.",
        }
    if p_status == PaymentStatus.PARTIALLY_REFUNDED:
        return {
            "refund_status": "PARTIALLY_REFUNDED",
            "refund_message": "A partial refund has been processed for this appointment.",
        }
    if p_status == PaymentStatus.REFUND_PENDING:
        return {
            "refund_status": "REFUND_PENDING",
            "refund_message": "A refund has been initiated and is awaiting gateway settlement.",
        }
    if appointment.status == AppointmentStatus.CANCELLED and p_status == PaymentStatus.PAID:
        return {
            "refund_status": "ELIGIBLE_OR_UNDER_REVIEW",
            "refund_message": (
                "This appointment was cancelled after payment verification. Any applicable refund "
                "must be confirmed by the payment gateway / clinic settlement team."
            ),
        }
    return {
        "refund_status": "NONE",
        "refund_message": "",
    }


def get_patient_dashboard_summary(patient: User) -> Dict[str, Any]:
    """
    Computes aggregated patient KPIs, next upcoming appointments (limit 5),
    and recent activity timeline (limit 8) with minimal DB queries.
    """
    now = timezone.now()
    appt_qs = Appointment.objects.filter(patient=patient)

    stats = appt_qs.aggregate(
        total_appointments=Count("id"),
        upcoming_appointments=Count(
            "id",
            filter=Q(
                start_at__gte=now,
                status__in=[
                    AppointmentStatus.CONFIRMED,
                    AppointmentStatus.PENDING_CONFIRMATION,
                    AppointmentStatus.RESCHEDULE_REQUIRED,
                ],
            ),
        ),
        completed_appointments=Count("id", filter=Q(status=AppointmentStatus.COMPLETED)),
        cancelled_appointments=Count("id", filter=Q(status=AppointmentStatus.CANCELLED)),
        no_show_appointments=Count("id", filter=Q(status=AppointmentStatus.NO_SHOW)),
        pending_payments=Count(
            "id",
            filter=Q(
                payment_status=PaymentStatus.PENDING,
                status__in=[AppointmentStatus.CONFIRMED, AppointmentStatus.PENDING_CONFIRMATION],
            ),
        ),
    )

    saved_doctors_count = PatientFavoriteDoctor.objects.filter(
        patient=patient,
        doctor__verification_status=DoctorVerificationStatus.VERIFIED,
        doctor__is_verified=True,
        doctor__user__is_active=True,
        doctor__user__status=UserStatus.ACTIVE,
    ).count()

    upcoming_qs = (
        appt_qs.filter(
            start_at__gte=now,
            status__in=[
                AppointmentStatus.CONFIRMED,
                AppointmentStatus.PENDING_CONFIRMATION,
                AppointmentStatus.RESCHEDULE_REQUIRED,
            ],
        )
        .select_related("doctor", "clinic", "clinic__organization", "review")
        .prefetch_related("payments")
        .order_by("start_at")[:5]
    )

    recent_activity = get_patient_activity_items(patient, limit=8)

    return {
        "kpis": {
            "total_appointments": stats["total_appointments"] or 0,
            "upcoming_appointments": stats["upcoming_appointments"] or 0,
            "completed_appointments": stats["completed_appointments"] or 0,
            "cancelled_appointments": stats["cancelled_appointments"] or 0,
            "no_show_appointments": stats["no_show_appointments"] or 0,
            "pending_payments": stats["pending_payments"] or 0,
            "saved_doctors": saved_doctors_count,
        },
        "upcoming_appointments": list(upcoming_qs),
        "recent_activity": recent_activity,
    }


def get_patient_activity_items(patient: User, limit: int = 50) -> List[Dict[str, Any]]:
    """
    Builds a normalized chronological activity feed scoped strictly to the patient.
    Merges in-app Notification events with AppointmentHistory lifecycle events
    when notifications are absent, keeping payloads safe and concise.
    """
    items: List[Dict[str, Any]] = []

    notifications = (
        Notification.objects.filter(recipient=patient)
        .order_by("-created_at")[:limit]
    )
    for n in notifications:
        items.append({
            "id": f"notif-{n.id}",
            "category": n.notification_type,
            "title": n.title,
            "description": n.message,
            "related_object_type": n.related_object_type,
            "related_object_id": n.related_object_id,
            "action_url": n.action_url,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        })

    if len(items) < limit:
        remaining = limit - len(items)
        history_entries = (
            AppointmentHistory.objects.filter(appointment__patient=patient)
            .select_related("appointment", "appointment__doctor", "appointment__clinic")
            .order_by("-created_at")[:remaining]
        )
        seen_keys = {(i["related_object_id"], i["category"]) for i in items}
        for h in history_entries:
            appt = h.appointment
            key = (str(appt.id), h.event_type)
            if key in seen_keys:
                continue
            items.append({
                "id": f"hist-{h.id}",
                "category": f"APPOINTMENT_{h.event_type}",
                "title": f"{h.get_event_type_display()} — {appt.booking_reference}",
                "description": (
                    f"Dr. {appt.doctor.full_name} at {appt.clinic.name}"
                    + (f" ({h.reason})" if h.reason else "")
                ),
                "related_object_type": "appointment",
                "related_object_id": str(appt.id),
                "action_url": f"/appointments/{appt.id}",
                "is_read": True,
                "created_at": h.created_at.isoformat(),
            })

    items.sort(key=lambda x: x["created_at"], reverse=True)
    return items[:limit]


def build_appointment_receipt_payload(patient: User, appointment: Appointment) -> Dict[str, Any]:
    """
    Builds structured booking confirmation + verified payment receipt data for an appointment.
    Strictly distinguishes Booking Confirmation from Official Payment Receipt.
    Never exposes internal commissions, clinic shares, or internal tenant payout details.
    """
    if appointment.patient_id != patient.id:
        raise PermissionDenied(_("You do not have permission to access this appointment receipt."))

    tz_name = appointment.clinic.timezone or "Asia/Kolkata"
    try:
        clinic_tz = ZoneInfo(tz_name)
    except Exception:
        clinic_tz = ZoneInfo("Asia/Kolkata")

    local_start = appointment.start_at.astimezone(clinic_tz)
    local_end = appointment.end_at.astimezone(clinic_tz)

    clinic = appointment.clinic
    address_parts = [
        clinic.address_line_1,
        clinic.address_line_2,
        clinic.city,
        clinic.state,
        clinic.pincode,
        clinic.country,
    ]
    clinic_address = ", ".join([p for p in address_parts if p])

    verified_payment = (
        Payment.objects.filter(
            appointment=appointment,
            patient=patient,
            status__in=[
                PaymentStatus.PAID,
                PaymentStatus.REFUNDED,
                PaymentStatus.PARTIALLY_REFUNDED,
            ],
        )
        .order_by("-paid_at", "-created_at")
        .first()
    )

    latest_payment = (
        verified_payment
        or Payment.objects.filter(appointment=appointment, patient=patient).order_by("-created_at").first()
    )
    refund_info = get_refund_status_summary(appointment, latest_payment)

    payment_receipt = None
    if verified_payment:
        method = (verified_payment.metadata or {}).get("method") or verified_payment.gateway_name or "ONLINE"
        payment_receipt = {
            "receipt_number": f"RCP-{appointment.booking_reference}",
            "payment_id": str(verified_payment.id),
            "transaction_reference": verified_payment.gateway_payment_id or verified_payment.gateway_order_id,
            "order_reference": verified_payment.gateway_order_id,
            "payment_method": str(method).upper(),
            "gateway_name": verified_payment.gateway_name,
            "amount_paid": str(verified_payment.amount),
            "currency": verified_payment.currency or appointment.currency or "INR",
            "status": verified_payment.status,
            "paid_at": verified_payment.paid_at.isoformat() if verified_payment.paid_at else verified_payment.updated_at.isoformat(),
            "refund_status": refund_info["refund_status"],
            "refund_message": refund_info["refund_message"],
        }

    return {
        "document_type": "PAYMENT_RECEIPT" if payment_receipt else "BOOKING_CONFIRMATION",
        "receipt_available": bool(payment_receipt),
        "receipt_unavailable_reason": (
            ""
            if payment_receipt
            else "A payment receipt will be generated once consultation payment is verified."
        ),
        "booking_confirmation": {
            "booking_reference": appointment.booking_reference,
            "appointment_id": str(appointment.id),
            "appointment_status": appointment.status,
            "payment_status": appointment.payment_status,
            "patient_name": patient.get_full_name(),
            "doctor_name": f"Dr. {appointment.doctor.full_name}",
            "doctor_specialization": appointment.doctor.specialization,
            "clinic_name": clinic.name,
            "branch_code": clinic.branch_code,
            "organization_name": clinic.organization.name if clinic.organization else None,
            "clinic_address": clinic_address,
            "clinic_phone": clinic.phone,
            "clinic_timezone": tz_name,
            "appointment_date": local_start.strftime("%Y-%m-%d"),
            "appointment_time": f"{local_start.strftime('%I:%M %p')} - {local_end.strftime('%I:%M %p')}",
            "consultation_fee": str(appointment.consultation_fee),
            "currency": appointment.currency or "INR",
            "booked_at": appointment.created_at.isoformat(),
        },
        "payment_receipt": payment_receipt,
    }


def render_receipt_html(receipt_data: Dict[str, Any]) -> str:
    """Renders a clean, self-contained HTML receipt/confirmation suitable for browser printing."""
    bc = receipt_data["booking_confirmation"]
    pr = receipt_data["payment_receipt"]
    if not pr:
        raise ValidationError({"detail": _("Official payment receipt is only available for verified paid appointments.")})

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Payment Receipt {html.escape(pr['receipt_number'])}</title>
<style>
  body {{ font-family: Arial, Helvetica, sans-serif; color: #0f172a; margin: 32px; background: #fff; }}
  .card {{ max-width: 720px; margin: 0 auto; border: 1px solid #cbd5e1; border-radius: 10px; padding: 28px; }}
  .header {{ display: flex; justify-content: space-between; border-bottom: 2px solid #0284c7; padding-bottom: 16px; margin-bottom: 20px; }}
  .brand {{ font-size: 22px; font-weight: 800; color: #0284c7; }}
  .meta {{ text-align: right; font-size: 12px; color: #475569; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 14px; font-size: 13px; }}
  td, th {{ padding: 10px 8px; border-bottom: 1px solid #e2e8f0; text-align: left; }}
  th {{ color: #64748b; font-weight: 600; width: 38%; }}
  .total {{ font-size: 16px; font-weight: 800; color: #047857; }}
  .footer {{ margin-top: 24px; font-size: 11px; color: #64748b; text-align: center; }}
</style>
</head>
<body>
  <div class="card">
    <div class="header">
      <div>
        <div class="brand">EazyDoc Payment Receipt</div>
        <div style="font-size:12px;color:#475569;margin-top:4px;">{html.escape(bc['clinic_name'])}</div>
      </div>
      <div class="meta">
        <div><strong>Receipt #:</strong> {html.escape(pr['receipt_number'])}</div>
        <div><strong>Booking Ref:</strong> {html.escape(bc['booking_reference'])}</div>
        <div><strong>Status:</strong> {html.escape(pr['status'])}</div>
      </div>
    </div>
    <table>
      <tr><th>Patient Name</th><td>{html.escape(bc['patient_name'])}</td></tr>
      <tr><th>Doctor</th><td>{html.escape(bc['doctor_name'])} ({html.escape(bc['doctor_specialization'])})</td></tr>
      <tr><th>Clinic & Address</th><td>{html.escape(bc['clinic_name'])} — {html.escape(bc['clinic_address'])}</td></tr>
      <tr><th>Consultation Date & Time</th><td>{html.escape(bc['appointment_date'])} | {html.escape(bc['appointment_time'])} ({html.escape(bc['clinic_timezone'])})</td></tr>
      <tr><th>Transaction Reference</th><td>{html.escape(str(pr['transaction_reference']))}</td></tr>
      <tr><th>Payment Method</th><td>{html.escape(pr['payment_method'])} ({html.escape(pr['gateway_name'])})</td></tr>
      <tr><th>Paid Timestamp</th><td>{html.escape(pr['paid_at'])}</td></tr>
      <tr><th>Amount Paid</th><td class="total">{html.escape(pr['currency'])} {html.escape(pr['amount_paid'])}</td></tr>
    </table>
    <div class="footer">
      Official computer-generated consultation payment receipt. Retain for your personal records.
    </div>
  </div>
</body>
</html>"""


def _pdf_escape(text: str) -> str:
    ascii_text = str(text).encode("latin-1", errors="replace").decode("latin-1")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def render_receipt_pdf(receipt_data: Dict[str, Any]) -> bytes:
    """
    Generates a clean, standards-compliant PDF 1.4 consultation payment receipt
    without requiring external system PDF binaries.
    """
    pr = receipt_data["payment_receipt"]
    if not pr:
        raise ValidationError({"detail": _("Official payment receipt is only available for verified paid appointments.")})

    bc = receipt_data["booking_confirmation"]
    lines = [
        ("F2", 16, f"EazyDoc Official Payment Receipt"),
        ("F1", 10, f"Receipt Number: {pr['receipt_number']}    |    Booking Ref: {bc['booking_reference']}"),
        ("F1", 10, "-------------------------------------------------------------------------------"),
        ("F1", 11, f"Patient Name:   {bc['patient_name']}"),
        ("F1", 11, f"Doctor:         {bc['doctor_name']} ({bc['doctor_specialization']})"),
        ("F1", 11, f"Clinic/Branch:  {bc['clinic_name']}"),
        ("F1", 10, f"Clinic Address: {bc['clinic_address'][:85]}"),
        ("F1", 11, f"Visit Schedule: {bc['appointment_date']} {bc['appointment_time']} ({bc['clinic_timezone']})"),
        ("F1", 10, "-------------------------------------------------------------------------------"),
        ("F1", 11, f"Payment Status: {pr['status']}"),
        ("F1", 11, f"Payment Method: {pr['payment_method']} via {pr['gateway_name']}"),
        ("F1", 11, f"Transaction ID: {pr['transaction_reference']}"),
        ("F1", 11, f"Order ID:       {pr['order_reference']}"),
        ("F1", 11, f"Paid At:        {pr['paid_at']}"),
        ("F2", 13, f"Total Paid:     {pr['currency']} {pr['amount_paid']}"),
        ("F1", 9, "-------------------------------------------------------------------------------"),
        ("F1", 9, "Verified payment receipt generated by EazyDoc Patient Self-Service Portal."),
    ]

    stream_cmds = ["BT"]
    y = 750
    for font_key, font_size, line_text in lines:
        stream_cmds.append(f"/{font_key} {font_size} Tf")
        stream_cmds.append(f"1 0 0 1 50 {y} Tm")
        stream_cmds.append(f"({_pdf_escape(line_text)}) Tj")
        y -= 24 if font_size >= 13 else 20
    stream_cmds.append("ET")
    stream_bytes = "\n".join(stream_cmds).encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
        + stream_bytes
        + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"6 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
    ]

    buffer = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buffer))
        buffer.extend(obj)

    xref_pos = len(buffer)
    buffer.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    buffer.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buffer.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    buffer.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return bytes(buffer)


def add_favorite_doctor(patient: User, doctor_id: Any, request=None) -> PatientFavoriteDoctor:
    """
    Saves a verified, publicly eligible doctor to the patient's favorites.
    Prevents duplicates cleanly and handles suspended/invalid doctors.
    """
    try:
        doctor = Doctor.objects.select_related("user").get(id=doctor_id)
    except Doctor.DoesNotExist:
        raise NotFound(_("Doctor not found."))

    if (
        doctor.verification_status != DoctorVerificationStatus.VERIFIED
        or not doctor.is_verified
        or not doctor.user.is_active
        or doctor.user.status != UserStatus.ACTIVE
    ):
        raise ValidationError({"detail": _("This doctor is currently suspended or unavailable for saving.")})

    has_active_clinic = doctor.clinic_associations.filter(
        status=DoctorClinicStatus.ACTIVE,
        clinic__status=ClinicStatus.APPROVED,
    ).exists()
    if not has_active_clinic:
        raise ValidationError({"detail": _("This doctor has no active clinic practice locations.")})

    fav, created = PatientFavoriteDoctor.objects.get_or_create(patient=patient, doctor=doctor)
    if created:
        log_audit_event(
            action="PATIENT_FAVORITE_ADDED",
            resource_type="patient_favorite_doctor",
            actor=patient,
            resource_id=str(fav.id),
            request=request,
            details={"doctor_id": str(doctor.id)},
        )
    return fav


def remove_favorite_doctor(patient: User, doctor_id: Any, request=None) -> None:
    """Removes a doctor from the patient's own favorites list."""
    deleted_count, _ = PatientFavoriteDoctor.objects.filter(
        patient=patient,
        doctor_id=doctor_id,
    ).delete()
    if deleted_count == 0:
        raise NotFound(_("Doctor is not in your saved favorites."))
    log_audit_event(
        action="PATIENT_FAVORITE_REMOVED",
        resource_type="patient_favorite_doctor",
        actor=patient,
        resource_id=str(doctor_id),
        request=request,
    )


def update_patient_profile(patient: User, data: Dict[str, Any], request=None) -> PatientProfile:
    """
    Atomically updates allowed User + PatientProfile fields.
    - Resets email verification and dispatches verification email if email changes.
    - Resets phone verification if phone number changes.
    - Never permits role, status, or privilege escalation.
    """
    with transaction.atomic():
        locked_user = User.objects.select_for_update().get(id=patient.id)
        profile = PatientProfile.get_for_user(locked_user)

        user_fields_to_update = []
        email_changed = False
        phone_changed = False

        if "first_name" in data:
            locked_user.first_name = data["first_name"].strip()
            user_fields_to_update.append("first_name")
        if "last_name" in data:
            locked_user.last_name = data["last_name"].strip()
            user_fields_to_update.append("last_name")

        if "email" in data:
            new_email = data["email"].strip().lower()
            if new_email != locked_user.email:
                if User.objects.filter(email__iexact=new_email).exclude(id=locked_user.id).exists():
                    raise ValidationError({"email": _("This email address is already registered to another account.")})
                locked_user.email = new_email
                locked_user.is_verified = False
                user_fields_to_update.extend(["email", "is_verified"])
                email_changed = True

        if "phone" in data:
            new_phone = data["phone"].strip() if data["phone"] else None
            if new_phone != locked_user.phone:
                if new_phone and User.objects.filter(phone=new_phone).exclude(id=locked_user.id).exists():
                    raise ValidationError({"phone": _("This phone number is already in use.")})
                locked_user.phone = new_phone
                user_fields_to_update.append("phone")
                phone_changed = True

        if user_fields_to_update:
            locked_user.save(update_fields=[*set(user_fields_to_update), "updated_at"])

        profile_fields = [
            "date_of_birth",
            "gender",
            "address_line_1",
            "address_line_2",
            "city",
            "state",
            "postal_code",
            "emergency_contact_name",
            "emergency_contact_phone",
            "emergency_contact_relation",
            "review_display_preference",
            "default_anonymous_reviews",
        ]
        updated_profile_fields = []
        for field in profile_fields:
            if field in data:
                val = data[field]
                if isinstance(val, str):
                    val = val.strip()
                setattr(profile, field, val)
                updated_profile_fields.append(field)

        if phone_changed:
            profile.phone_verified = False
            profile.phone_verified_at = None
            updated_profile_fields.extend(["phone_verified", "phone_verified_at"])

        if updated_profile_fields:
            profile.save(update_fields=[*set(updated_profile_fields), "updated_at"])

        log_audit_event(
            action="PATIENT_PROFILE_UPDATED",
            resource_type="patient_profile",
            actor=locked_user,
            resource_id=str(profile.id),
            request=request,
            details={
                "email_changed": email_changed,
                "phone_changed": phone_changed,
                "updated_fields": sorted(set(user_fields_to_update + updated_profile_fields)),
            },
        )

        if email_changed:
            transaction.on_commit(lambda: create_verification_token(locked_user))

    return profile


def change_patient_password(user: User, current_password: str, new_password: str, request=None) -> None:
    """Securely validates current password, runs Django password validators, and audits change."""
    if not user.check_password(current_password):
        raise ValidationError({"current_password": _("Current password is incorrect.")})

    try:
        validate_password(new_password, user=user)
    except DjangoValidationError as exc:
        raise ValidationError({"new_password": list(exc.messages)})

    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])

    log_audit_event(
        action="PATIENT_PASSWORD_CHANGED",
        resource_type="user",
        actor=user,
        resource_id=str(user.id),
        request=request,
    )


def submit_account_deletion_request(
    user: User,
    password: str,
    reason: str = "",
    deactivate_immediately: bool = False,
    request=None,
) -> AccountDeletionRequest:
    """
    Creates an auditable AccountDeletionRequest after password verification.
    Never hard-deletes financial, appointment, payment, or audit trail records.
    """
    if not user.check_password(password):
        raise ValidationError({"password": _("Password confirmation failed. Please verify your password.")})

    with transaction.atomic():
        if AccountDeletionRequest.objects.filter(user=user, status=DeletionRequestStatus.PENDING).exists():
            raise PatientConflictException(_("An account deletion request is already pending for your account."))

        req_obj = AccountDeletionRequest.objects.create(
            user=user,
            status=DeletionRequestStatus.APPROVED if deactivate_immediately else DeletionRequestStatus.PENDING,
            reason=reason.strip(),
            identity_confirmed=True,
            retention_acknowledged=True,
            reviewed_at=timezone.now() if deactivate_immediately else None,
        )

        if deactivate_immediately:
            user.is_active = False
            user.status = UserStatus.INACTIVE
            user.save(update_fields=["is_active", "status", "updated_at"])

        log_audit_event(
            action="PATIENT_ACCOUNT_DELETION_REQUESTED",
            resource_type="account_deletion_request",
            actor=user,
            resource_id=str(req_obj.id),
            request=request,
            details={"deactivate_immediately": deactivate_immediately},
        )

    return req_obj


def export_patient_account_data(user: User, request=None) -> Dict[str, Any]:
    """
    Exports sanitized personal account data, appointments, verified payment receipts,
    saved doctors, and reviews belonging exclusively to the authenticated patient.
    """
    profile = PatientProfile.get_for_user(user)
    appointments = (
        Appointment.objects.filter(patient=user)
        .select_related("doctor", "clinic")
        .order_by("-start_at")[:200]
    )
    payments = (
        Payment.objects.filter(patient=user, status__in=[PaymentStatus.PAID, PaymentStatus.REFUNDED, PaymentStatus.PARTIALLY_REFUNDED])
        .select_related("appointment", "clinic")
        .order_by("-created_at")[:200]
    )
    reviews = (
        PatientReview.objects.filter(patient=user)
        .select_related("doctor", "clinic")
        .order_by("-created_at")[:200]
    )
    favorites = (
        PatientFavoriteDoctor.objects.filter(patient=user)
        .select_related("doctor")
        .order_by("-created_at")[:100]
    )

    log_audit_event(
        action="PATIENT_DATA_EXPORTED",
        resource_type="user",
        actor=user,
        resource_id=str(user.id),
        request=request,
    )

    return {
        "exported_at": timezone.now().isoformat(),
        "account": {
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "phone": user.phone,
            "is_verified": user.is_verified,
            "created_at": user.created_at.isoformat(),
        },
        "profile": {
            "date_of_birth": profile.date_of_birth.isoformat() if profile.date_of_birth else None,
            "gender": profile.gender,
            "address_line_1": profile.address_line_1,
            "address_line_2": profile.address_line_2,
            "city": profile.city,
            "state": profile.state,
            "postal_code": profile.postal_code,
            "emergency_contact_name": profile.emergency_contact_name,
            "emergency_contact_phone": profile.emergency_contact_phone,
            "emergency_contact_relation": profile.emergency_contact_relation,
        },
        "appointments": [
            {
                "booking_reference": a.booking_reference,
                "doctor": a.doctor.full_name,
                "clinic": a.clinic.name,
                "start_at": a.start_at.isoformat(),
                "status": a.status,
                "payment_status": a.payment_status,
                "consultation_fee": str(a.consultation_fee),
            }
            for a in appointments
        ],
        "payments": [
            {
                "booking_reference": p.appointment.booking_reference,
                "clinic": p.clinic.name,
                "amount": str(p.amount),
                "currency": p.currency,
                "status": p.status,
                "transaction_reference": p.gateway_payment_id or p.gateway_order_id,
                "paid_at": p.paid_at.isoformat() if p.paid_at else None,
            }
            for p in payments
        ],
        "reviews": [
            {
                "doctor": r.doctor.full_name,
                "clinic": r.clinic.name,
                "overall_rating": r.overall_rating,
                "review_title": r.review_title,
                "review_text": r.review_text,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in reviews
        ],
        "favorite_doctors": [
            {"doctor": f.doctor.full_name, "specialization": f.doctor.specialization, "saved_at": f.created_at.isoformat()}
            for f in favorites
        ],
    }
