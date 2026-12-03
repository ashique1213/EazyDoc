import html
import logging
import re
from datetime import timedelta
from typing import Any, Dict, Optional
from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import status
from rest_framework.exceptions import APIException, NotFound, PermissionDenied, ValidationError

from apps.accounts.models import User, UserRole, UserStatus
from apps.appointments.models import Appointment, AppointmentStatus
from apps.audit_logs.services import log_audit_event
from apps.clinics.models import Clinic, ClinicOrganization, ClinicStatus, OrganizationStatus
from apps.doctors.models import Doctor, DoctorVerificationStatus
from .models import (
    PatientReview,
    ReviewAuditAction,
    ReviewAuditLog,
    ReviewReport,
    ReviewReportReason,
    ReviewReportStatus,
    ReviewResponse,
    ReviewStatus,
)
from .permissions import user_owns_clinic_or_org

logger = logging.getLogger("apps.reviews")

HTML_TAG_RE = re.compile(r"<[^>]*?>", re.DOTALL)
DANGEROUS_URI_RE = re.compile(r"(javascript:|vbscript:|data\s*:\s*text/html)", re.IGNORECASE)
CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class ReviewConflictException(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = _("A conflict occurred while processing the review request.")
    default_code = "conflict"


def sanitize_user_text(value: Optional[str], max_length: int = 2000) -> str:
    """
    Strips HTML tags, dangerous protocol patterns, and control characters to prevent stored XSS.
    Repeatedly unescapes & strips tags so double-encoded payloads cannot survive.
    """
    if not value:
        return ""
    cleaned = str(value)
    # Remove control bytes
    cleaned = CONTROL_CHARS_RE.sub("", cleaned)
    # Unescape HTML entities up to 2 passes and strip HTML tags
    for _ in range(2):
        cleaned = html.unescape(cleaned)
        cleaned = HTML_TAG_RE.sub("", cleaned)
    # Neutralize dangerous inline URI patterns
    cleaned = DANGEROUS_URI_RE.sub("", cleaned)
    # Normalize excess horizontal whitespace while preserving line breaks
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    cleaned = cleaned.strip()
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length].strip()
    return cleaned


def get_public_author_display(user: Optional[User], is_anonymous: bool = False) -> str:
    """
    Returns a privacy-safe display name for public review feeds.
    Respects patient privacy display preferences and never exposes email, phone, or internal IDs.
    """
    if is_anonymous or not user:
        return "Verified Patient"

    pref = None
    try:
        profile = getattr(user, "patient_profile", None)
        if profile:
            if profile.default_anonymous_reviews or profile.review_display_preference == "ANONYMOUS":
                return "Verified Patient"
            pref = profile.review_display_preference
    except Exception:
        pass

    first = (getattr(user, "first_name", "") or "").strip()
    last = (getattr(user, "last_name", "") or "").strip()
    if pref == "FIRST_NAME" and first:
        return first
    if first and last:
        return f"{first} {last[0].upper()}."
    if first:
        return first
    return "Verified Patient"


def _dispatch_review_notification(event_name: str, review_id: Any, **kwargs) -> None:
    """Safely triggers notification dispatch without failing review persistence."""
    try:
        from apps.notifications.services import handle_review_event
        handle_review_event(event_name, review_id, **kwargs)
    except Exception as exc:
        logger.error(
            "Failed to dispatch notification '%s' for review %s: %s",
            event_name,
            review_id,
            exc,
            exc_info=True,
        )


