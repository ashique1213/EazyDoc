import logging
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from config.validators import parse_uuid_param

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.appointments.models import Appointment, AppointmentStatus
from apps.appointments.services import report_doctor_unavailability_for_appointment
from apps.audit_logs.services import log_audit_event
from apps.clinics.models import Clinic, DoctorClinic, DoctorClinicStatus
from apps.notifications.models import Notification
from apps.notifications.services import handle_time_off_event
from apps.payments.models import CommissionRecord, Payment, PaymentStatus
from apps.reviews.models import PatientReview, ReviewStatus
from apps.reviews.services import get_doctor_rating_summary, get_public_author_display
from apps.schedules.models import (
    BlockedSlot,
    DoctorSchedule,
    DoctorTimeOffRequest,
    DoctorUnavailability,
    TimeOffRequestStatus,
    Weekday,
)
from apps.schedules.services import generate_doctor_availability_slots
from apps.doctors.models import Doctor

logger = logging.getLogger(__name__)


def _safe_zone(tz_name: Optional[str]) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name or "Asia/Kolkata")
    except Exception:
        logger.warning("Unknown clinic timezone '%s', falling back to Asia/Kolkata", tz_name)
        return ZoneInfo("Asia/Kolkata")


def _validate_doctor_clinic_scope(doctor: Doctor, clinic_id: Optional[str]) -> Optional[DoctorClinic]:
    """Ensures optional clinic_id is a valid UUID belonging to an association owned by this doctor."""
    parsed_id = parse_uuid_param(clinic_id, "clinic_id")
    if not parsed_id:
        return None
    assoc = (
        DoctorClinic.objects.select_related("clinic", "clinic__organization")
        .filter(doctor=doctor, clinic_id=parsed_id)
        .first()
    )
    if not assoc:
        raise PermissionDenied(_("You are not affiliated with the selected clinic."))
    return assoc


def get_doctor_patient_summary(appointment: Appointment, *, include_contact: bool = False) -> Dict[str, Any]:
    """
    Returns privacy-conscious patient info permitted for an assigned doctor appointment.
    Contact info (phone) is shared only for active operational visits when authorized.
    Never exposes unrelated patient metadata or internal credentials.
    """
    patient = appointment.patient
    full_name = f"{patient.first_name} {patient.last_name}".strip() or "Verified Patient"
    data: Dict[str, Any] = {
        "display_name": full_name,
        "first_name": patient.first_name,
        "last_name_initial": f"{patient.last_name[0]}." if patient.last_name else "",
    }
    if include_contact and appointment.status in (
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.PENDING_CONFIRMATION,
        AppointmentStatus.RESCHEDULE_REQUIRED,
    ):
        data["phone"] = patient.phone
    return data