def _record_review_audit(
    review: PatientReview,
    action: str,
    actor: Optional[User] = None,
    previous_status: str = "",
    new_status: str = "",
    metadata: Optional[Dict[str, Any]] = None,
    request=None,
) -> ReviewAuditLog:
    """Creates an immutable ReviewAuditLog row and mirrors critical actions to AuditLog."""
    actor_role = getattr(actor, "role", "") if actor else "SYSTEM"
    entry = ReviewAuditLog.objects.create(
        review=review,
        actor=actor if (actor and getattr(actor, "is_authenticated", False)) else None,
        actor_role=actor_role,
        action=action,
        previous_status=previous_status,
        new_status=new_status or review.status,
        metadata=metadata or {},
    )
    log_audit_event(
        action=f"REVIEW_{action}",
        resource_type="patient_review",
        actor=actor,
        resource_id=str(review.id),
        clinic_id=str(review.clinic_id),
        request=request,
        details={
            "previous_status": previous_status,
            "new_status": new_status or review.status,
            **(metadata or {}),
        },
    )
    return entry


def create_review(
    patient: User,
    appointment_id: Any,
    overall_rating: int,
    review_text: str,
    review_title: str = "",
    communication_rating: Optional[int] = None,
    punctuality_rating: Optional[int] = None,
    service_rating: Optional[int] = None,
    is_anonymous: bool = False,
    request=None,
) -> PatientReview:
    """
    Validates eligibility and atomically creates a verified patient review for a COMPLETED appointment.
    Uses row locking and DB uniqueness constraints to eliminate duplicate submissions under concurrency.
    """
    if not patient or not patient.is_authenticated:
        raise PermissionDenied(_("Authentication is required to submit a review."))
    if not patient.is_active or patient.status != UserStatus.ACTIVE:
        raise PermissionDenied(_("Your account is inactive or suspended."))
    if patient.role != UserRole.PATIENT:
        raise PermissionDenied(_("Only patient accounts can submit appointment reviews."))

    clean_title = sanitize_user_text(review_title, max_length=150)
    clean_text = sanitize_user_text(review_text, max_length=2000)
    if len(clean_text) < 10:
        raise ValidationError({"review_text": _("Review description must contain at least 10 valid characters.")})

    with transaction.atomic():
        try:
            appointment = (
                Appointment.objects.select_for_update()
                .select_related(
                    "patient",
                    "doctor",
                    "doctor__user",
                    "clinic",
                    "clinic__organization",
                )
                .get(id=appointment_id)
            )
        except Appointment.DoesNotExist:
            raise NotFound(_("The specified appointment was not found."))

        # 1. Ownership verification
        if appointment.patient_id != patient.id:
            raise PermissionDenied(_("You can only review appointments belonging to your own account."))

        # 2. Appointment status eligibility
        if appointment.status != AppointmentStatus.COMPLETED:
            raise ValidationError(
                {
                    "appointment_id": _(
                        f"Only COMPLETED appointments can be reviewed. Current status: {appointment.status}."
                    )
                }
            )

        # 3. Prevent doctors reviewing themselves
        doctor = appointment.doctor
        if doctor.user_id == patient.id:
            raise PermissionDenied(_("Doctors cannot submit reviews for their own services."))

        # 4. Prevent reviews for suspended or invalid entities
        if doctor.verification_status == DoctorVerificationStatus.SUSPENDED or not doctor.user.is_active or doctor.user.status != UserStatus.ACTIVE:
            raise ValidationError({"appointment_id": _("Reviews cannot be submitted for a suspended or inactive doctor.")})

        clinic = appointment.clinic
        if clinic.status == ClinicStatus.SUSPENDED or clinic.status != ClinicStatus.APPROVED:
            raise ValidationError({"appointment_id": _("Reviews cannot be submitted for a suspended or unapproved clinic.")})

        if clinic.organization and clinic.organization.status == OrganizationStatus.SUSPENDED:
            raise ValidationError({"appointment_id": _("Reviews cannot be submitted for a suspended clinic organization.")})

        # 5. Duplicate check
        if PatientReview.objects.filter(appointment=appointment).exists():
            raise ReviewConflictException(_("A review has already been submitted for this appointment."))

        edit_days = getattr(settings, "REVIEW_EDIT_WINDOW_DAYS", 7)
        expires_at = timezone.now() + timedelta(days=edit_days)

        try:
            review = PatientReview.objects.create(
                appointment=appointment,
                patient=patient,
                doctor=doctor,
                clinic=clinic,
                organization=clinic.organization,
                overall_rating=overall_rating,
                communication_rating=communication_rating,
                punctuality_rating=punctuality_rating,
                service_rating=service_rating,
                review_title=clean_title,
                review_text=clean_text,
                is_anonymous=bool(is_anonymous),
                status=ReviewStatus.PUBLISHED,
                is_verified_booking=True,
                edit_window_expires_at=expires_at,
            )
        except IntegrityError:
            raise ReviewConflictException(_("A review has already been submitted for this appointment."))

        _record_review_audit(
            review=review,
            action=ReviewAuditAction.CREATED,
            actor=patient,
            previous_status="",
            new_status=ReviewStatus.PUBLISHED,
            metadata={
                "overall_rating": overall_rating,
                "doctor_id": str(doctor.id),
                "clinic_id": str(clinic.id),
            },
            request=request,
        )

        review_id = review.id
        transaction.on_commit(lambda: _dispatch_review_notification("review_created", review_id))

    return review


def edit_review(
    actor: User,
    review: PatientReview,
    data: Dict[str, Any],
    request=None,
) -> PatientReview:
    """
    Edits an existing review within the patient edit window (or by Super Admin with audited reason).
    """
    is_admin = actor.role == UserRole.SUPER_ADMIN
    if not is_admin:
        if actor.role != UserRole.PATIENT or review.patient_id != actor.id:
            raise PermissionDenied(_("You can only edit your own reviews."))
        if review.status in (ReviewStatus.HIDDEN, ReviewStatus.REMOVED):
            raise PermissionDenied(_("Moderated reviews cannot be edited by the patient."))
        if timezone.now() > review.edit_window_expires_at:
            raise ValidationError(
                {"detail": _("The editing window for this review has expired.")}
            )
    else:
        reason = sanitize_user_text(data.get("moderation_reason", ""), max_length=500)
        if len(reason) < 3:
            raise ValidationError(
                {"moderation_reason": _("Super Admin edits require an administrative reason.")}
            )

    with transaction.atomic():
        locked = PatientReview.objects.select_for_update().get(id=review.id)
        changed_fields = []
        audit_changes = {}

        for rating_field in ("overall_rating", "communication_rating", "punctuality_rating", "service_rating"):
            if rating_field in data and data[rating_field] != getattr(locked, rating_field):
                audit_changes[rating_field] = {
                    "old": getattr(locked, rating_field),
                    "new": data[rating_field],
                }
                setattr(locked, rating_field, data[rating_field])
                changed_fields.append(rating_field)

        if "review_title" in data:
            clean_title = sanitize_user_text(data["review_title"], max_length=150)
            if clean_title != locked.review_title:
                audit_changes["review_title"] = {"old": locked.review_title, "new": clean_title}
                locked.review_title = clean_title
                changed_fields.append("review_title")

        if "review_text" in data:
            clean_text = sanitize_user_text(data["review_text"], max_length=2000)
            if len(clean_text) < 10:
                raise ValidationError({"review_text": _("Review description must contain at least 10 valid characters.")})
            if clean_text != locked.review_text:
                audit_changes["review_text"] = {"old_length": len(locked.review_text), "new_length": len(clean_text)}
                locked.review_text = clean_text
                changed_fields.append("review_text")

        if "is_anonymous" in data and bool(data["is_anonymous"]) != locked.is_anonymous:
            audit_changes["is_anonymous"] = {"old": locked.is_anonymous, "new": bool(data["is_anonymous"])}
            locked.is_anonymous = bool(data["is_anonymous"])
            changed_fields.append("is_anonymous")

        if changed_fields:
            locked.save(update_fields=[*changed_fields, "updated_at"])
            _record_review_audit(
                review=locked,
                action=ReviewAuditAction.ADMIN_EDITED if is_admin else ReviewAuditAction.EDITED,
                actor=actor,
                previous_status=locked.status,
                new_status=locked.status,
                metadata={
                    "changes": audit_changes,
                    **({"moderation_reason": sanitize_user_text(data.get("moderation_reason", ""), 500)} if is_admin else {}),
                },
                request=request,
            )

    return locked