def format_doctor_appointment(appointment: Appointment, *, include_history: bool = False) -> Dict[str, Any]:
    """Formats an appointment localized to its clinic timezone for Doctor Portal views."""
    clinic = appointment.clinic
    tz_name = clinic.timezone or "Asia/Kolkata"
    clinic_tz = _safe_zone(tz_name)
    local_start = appointment.start_at.astimezone(clinic_tz)
    local_end = appointment.end_at.astimezone(clinic_tz)

    duration_minutes = int((appointment.end_at - appointment.start_at).total_seconds() // 60)
    is_active_visit = appointment.status in (
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.RESCHEDULE_REQUIRED,
    )

    payload: Dict[str, Any] = {
        "id": str(appointment.id),
        "booking_reference": appointment.booking_reference,
        "status": appointment.status,
        "payment_status": appointment.payment_status,
        "consultation_type": "In-Person Consultation",
        "consultation_fee": str(appointment.consultation_fee),
        "currency": appointment.currency or "INR",
        "start_at": appointment.start_at.isoformat(),
        "end_at": appointment.end_at.isoformat(),
        "local_date": local_start.strftime("%Y-%m-%d"),
        "local_start_time": local_start.strftime("%I:%M %p"),
        "local_end_time": local_end.strftime("%I:%M %p"),
        "duration_minutes": duration_minutes,
        "reschedule_required": appointment.reschedule_required,
        "cancellation_reason": appointment.cancellation_reason,
        "cancelled_at": appointment.cancelled_at.isoformat() if appointment.cancelled_at else None,
        "patient_note": appointment.patient_note,
        "can_confirm": appointment.status == AppointmentStatus.PENDING_CONFIRMATION,
        "can_complete": is_active_visit,
        "can_mark_no_show": appointment.status == AppointmentStatus.CONFIRMED,
        "can_report_unavailability": appointment.status in (
            AppointmentStatus.CONFIRMED,
            AppointmentStatus.PENDING_CONFIRMATION,
        ),
        "patient": get_doctor_patient_summary(appointment, include_contact=include_history),
        "clinic": {
            "id": str(clinic.id),
            "name": clinic.name,
            "branch_code": clinic.branch_code,
            "organization_name": clinic.organization.name if clinic.organization else None,
            "address_line_1": clinic.address_line_1,
            "city": clinic.city,
            "state": clinic.state,
            "pincode": clinic.pincode,
            "phone": clinic.phone,
            "timezone": tz_name,
        },
        "created_at": appointment.created_at.isoformat(),
        "updated_at": appointment.updated_at.isoformat(),
    }

    if include_history:
        history_items = []
        for h in appointment.history.select_related("actor").order_by("-created_at"):
            actor_name = (
                h.actor.get_full_name()
                if h.actor and callable(getattr(h.actor, "get_full_name", None))
                else getattr(h.actor, "email", "System")
            )
            history_items.append({
                "id": str(h.id),
                "event_type": h.event_type,
                "previous_status": h.previous_status,
                "new_status": h.new_status,
                "actor_name": actor_name or "System",
                "actor_role": h.actor_role,
                "reason": h.reason,
                "is_exception": h.is_exception,
                "created_at": h.created_at.isoformat(),
            })
        payload["history"] = history_items

    return payload


def get_doctor_clinic_associations_summary(doctor: Doctor, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns enriched DoctorClinic associations including clinic/branch address and schedule configuration counts."""
    qs = (
        DoctorClinic.objects.filter(doctor=doctor)
        .select_related("clinic", "clinic__organization", "invited_by")
        .annotate(
            active_shifts_count=Count(
                "schedules",
                filter=Q(schedules__is_active=True),
                distinct=True,
            )
        )
        .order_by("-created_at")
    )
    if status_filter and status_filter.upper() != "ALL":
        qs = qs.filter(status=status_filter.upper())

    results: List[Dict[str, Any]] = []
    for assoc in qs:
        clinic = assoc.clinic
        active_shifts = getattr(assoc, "active_shifts_count", 0) or 0
        results.append({
            "id": str(assoc.id),
            "status": assoc.status,
            "consultation_fee": str(assoc.consultation_fee),
            "follow_up_fee": str(assoc.follow_up_fee),
            "appointment_duration_minutes": assoc.appointment_duration_minutes,
            "invitation_message": assoc.invitation_message,
            "invited_by_name": (
                f"{assoc.invited_by.first_name} {assoc.invited_by.last_name}".strip() or assoc.invited_by.email
                if assoc.invited_by
                else None
            ),
            "accepted_at": assoc.accepted_at.isoformat() if assoc.accepted_at else None,
            "rejected_at": assoc.rejected_at.isoformat() if assoc.rejected_at else None,
            "removed_at": assoc.removed_at.isoformat() if assoc.removed_at else None,
            "created_at": assoc.created_at.isoformat(),
            "active_shifts_count": active_shifts,
            "schedule_status": "CONFIGURED" if active_shifts > 0 else "UNCONFIGURED",
            "clinic": {
                "id": str(clinic.id),
                "name": clinic.name,
                "slug": clinic.slug,
                "branch_code": clinic.branch_code,
                "is_main_branch": clinic.is_main_branch,
                "organization_name": clinic.organization.name if clinic.organization else None,
                "address_line_1": clinic.address_line_1,
                "address_line_2": clinic.address_line_2,
                "city": clinic.city,
                "state": clinic.state,
                "pincode": clinic.pincode,
                "phone": clinic.phone,
                "status": clinic.status,
                "timezone": clinic.timezone or "Asia/Kolkata",
                "is_publicly_bookable": clinic.is_publicly_bookable,
            },
        })
    return results


def doctor_leave_clinic_association(
    doctor: Doctor,
    association_id: str,
    reason: str = "",
    actor=None,
    request=None,
) -> DoctorClinic:
    """
    Allows an authenticated doctor to leave an ACTIVE clinic association cleanly without
    affecting their other clinic associations or historical appointment ledgers.
    Blocks voluntary departure if unresolved future active appointments exist at that clinic.
    """
    with transaction.atomic():
        assoc = (
            DoctorClinic.objects.select_for_update()
            .select_related("clinic", "clinic__owner")
            .filter(id=association_id, doctor=doctor)
            .first()
        )
        if not assoc:
            raise NotFound(_("Clinic association not found."))

        if assoc.status != DoctorClinicStatus.ACTIVE:
            raise ValidationError(
                {"detail": _("Only active clinic associations can be left (current status: %(status)s).") % {"status": assoc.status}}
            )

        now = timezone.now()
        upcoming_active = Appointment.objects.filter(
            doctor=doctor,
            clinic=assoc.clinic,
            start_at__gte=now,
            status__in=[
                AppointmentStatus.CONFIRMED,
                AppointmentStatus.PENDING_CONFIRMATION,
                AppointmentStatus.RESCHEDULE_REQUIRED,
            ],
        ).count()
        if upcoming_active > 0:
            raise ValidationError(
                {
                    "detail": _(
                        "Cannot leave clinic while %(count)s upcoming appointment(s) are still scheduled. "
                        "Please report unavailability or coordinate with clinic administration first."
                    )
                    % {"count": upcoming_active}
                }
            )

        assoc.status = DoctorClinicStatus.REMOVED
        assoc.removed_at = now
        assoc.save(update_fields=["status", "removed_at", "updated_at"])

        # Deactivate shifts belonging strictly to this doctor-clinic association
        DoctorSchedule.objects.filter(doctor_clinic=assoc, is_active=True).update(
            is_active=False, updated_at=now
        )

        log_audit_event(
            action="DOCTOR_LEFT_CLINIC_ASSOCIATION",
            resource_type="DoctorClinic",
            resource_id=str(assoc.id),
            clinic_id=str(assoc.clinic_id),
            actor=actor or doctor.user,
            request=request,
            details={
                "doctor_id": str(doctor.id),
                "clinic_name": assoc.clinic.name,
                "reason": reason.strip(),
            },
        )

        return assoc


def get_doctor_dashboard_payload(doctor: Doctor, clinic_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Computes complete real-time metrics, today's schedule, upcoming appointments,
    recent reviews, clinic overview, and notifications for the authenticated doctor.
    """
    selected_assoc = _validate_doctor_clinic_scope(doctor, clinic_id)
    now = timezone.now()

    appt_qs = Appointment.objects.filter(doctor=doctor).select_related("clinic", "clinic__organization", "patient")
    if selected_assoc:
        appt_qs = appt_qs.filter(clinic=selected_assoc.clinic)

    status_counts = appt_qs.aggregate(
        total=Count("id"),
        completed=Count("id", filter=Q(status=AppointmentStatus.COMPLETED)),
        cancelled=Count("id", filter=Q(status=AppointmentStatus.CANCELLED)),
        no_show=Count("id", filter=Q(status=AppointmentStatus.NO_SHOW)),
        upcoming=Count(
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
    )

    # Calculate "today's appointments" accurately against clinic local timezone(s)
    today_appts: List[Appointment] = []
    window_start = now - timedelta(hours=36)
    window_end = now + timedelta(hours=36)
    for appt in appt_qs.filter(start_at__gte=window_start, start_at__lte=window_end).order_by("start_at"):
        ctz = _safe_zone(appt.clinic.timezone)
        local_today = now.astimezone(ctz).date()
        if appt.start_at.astimezone(ctz).date() == local_today:
            today_appts.append(appt)

    upcoming_list = [
        format_doctor_appointment(a)
        for a in appt_qs.filter(
            start_at__gte=now,
            status__in=[
                AppointmentStatus.CONFIRMED,
                AppointmentStatus.PENDING_CONFIRMATION,
                AppointmentStatus.RESCHEDULE_REQUIRED,
            ],
        ).order_by("start_at")[:6]
    ]

    # Active associations & today's recurring shifts
    associations_summary = get_doctor_clinic_associations_summary(doctor)
    active_associations = [a for a in associations_summary if a["status"] == DoctorClinicStatus.ACTIVE]

    today_shifts: List[Dict[str, Any]] = []
    shifts_qs = DoctorSchedule.objects.filter(
        doctor_clinic__doctor=doctor,
        doctor_clinic__status=DoctorClinicStatus.ACTIVE,
        is_active=True,
    ).select_related("doctor_clinic__clinic")
    if selected_assoc:
        shifts_qs = shifts_qs.filter(doctor_clinic=selected_assoc)

    for shift in shifts_qs.order_by("start_time"):
        clinic = shift.doctor_clinic.clinic
        ctz = _safe_zone(clinic.timezone)
        clinic_today = now.astimezone(ctz).date()
        if shift.day_of_week == clinic_today.weekday():
            if shift.effective_from and clinic_today < shift.effective_from:
                continue
            if shift.effective_until and clinic_today > shift.effective_until:
                continue
            today_shifts.append({
                "schedule_id": str(shift.id),
                "clinic_id": str(clinic.id),
                "clinic_name": clinic.name,
                "branch_code": clinic.branch_code,
                "timezone": clinic.timezone or "Asia/Kolkata",
                "start_time": shift.start_time.strftime("%H:%M"),
                "end_time": shift.end_time.strftime("%H:%M"),
                "slot_duration_minutes": shift.effective_slot_duration,
                "buffer_minutes": shift.buffer_minutes,
            })

    # Ratings & reviews (strictly published reviews)
    rating_summary = get_doctor_rating_summary(doctor)
    reviews_qs = PatientReview.objects.filter(
        doctor=doctor, status=ReviewStatus.PUBLISHED
    ).select_related("patient", "clinic", "response")
    if selected_assoc:
        reviews_qs = reviews_qs.filter(clinic=selected_assoc.clinic)

    recent_reviews = []
    for rev in reviews_qs.order_by("-created_at")[:5]:
        recent_reviews.append({
            "id": str(rev.id),
            "overall_rating": rev.overall_rating,
            "review_title": rev.review_title,
            "review_text": rev.review_text,
            "author_display": get_public_author_display(rev),
            "clinic_name": rev.clinic.name,
            "has_response": hasattr(rev, "response"),
            "created_at": rev.created_at.isoformat(),
        })

    # Estimated earnings from actual completed/paid records (clearly marked as estimate)
    earnings_overview = get_doctor_earnings_overview(doctor, clinic_id=clinic_id)

    # Recent notifications for this doctor user
    recent_notifications = []
    for notif in Notification.objects.filter(recipient=doctor.user).order_by("-created_at")[:6]:
        recent_notifications.append({
            "id": str(notif.id),
            "title": notif.title,
            "message": notif.message,
            "notification_type": notif.notification_type,
            "is_read": notif.is_read,
            "action_url": notif.action_url,
            "created_at": notif.created_at.isoformat(),
        })

    return {
        "selected_clinic_id": str(selected_assoc.clinic_id) if selected_assoc else None,
        "kpis": {
            "total_appointments": status_counts["total"] or 0,
            "today_appointments": len(today_appts),
            "upcoming_appointments": status_counts["upcoming"] or 0,
            "completed_appointments": status_counts["completed"] or 0,
            "cancelled_appointments": status_counts["cancelled"] or 0,
            "no_show_appointments": status_counts["no_show"] or 0,
            "active_clinics_count": len(active_associations),
            "average_rating": rating_summary["average_rating"],
            "total_published_reviews": rating_summary["total_reviews"],
            "estimated_consultation_earnings": earnings_overview["summary"]["estimated_doctor_earnings"],
            "earnings_currency": "INR",
            "earnings_is_estimate": True,
            "settlement_status": earnings_overview["summary"]["settlement_status"],
        },
        "today_appointments": [format_doctor_appointment(a) for a in today_appts],
        "today_shifts": today_shifts,
        "upcoming_appointments": upcoming_list,
        "recent_reviews": recent_reviews,
        "clinic_associations": associations_summary,
        "recent_notifications": recent_notifications,
    }


def get_doctor_schedules_overview(doctor: Doctor, clinic_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Returns clinic-scoped recurring schedules, active breaks/buffers, administrative
    blocked slots, approved unavailabilities, and pending/recent time-off requests.
    """
    selected_assoc = _validate_doctor_clinic_scope(doctor, clinic_id)
    now = timezone.now()

    assoc_qs = DoctorClinic.objects.filter(
        doctor=doctor, status=DoctorClinicStatus.ACTIVE
    ).select_related("clinic", "clinic__organization")
    if selected_assoc:
        assoc_qs = assoc_qs.filter(id=selected_assoc.id)

    shifts_qs = DoctorSchedule.objects.filter(
        doctor_clinic__in=assoc_qs
    ).select_related("doctor_clinic__clinic").order_by("day_of_week", "start_time")

    shifts_data = []
    for s in shifts_qs:
        shifts_data.append({
            "id": str(s.id),
            "doctor_clinic_id": str(s.doctor_clinic_id),
            "clinic_id": str(s.doctor_clinic.clinic_id),
            "clinic_name": s.doctor_clinic.clinic.name,
            "clinic_timezone": s.doctor_clinic.clinic.timezone or "Asia/Kolkata",
            "day_of_week": s.day_of_week,
            "day_name": Weekday(s.day_of_week).label,
            "start_time": s.start_time.strftime("%H:%M"),
            "end_time": s.end_time.strftime("%H:%M"),
            "effective_from": s.effective_from.isoformat() if s.effective_from else None,
            "effective_until": s.effective_until.isoformat() if s.effective_until else None,
            "slot_duration_minutes": s.effective_slot_duration,
            "buffer_minutes": s.buffer_minutes,
            "max_patients_per_slot": s.max_patients_per_slot,
            "is_active": s.is_active,
        })

    blocked_qs = BlockedSlot.objects.filter(
        doctor_clinic__in=assoc_qs,
        date__gte=now.date() - timedelta(days=7),
    ).select_related("doctor_clinic__clinic").order_by("date", "start_time")[:100]

    blocked_data = [
        {
            "id": str(b.id),
            "clinic_id": str(b.doctor_clinic.clinic_id),
            "clinic_name": b.doctor_clinic.clinic.name,
            "date": b.date.isoformat(),
            "start_time": b.start_time.strftime("%H:%M"),
            "end_time": b.end_time.strftime("%H:%M") if b.end_time else None,
            "reason": b.reason,
        }
        for b in blocked_qs
    ]

    unavail_qs = DoctorUnavailability.objects.filter(doctor=doctor).select_related("clinic")
    if selected_assoc:
        unavail_qs = unavail_qs.filter(Q(clinic__isnull=True) | Q(clinic=selected_assoc.clinic))
    unavail_data = [
        {
            "id": str(u.id),
            "clinic_id": str(u.clinic_id) if u.clinic_id else None,
            "clinic_name": u.clinic.name if u.clinic else "All Affiliated Clinics",
            "start_datetime": u.start_datetime.isoformat(),
            "end_datetime": u.end_datetime.isoformat(),
            "reason": u.reason,
            "reason_display": u.get_reason_display(),
            "notes": u.notes,
        }
        for u in unavail_qs.order_by("-start_datetime")[:50]
    ]

    return {
        "clinics": get_doctor_clinic_associations_summary(doctor, status_filter=DoctorClinicStatus.ACTIVE),
        "schedules": shifts_data,
        "blocked_slots": blocked_data,
        "unavailabilities": unavail_data,
    }


def get_doctor_availability_calendar(
    doctor: Doctor,
    start_date: date,
    end_date: date,
    clinic_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Reuses `generate_doctor_availability_slots` across a bounded date range (max 42 days)
    and active affiliated clinics so the Doctor Portal renders day/week/month availability
    without duplicating slot-generation logic.
    """
    if end_date < start_date or (end_date - start_date).days > 42:
        raise ValidationError({"detail": _("Availability calendar range must be between 0 and 42 days.")})

    selected_assoc = _validate_doctor_clinic_scope(doctor, clinic_id)
    assoc_qs = DoctorClinic.objects.filter(
        doctor=doctor, status=DoctorClinicStatus.ACTIVE
    ).select_related("doctor__user", "clinic")
    if selected_assoc:
        assoc_qs = assoc_qs.filter(id=selected_assoc.id)

    days_payload: List[Dict[str, Any]] = []
    cursor = start_date
    associations = list(assoc_qs)

    while cursor <= end_date:
        clinic_slots = []
        total_day_slots = 0
        available_day_slots = 0
        booked_day_slots = 0
        blocked_or_leave_slots = 0

        for assoc in associations:
            availability = generate_doctor_availability_slots(
                doctor_clinic=assoc,
                target_date=cursor,
                check_past=False,
            )
            slots = availability.get("slots", [])
            booked_count = sum(1 for s in slots if not s["is_available"] and "booked" in (s.get("reason") or "").lower())
            unavail_count = sum(1 for s in slots if not s["is_available"] and "booked" not in (s.get("reason") or "").lower())
            total_day_slots += availability.get("total_slots", 0)
            available_day_slots += availability.get("available_slots_count", 0)
            booked_day_slots += booked_count
            blocked_or_leave_slots += unavail_count

            if slots or not availability.get("is_eligible"):
                clinic_slots.append({
                    "clinic_id": str(assoc.clinic_id),
                    "clinic_name": assoc.clinic.name,
                    "timezone": assoc.clinic.timezone or "Asia/Kolkata",
                    "total_slots": availability.get("total_slots", 0),
                    "available_slots_count": availability.get("available_slots_count", 0),
                    "booked_slots_count": booked_count,
                    "blocked_or_leave_count": unavail_count,
                    "is_eligible": availability.get("is_eligible", True),
                    "eligibility_error": availability.get("eligibility_error"),
                    "slots": slots,
                })

        days_payload.append({
            "date": cursor.isoformat(),
            "day_of_week": cursor.weekday(),
            "day_name": Weekday(cursor.weekday()).label,
            "total_slots": total_day_slots,
            "available_slots_count": available_day_slots,
            "booked_slots_count": booked_day_slots,
            "blocked_or_leave_count": blocked_or_leave_slots,
            "clinics": clinic_slots,
        })
        cursor += timedelta(days=1)

    return {
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "days": days_payload,
    }


def submit_doctor_time_off_request(
    *,
    doctor: Doctor,
    clinic_id: Any,
    leave_type: str,
    start_datetime: datetime,
    end_datetime: datetime,
    reason: str,
    notes: str = "",
    actor=None,
    request=None,
) -> Dict[str, Any]:
    """Submits a clinic-scoped time-off request awaiting clinic owner/staff approval."""
    assoc = (
        DoctorClinic.objects.select_related("clinic", "clinic__owner")
        .filter(doctor=doctor, clinic_id=clinic_id, status=DoctorClinicStatus.ACTIVE)
        .first()
    )
    if not assoc:
        raise PermissionDenied(_("Time-off requests must target one of your active clinic associations."))

    if end_datetime <= start_datetime:
        raise ValidationError({"end_datetime": _("End datetime must be strictly after start datetime.")})

    # Prevent duplicate overlapping pending/approved time-off requests at same clinic
    overlapping = DoctorTimeOffRequest.objects.filter(
        doctor=doctor,
        clinic=assoc.clinic,
        status__in=[TimeOffRequestStatus.PENDING, TimeOffRequestStatus.APPROVED],
        start_datetime__lt=end_datetime,
        end_datetime__gt=start_datetime,
    ).exists()
    if overlapping:
        raise ValidationError(
            {"detail": _("You already have a pending or approved time-off request overlapping this window at this clinic.")}
        )

    affected_count = Appointment.objects.filter(
        doctor=doctor,
        clinic=assoc.clinic,
        start_at__lt=end_datetime,
        end_at__gt=start_datetime,
        status__in=[AppointmentStatus.CONFIRMED, AppointmentStatus.PENDING_CONFIRMATION],
    ).count()

    with transaction.atomic():
        req_obj = DoctorTimeOffRequest.objects.create(
            doctor=doctor,
            clinic=assoc.clinic,
            doctor_clinic=assoc,
            leave_type=leave_type,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            reason=reason,
            notes=notes.strip(),
            status=TimeOffRequestStatus.PENDING,
        )

        log_audit_event(
            action="DOCTOR_TIME_OFF_REQUESTED",
            resource_type="DoctorTimeOffRequest",
            resource_id=str(req_obj.id),
            clinic_id=str(assoc.clinic_id),
            actor=actor or doctor.user,
            request=request,
            details={
                "leave_type": leave_type,
                "start": start_datetime.isoformat(),
                "end": end_datetime.isoformat(),
                "affected_appointments_count": affected_count,
            },
        )

        req_id = req_obj.id
        transaction.on_commit(lambda: handle_time_off_event("time_off_submitted", req_id))

    return {
        "request": req_obj,
        "affected_appointments_count": affected_count,
    }


def cancel_doctor_time_off_request(doctor: Doctor, time_off_id: Any, actor=None, request=None) -> DoctorTimeOffRequest:
    """Allows a doctor to cancel their own pending time-off request."""
    with transaction.atomic():
        req_obj = (
            DoctorTimeOffRequest.objects.select_for_update()
            .select_related("clinic")
            .filter(id=time_off_id, doctor=doctor)
            .first()
        )
        if not req_obj:
            raise NotFound(_("Time-off request not found."))

        if req_obj.status != TimeOffRequestStatus.PENDING:
            raise ValidationError(
                {"detail": _("Only pending time-off requests can be cancelled (current status: %(status)s).") % {"status": req_obj.status}}
            )

        req_obj.status = TimeOffRequestStatus.CANCELLED
        req_obj.save(update_fields=["status", "updated_at"])

        log_audit_event(
            action="DOCTOR_TIME_OFF_CANCELLED",
            resource_type="DoctorTimeOffRequest",
            resource_id=str(req_obj.id),
            clinic_id=str(req_obj.clinic_id),
            actor=actor or doctor.user,
            request=request,
            details={"status": req_obj.status},
        )
        return req_obj


def review_doctor_time_off_request(
    *,
    time_off_id: Any,
    clinic: Clinic,
    reviewer,
    decision: str,
    review_notes: str = "",
    request=None,
) -> Dict[str, Any]:
    """
    Approves or rejects a doctor's pending time-off request on behalf of a clinic.
    Approving atomically creates a DoctorUnavailability record so availability slots update,
    and routes any overlapping confirmed appointments through the unavailability-resolution workflow
    (never silently cancelling them).
    """
    decision_norm = decision.strip().upper()
    if decision_norm not in ("APPROVE", "REJECT"):
        raise ValidationError({"decision": _("Decision must be APPROVE or REJECT.")})

    with transaction.atomic():
        req_obj = (
            DoctorTimeOffRequest.objects.select_for_update()
            .select_related("doctor", "doctor__user", "clinic")
            .filter(id=time_off_id, clinic=clinic)
            .first()
        )
        if not req_obj:
            raise NotFound(_("Time-off request not found for this clinic."))

        if req_obj.status != TimeOffRequestStatus.PENDING:
            raise ValidationError(
                {"detail": _("Only pending time-off requests can be reviewed (current status: %(status)s).") % {"status": req_obj.status}}
            )

        now = timezone.now()
        req_obj.reviewed_by = reviewer
        req_obj.reviewed_at = now
        req_obj.review_notes = review_notes.strip()
        flagged_appointments_count = 0

        if decision_norm == "APPROVE":
            unavail = DoctorUnavailability.objects.create(
                doctor=req_obj.doctor,
                clinic=req_obj.clinic,
                start_datetime=req_obj.start_datetime,
                end_datetime=req_obj.end_datetime,
                reason=req_obj.reason,
                notes=req_obj.notes or review_notes.strip(),
            )
            req_obj.status = TimeOffRequestStatus.APPROVED
            req_obj.unavailability = unavail
            req_obj.save(update_fields=["status", "unavailability", "reviewed_by", "reviewed_at", "review_notes", "updated_at"])

            # Safely move any overlapping confirmed/pending appointments into RESCHEDULE_REQUIRED workflow
            overlapping_appts = Appointment.objects.filter(
                doctor=req_obj.doctor,
                clinic=req_obj.clinic,
                start_at__lt=req_obj.end_datetime,
                end_at__gt=req_obj.start_datetime,
                status__in=[AppointmentStatus.CONFIRMED, AppointmentStatus.PENDING_CONFIRMATION],
            ).select_related("clinic", "doctor", "patient")

            for appt in overlapping_appts:
                report_doctor_unavailability_for_appointment(
                    appointment=appt,
                    reported_by=reviewer,
                    reason=req_obj.notes or f"Doctor approved time-off ({req_obj.get_reason_display()})",
                    action="RESCHEDULE_REQUIRED",
                )
                flagged_appointments_count += 1

            event_name = "time_off_approved"
            audit_action = "DOCTOR_TIME_OFF_APPROVED"
        else:
            req_obj.status = TimeOffRequestStatus.REJECTED
            req_obj.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_notes", "updated_at"])
            event_name = "time_off_rejected"
            audit_action = "DOCTOR_TIME_OFF_REJECTED"

        log_audit_event(
            action=audit_action,
            resource_type="DoctorTimeOffRequest",
            resource_id=str(req_obj.id),
            clinic_id=str(clinic.id),
            actor=reviewer,
            request=request,
            details={
                "decision": decision_norm,
                "flagged_appointments_count": flagged_appointments_count,
            },
        )

        req_id = req_obj.id
        transaction.on_commit(lambda: handle_time_off_event(event_name, req_id))

    return {
        "request": req_obj,
        "flagged_appointments_count": flagged_appointments_count,
    }


def _apply_earnings_filters(
    doctor: Doctor,
    clinic_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
):
    selected_assoc = _validate_doctor_clinic_scope(doctor, clinic_id)
    appt_qs = Appointment.objects.filter(doctor=doctor).select_related("clinic", "doctor_clinic")
    if selected_assoc:
        appt_qs = appt_qs.filter(clinic=selected_assoc.clinic)
    if date_from:
        appt_qs = appt_qs.filter(start_at__date__gte=date_from)
    if date_to:
        appt_qs = appt_qs.filter(start_at__date__lte=date_to)
    return appt_qs, selected_assoc


def get_doctor_earnings_overview(
    doctor: Doctor,
    clinic_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Computes financial metrics strictly from real Appointment, Payment, and CommissionRecord rows.
    Explicitly distinguishes gross consultation value, verified collections, platform commission,
    clinic calculated share, and estimated doctor earnings pending clinic settlement.
    """
    appt_qs, selected_assoc = _apply_earnings_filters(doctor, clinic_id, date_from, date_to)
    completed_qs = appt_qs.filter(status=AppointmentStatus.COMPLETED)

    completed_stats = completed_qs.aggregate(
        completed_count=Count("id"),
        gross_completed_value=Sum("consultation_fee"),
    )

    paid_payments_qs = Payment.objects.filter(
        appointment__in=completed_qs,
        status=PaymentStatus.PAID,
    )
    payment_stats = paid_payments_qs.aggregate(
        collected_amount=Sum("amount"),
    )
    refunded_stats = Payment.objects.filter(
        appointment__in=appt_qs,
        status__in=[PaymentStatus.REFUNDED, PaymentStatus.PARTIALLY_REFUNDED],
    ).aggregate(refunded_amount=Sum("amount"))

    comm_stats = CommissionRecord.objects.filter(
        payment__in=paid_payments_qs
    ).aggregate(
        platform_commission=Sum("commission_amount"),
        clinic_share=Sum("clinic_share"),
    )

    gross_val = Decimal(str(completed_stats["gross_completed_value"] or "0.00"))
    collected_amt = Decimal(str(payment_stats["collected_amount"] or "0.00"))
    refunded_amt = Decimal(str(refunded_stats["refunded_amount"] or "0.00"))
    commission_amt = Decimal(str(comm_stats["platform_commission"] or "0.00"))
    # If verified Payment rows exist without a CommissionRecord (e.g. direct payment fixtures), fall back safely:
    clinic_share_amt = Decimal(str(comm_stats["clinic_share"] or collected_amt))
    pending_collection_amt = max(Decimal("0.00"), gross_val - collected_amt)

    return {
        "selected_clinic_id": str(selected_assoc.clinic_id) if selected_assoc else None,
        "summary": {
            "completed_consultations": completed_stats["completed_count"] or 0,
            "gross_consultation_value": f"{gross_val:.2f}",
            "collected_payment_amount": f"{collected_amt:.2f}",
            "pending_payment_value": f"{pending_collection_amt:.2f}",
            "refunded_amount": f"{refunded_amt:.2f}",
            "platform_commission_amount": f"{commission_amt:.2f}",
            "clinic_calculated_share": f"{clinic_share_amt:.2f}",
            "estimated_doctor_earnings": f"{clinic_share_amt:.2f}",
            "paid_out_amount": "0.00",
            "currency": "INR",
            "is_estimate": True,
            "settlement_status": "ESTIMATE_PENDING_PAYOUT",
            "disclaimer": (
                "Estimated consultation earnings reflect verified clinic net collections after platform commission. "
                "Actual disbursements are managed off-platform by your affiliated clinics; no payout ledger exists."
            ),
        },
        "payment_status_counts": {
            "paid": completed_qs.filter(payment_status="PAID").count(),
            "pending": completed_qs.filter(payment_status="PENDING").count(),
            "not_required": completed_qs.filter(payment_status="NOT_REQUIRED").count(),
            "refunded": appt_qs.filter(payment_status="REFUNDED").count(),
        },
    }


def get_doctor_earnings_breakdown(
    doctor: Doctor,
    clinic_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> Dict[str, Any]:
    """Returns clinic-wise, date-wise, and month-wise earnings breakdowns for the doctor."""
    appt_qs, _ = _apply_earnings_filters(doctor, clinic_id, date_from, date_to)
    completed_appts = list(
        appt_qs.filter(status=AppointmentStatus.COMPLETED).select_related("clinic").order_by("start_at")
    )
    appt_ids = [a.id for a in completed_appts]

    paid_by_appt = {
        p.appointment_id: p
        for p in Payment.objects.filter(appointment_id__in=appt_ids, status=PaymentStatus.PAID)
    }
    comm_by_appt = {
        c.appointment_id: c
        for c in CommissionRecord.objects.filter(appointment_id__in=appt_ids)
    }

    by_clinic: Dict[str, Dict[str, Any]] = {}
    by_date: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"date": "", "consultations": 0, "gross_value": Decimal("0.00"), "collected_amount": Decimal("0.00"), "estimated_earnings": Decimal("0.00")}
    )
    by_month: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"month": "", "consultations": 0, "gross_value": Decimal("0.00"), "collected_amount": Decimal("0.00"), "estimated_earnings": Decimal("0.00")}
    )

    for appt in completed_appts:
        ctz = _safe_zone(appt.clinic.timezone)
        local_dt = appt.start_at.astimezone(ctz)
        day_key = local_dt.strftime("%Y-%m-%d")
        month_key = local_dt.strftime("%Y-%m")
        cid = str(appt.clinic_id)

        paid_payment = paid_by_appt.get(appt.id)
        comm = comm_by_appt.get(appt.id)

        gross = appt.consultation_fee or Decimal("0.00")
        collected = paid_payment.amount if paid_payment else Decimal("0.00")
        comm_amt = comm.commission_amount if (comm and paid_payment) else Decimal("0.00")
        est_net = (comm.clinic_share if (comm and paid_payment) else collected)

        if cid not in by_clinic:
            by_clinic[cid] = {
                "clinic_id": cid,
                "clinic_name": appt.clinic.name,
                "branch_code": appt.clinic.branch_code,
                "consultations": 0,
                "gross_value": Decimal("0.00"),
                "collected_amount": Decimal("0.00"),
                "platform_commission": Decimal("0.00"),
                "estimated_earnings": Decimal("0.00"),
            }
        by_clinic[cid]["consultations"] += 1
        by_clinic[cid]["gross_value"] += gross
        by_clinic[cid]["collected_amount"] += collected
        by_clinic[cid]["platform_commission"] += comm_amt
        by_clinic[cid]["estimated_earnings"] += est_net

        by_date[day_key]["date"] = day_key
        by_date[day_key]["consultations"] += 1
        by_date[day_key]["gross_value"] += gross
        by_date[day_key]["collected_amount"] += collected
        by_date[day_key]["estimated_earnings"] += est_net

        by_month[month_key]["month"] = month_key
        by_month[month_key]["consultations"] += 1
        by_month[month_key]["gross_value"] += gross
        by_month[month_key]["collected_amount"] += collected
        by_month[month_key]["estimated_earnings"] += est_net

    clinic_rows = [
        {
            **row,
            "gross_value": f"{row['gross_value']:.2f}",
            "collected_amount": f"{row['collected_amount']:.2f}",
            "platform_commission": f"{row['platform_commission']:.2f}",
            "estimated_earnings": f"{row['estimated_earnings']:.2f}",
        }
        for row in sorted(by_clinic.values(), key=lambda x: x["clinic_name"])
    ]
    date_rows = [
        {
            **row,
            "gross_value": f"{row['gross_value']:.2f}",
            "collected_amount": f"{row['collected_amount']:.2f}",
            "estimated_earnings": f"{row['estimated_earnings']:.2f}",
        }
        for row in sorted(by_date.values(), key=lambda x: x["date"], reverse=True)
    ]
    month_rows = [
        {
            **row,
            "gross_value": f"{row['gross_value']:.2f}",
            "collected_amount": f"{row['collected_amount']:.2f}",
            "estimated_earnings": f"{row['estimated_earnings']:.2f}",
        }
        for row in sorted(by_month.values(), key=lambda x: x["month"], reverse=True)
    ]

    return {
        "by_clinic": clinic_rows,
        "by_date": date_rows,
        "by_month": month_rows,
    }