def create_review_response(
    actor: User,
    review: PatientReview,
    response_text: str,
    request=None,
) -> ReviewResponse:
    """
    Creates the single allowed official response from the reviewed doctor or authorized clinic owner.
    Never alters patient ratings.
    """
    _validate_responder_authorization(actor, review)

    if review.status == ReviewStatus.REMOVED:
        raise ValidationError({"detail": _("Cannot respond to a removed review.")})

    clean_text = sanitize_user_text(response_text, max_length=1500)
    if len(clean_text) < 5:
        raise ValidationError({"response_text": _("Response must contain at least 5 valid characters.")})

    with transaction.atomic():
        locked_review = PatientReview.objects.select_for_update().get(id=review.id)
        if ReviewResponse.objects.filter(review=locked_review).exists():
            raise ReviewConflictException(_("An official response already exists for this review. Use PATCH to edit it."))

        try:
            response_obj = ReviewResponse.objects.create(
                review=locked_review,
                responder=actor,
                responder_role=actor.role,
                response_text=clean_text,
            )
        except IntegrityError:
            raise ReviewConflictException(_("An official response already exists for this review."))

        _record_review_audit(
            review=locked_review,
            action=ReviewAuditAction.RESPONSE_CREATED,
            actor=actor,
            previous_status=locked_review.status,
            new_status=locked_review.status,
            metadata={"responder_role": actor.role, "response_length": len(clean_text)},
            request=request,
        )

        responder_label = (
            f"Dr. {locked_review.doctor.full_name}"
            if actor.role == UserRole.DOCTOR
            else locked_review.clinic.name
        )
        review_id = locked_review.id
        transaction.on_commit(
            lambda: _dispatch_review_notification(
                "review_response_added",
                review_id,
                responder_label=responder_label,
                version=str(int(response_obj.created_at.timestamp())),
            )
        )

    return response_obj


def edit_review_response(
    actor: User,
    review: PatientReview,
    response_text: str,
    request=None,
) -> ReviewResponse:
    """Edits the existing official response with a full before/after audit log."""
    _validate_responder_authorization(actor, review)

    if review.status == ReviewStatus.REMOVED:
        raise ValidationError({"detail": _("Cannot edit response on a removed review.")})

    clean_text = sanitize_user_text(response_text, max_length=1500)
    if len(clean_text) < 5:
        raise ValidationError({"response_text": _("Response must contain at least 5 valid characters.")})

    with transaction.atomic():
        locked_review = PatientReview.objects.select_for_update().get(id=review.id)
        try:
            response_obj = ReviewResponse.objects.select_for_update().get(review=locked_review)
        except ReviewResponse.DoesNotExist:
            raise NotFound(_("No response exists for this review yet."))

        previous_text = response_obj.response_text
        response_obj.response_text = clean_text
        response_obj.responder = actor
        response_obj.responder_role = actor.role
        response_obj.save(update_fields=["response_text", "responder", "responder_role", "updated_at"])

        _record_review_audit(
            review=locked_review,
            action=ReviewAuditAction.RESPONSE_EDITED,
            actor=actor,
            previous_status=locked_review.status,
            new_status=locked_review.status,
            metadata={
                "responder_role": actor.role,
                "previous_text": previous_text,
                "new_text": clean_text,
            },
            request=request,
        )

    return response_obj


def _validate_responder_authorization(actor: User, review: PatientReview) -> None:
    if not actor or not actor.is_authenticated or not actor.is_active or actor.status != UserStatus.ACTIVE:
        raise PermissionDenied(_("Active authentication required."))
    if actor.role == UserRole.DOCTOR:
        if review.doctor.user_id != actor.id:
            raise PermissionDenied(_("Doctors can only respond to reviews about their own consultations."))
        return
    if actor.role == UserRole.CLINIC_OWNER:
        if not user_owns_clinic_or_org(actor, review.clinic):
            raise PermissionDenied(_("You do not have ownership authority for this clinic's reviews."))
        return
    raise PermissionDenied(_("Only the associated doctor or authorized clinic owner can respond to reviews."))


def report_review(
    actor: User,
    review: PatientReview,
    reason: str,
    description: str = "",
    request=None,
) -> ReviewReport:
    """
    Submits a moderation report against a review.
    Prevents duplicate reports from the same user and preserves review visibility until admin triage.
    """
    if not actor or not actor.is_authenticated or not actor.is_active or actor.status != UserStatus.ACTIVE:
        raise PermissionDenied(_("Authentication required to report a review."))

    if review.patient_id == actor.id:
        raise ValidationError({"detail": _("You cannot report your own review.")})

    if review.status in (ReviewStatus.HIDDEN, ReviewStatus.REMOVED):
        raise ValidationError({"detail": _("This review has already been removed from public display.")})

    if reason not in ReviewReportReason.values:
        raise ValidationError({"reason": _("Invalid report reason selected.")})

    clean_desc = sanitize_user_text(description, max_length=1000)

    with transaction.atomic():
        if ReviewReport.objects.filter(review=review, reported_by=actor).exists():
            raise ReviewConflictException(_("You have already reported this review."))

        try:
            report = ReviewReport.objects.create(
                review=review,
                reported_by=actor,
                reason=reason,
                description=clean_desc,
                status=ReviewReportStatus.PENDING,
            )
        except IntegrityError:
            raise ReviewConflictException(_("You have already reported this review."))

        _record_review_audit(
            review=review,
            action=ReviewAuditAction.REPORTED,
            actor=actor,
            previous_status=review.status,
            new_status=review.status,
            metadata={"report_id": str(report.id), "reason": reason},
            request=request,
        )

    return report


def moderate_review(
    admin_user: User,
    review: PatientReview,
    target_status: str,
    moderation_reason: str,
    request=None,
) -> PatientReview:
    """
    Super Admin moderation action: PUBLISHED (restore), HIDDEN, FLAGGED, or REMOVED.
    Preserves full history and never modifies appointment or payment records.
    """
    if not admin_user or admin_user.role != UserRole.SUPER_ADMIN:
        raise PermissionDenied(_("Only platform Super Administrators can moderate reviews."))

    if target_status not in ReviewStatus.values:
        raise ValidationError({"status": _("Invalid target moderation status.")})

    clean_reason = sanitize_user_text(moderation_reason, max_length=1000)
    if len(clean_reason) < 3:
        raise ValidationError({"moderation_reason": _("Please provide a moderation reason (at least 3 characters).")})

    action_map = {
        ReviewStatus.PUBLISHED: ReviewAuditAction.RESTORED,
        ReviewStatus.HIDDEN: ReviewAuditAction.HIDDEN,
        ReviewStatus.FLAGGED: ReviewAuditAction.FLAGGED,
        ReviewStatus.REMOVED: ReviewAuditAction.REMOVED,
    }

    with transaction.atomic():
        locked = PatientReview.objects.select_for_update().get(id=review.id)
        prev_status = locked.status
        locked.status = target_status
        locked.moderation_reason = clean_reason
        locked.moderated_by = admin_user
        locked.moderated_at = timezone.now()
        locked.save(update_fields=["status", "moderation_reason", "moderated_by", "moderated_at", "updated_at"])

        _record_review_audit(
            review=locked,
            action=action_map[target_status],
            actor=admin_user,
            previous_status=prev_status,
            new_status=target_status,
            metadata={"moderation_reason": clean_reason},
            request=request,
        )

        review_id = locked.id
        if prev_status != target_status:
            transaction.on_commit(
                lambda: _dispatch_review_notification(
                    "review_moderated",
                    review_id,
                    new_status=target_status,
                    reason=clean_reason,
                )
            )

    return locked


def resolve_review_report(
    admin_user: User,
    report: ReviewReport,
    new_report_status: str,
    moderation_note: str = "",
    review_action: Optional[str] = None,
    request=None,
) -> ReviewReport:
    """
    Resolves a pending review report and optionally applies a moderation action to the review.
    """
    if not admin_user or admin_user.role != UserRole.SUPER_ADMIN:
        raise PermissionDenied(_("Only platform Super Administrators can resolve review reports."))

    if new_report_status not in (
        ReviewReportStatus.REVIEWED,
        ReviewReportStatus.DISMISSED,
        ReviewReportStatus.ACTION_TAKEN,
    ):
        raise ValidationError({"status": _("Report must be resolved as REVIEWED, DISMISSED, or ACTION_TAKEN.")})

    clean_note = sanitize_user_text(moderation_note, max_length=1000)

    with transaction.atomic():
        locked_report = ReviewReport.objects.select_for_update().select_related("review").get(id=report.id)
        locked_report.status = new_report_status
        locked_report.reviewed_by = admin_user
        locked_report.moderation_note = clean_note
        locked_report.resolved_at = timezone.now()
        locked_report.save(update_fields=["status", "reviewed_by", "moderation_note", "resolved_at"])

        _record_review_audit(
            review=locked_report.review,
            action=ReviewAuditAction.REPORT_RESOLVED,
            actor=admin_user,
            previous_status=locked_report.review.status,
            new_status=locked_report.review.status,
            metadata={
                "report_id": str(locked_report.id),
                "report_status": new_report_status,
                "moderation_note": clean_note,
            },
            request=request,
        )

        if review_action and review_action in ReviewStatus.values:
            moderate_review(
                admin_user=admin_user,
                review=locked_report.review,
                target_status=review_action,
                moderation_reason=clean_note or f"Action taken from report ({locked_report.get_reason_display()})",
                request=request,
            )

    return locked_report


# ==============================================================================
# Aggregate Rating Calculation Services (Strictly PUBLISHED Reviews Only)
# ==============================================================================

def compute_rating_summary(base_queryset) -> Dict[str, Any]:
    """
    Computes aggregate star ratings and distribution using a single database aggregation query.
    Strictly filters to PUBLISHED reviews only so hidden, flagged, and removed reviews never count.
    """
    published_qs = base_queryset.filter(status=ReviewStatus.PUBLISHED)
    agg = published_qs.aggregate(
        total_reviews=Count("id"),
        average_rating=Avg("overall_rating"),
        avg_communication=Avg("communication_rating"),
        avg_punctuality=Avg("punctuality_rating"),
        avg_service=Avg("service_rating"),
        stars_5=Count("id", filter=Q(overall_rating=5)),
        stars_4=Count("id", filter=Q(overall_rating=4)),
        stars_3=Count("id", filter=Q(overall_rating=3)),
        stars_2=Count("id", filter=Q(overall_rating=2)),
        stars_1=Count("id", filter=Q(overall_rating=1)),
    )

    total = agg["total_reviews"] or 0
    avg_overall = round(float(agg["average_rating"]), 2) if agg["average_rating"] is not None else 0.0

    star_counts = {
        "5": agg["stars_5"] or 0,
        "4": agg["stars_4"] or 0,
        "3": agg["stars_3"] or 0,
        "2": agg["stars_2"] or 0,
        "1": agg["stars_1"] or 0,
    }

    distribution = []
    for star in (5, 4, 3, 2, 1):
        count = star_counts[str(star)]
        pct = round((count / total) * 100, 1) if total > 0 else 0.0
        distribution.append({"stars": star, "count": count, "percentage": pct})

    return {
        "average_rating": avg_overall,
        "total_reviews": total,
        "dimension_averages": {
            "communication": round(float(agg["avg_communication"]), 2) if agg["avg_communication"] is not None else None,
            "punctuality": round(float(agg["avg_punctuality"]), 2) if agg["avg_punctuality"] is not None else None,
            "service": round(float(agg["avg_service"]), 2) if agg["avg_service"] is not None else None,
        },
        "star_counts": star_counts,
        "rating_distribution": distribution,
    }


def get_doctor_rating_summary(doctor_id: Any) -> Dict[str, Any]:
    """Computes public rating summary across all verified appointments for a doctor."""
    qs = PatientReview.objects.filter(doctor_id=doctor_id, status=ReviewStatus.PUBLISHED)
    summary = compute_rating_summary(qs)
    summary["scope"] = "DOCTOR"
    summary["doctor_id"] = str(doctor_id)
    return summary


def get_branch_rating_summary(clinic_id: Any) -> Dict[str, Any]:
    """Computes public rating summary strictly for a specific physical Clinic branch."""
    qs = PatientReview.objects.filter(clinic_id=clinic_id, status=ReviewStatus.PUBLISHED)
    summary = compute_rating_summary(qs)
    summary["scope"] = "BRANCH"
    summary["branch_id"] = str(clinic_id)
    return summary


def get_organization_rating_summary(organization_id: Any) -> Dict[str, Any]:
    """
    Computes organization-wide clinic rating across all branches belonging to the organization.
    Each PatientReview is tied to exactly one branch Clinic, avoiding double-counting.
    """
    qs = PatientReview.objects.filter(
        Q(clinic__organization_id=organization_id) | Q(organization_id=organization_id),
        status=ReviewStatus.PUBLISHED,
    ).distinct()
    summary = compute_rating_summary(qs)
    summary["scope"] = "ORGANIZATION"
    summary["organization_id"] = str(organization_id)
    return summary


def get_clinic_or_organization_rating_payload(identifier: Any) -> Dict[str, Any]:
    """
    Resolves whether identifier refers to a Clinic branch or a ClinicOrganization.
    Always distinguishes branch-level rating from organization-level rating.
    """
    clinic = Clinic.objects.select_related("organization").filter(id=identifier).first()
    if clinic:
        branch_summary = get_branch_rating_summary(clinic.id)
        branch_summary["clinic_name"] = clinic.name
        branch_summary["branch_code"] = clinic.branch_code
        if clinic.organization_id and clinic.organization:
            branch_summary["organization"] = {
                "id": str(clinic.organization_id),
                "name": clinic.organization.name,
                **get_organization_rating_summary(clinic.organization_id),
            }
        else:
            branch_summary["organization"] = None
        return branch_summary

    org = ClinicOrganization.objects.filter(id=identifier).first()
    if org:
        org_summary = get_organization_rating_summary(org.id)
        org_summary["organization_name"] = org.name
        # Branch breakdown using single grouped DB query
        branch_stats = (
            PatientReview.objects.filter(
                Q(clinic__organization_id=org.id) | Q(organization_id=org.id),
                status=ReviewStatus.PUBLISHED,
            )
            .values("clinic_id", "clinic__name", "clinic__branch_code")
            .annotate(
                average_rating=Avg("overall_rating"),
                total_reviews=Count("id"),
            )
            .order_by("clinic__name")
        )
        org_summary["branches"] = [
            {
                "branch_id": str(row["clinic_id"]),
                "branch_name": row["clinic__name"],
                "branch_code": row["clinic__branch_code"],
                "average_rating": round(float(row["average_rating"]), 2) if row["average_rating"] is not None else 0.0,
                "total_reviews": row["total_reviews"],
            }
            for row in branch_stats
        ]
        return org_summary

    raise NotFound(_("Clinic or organization not found."))
