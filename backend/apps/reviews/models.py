import uuid
from datetime import timedelta
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class ReviewStatus(models.TextChoices):
    """Moderation and visibility lifecycle statuses for patient reviews."""
    PUBLISHED = "PUBLISHED", _("Published")
    HIDDEN = "HIDDEN", _("Hidden")
    FLAGGED = "FLAGGED", _("Flagged")
    REMOVED = "REMOVED", _("Removed")


class ReviewReportReason(models.TextChoices):
    """Standardized reasons for flagging or reporting a patient review."""
    SPAM = "SPAM", _("Spam")
    ABUSIVE_LANGUAGE = "ABUSIVE_LANGUAGE", _("Abusive language")
    FAKE_REVIEW = "FAKE_REVIEW", _("Fake review")
    PERSONAL_INFO = "PERSONAL_INFO", _("Personal information")
    IRRELEVANT = "IRRELEVANT", _("Irrelevant content")
    OTHER = "OTHER", _("Other")


class ReviewReportStatus(models.TextChoices):
    """Resolution lifecycle for review reports."""
    PENDING = "PENDING", _("Pending Review")
    REVIEWED = "REVIEWED", _("Reviewed")
    DISMISSED = "DISMISSED", _("Dismissed")
    ACTION_TAKEN = "ACTION_TAKEN", _("Action Taken")


class ReviewAuditAction(models.TextChoices):
    """Audit event types for patient reviews, responses, and moderation."""
    CREATED = "CREATED", _("Review Created")
    EDITED = "EDITED", _("Review Edited")
    ADMIN_EDITED = "ADMIN_EDITED", _("Administrative Edit")
    HIDDEN = "HIDDEN", _("Review Hidden")
    RESTORED = "RESTORED", _("Review Restored")
    REMOVED = "REMOVED", _("Review Removed")
    FLAGGED = "FLAGGED", _("Review Flagged")
    REPORTED = "REPORTED", _("Review Reported")
    REPORT_RESOLVED = "REPORT_RESOLVED", _("Report Resolved")
    RESPONSE_CREATED = "RESPONSE_CREATED", _("Response Created")
    RESPONSE_EDITED = "RESPONSE_EDITED", _("Response Edited")


def default_edit_window_expiry():
    days = getattr(settings, "REVIEW_EDIT_WINDOW_DAYS", 7)
    return timezone.now() + timedelta(days=days)


class PatientReview(models.Model):
    """
    Verified patient review tied strictly 1-to-1 to a COMPLETED appointment.
    Preserves exact historical association to appointment, doctor, physical branch (Clinic),
    and parent organization (ClinicOrganization).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    appointment = models.OneToOneField(
        "appointments.Appointment",
        on_delete=models.PROTECT,
        related_name="review",
        verbose_name=_("appointment"),
    )
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="patient_reviews",
        verbose_name=_("patient"),
        db_index=True,
    )
    doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.PROTECT,
        related_name="reviews",
        verbose_name=_("doctor"),
        db_index=True,
    )
    clinic = models.ForeignKey(
        "clinics.Clinic",
        on_delete=models.PROTECT,
        related_name="reviews",
        verbose_name=_("clinic branch"),
        db_index=True,
        help_text=_("Physical clinic branch where the reviewed consultation took place."),
    )
    organization = models.ForeignKey(
        "clinics.ClinicOrganization",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
        verbose_name=_("parent organization"),
        db_index=True,
        help_text=_("Optional parent healthcare organization for multi-branch aggregation."),
    )

    # Ratings (overall required 1..5; dimensions optional 1..5)
    overall_rating = models.PositiveSmallIntegerField(
        _("overall rating"),
        db_index=True,
        help_text=_("Required overall star rating from 1 to 5."),
    )
    communication_rating = models.PositiveSmallIntegerField(
        _("communication rating"),
        null=True,
        blank=True,
        help_text=_("Optional doctor communication star rating from 1 to 5."),
    )
    punctuality_rating = models.PositiveSmallIntegerField(
        _("punctuality rating"),
        null=True,
        blank=True,
        help_text=_("Optional punctuality & wait-time star rating from 1 to 5."),
    )
    service_rating = models.PositiveSmallIntegerField(
        _("service & care quality rating"),
        null=True,
        blank=True,
        help_text=_("Optional clinic service & staff quality star rating from 1 to 5."),
    )

    review_title = models.CharField(
        _("review title"),
        max_length=150,
        blank=True,
        default="",
    )
    review_text = models.TextField(
        _("review description"),
        max_length=2000,
    )
    is_anonymous = models.BooleanField(
        _("display anonymously"),
        default=False,
        help_text=_("When true, public display uses 'Verified Patient' instead of name initial."),
    )
    status = models.CharField(
        _("moderation status"),
        max_length=20,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PUBLISHED,
        db_index=True,
    )
    is_verified_booking = models.BooleanField(
        _("is verified booking"),
        default=True,
        db_index=True,
    )
    edit_window_expires_at = models.DateTimeField(
        _("edit window expires at"),
        default=default_edit_window_expiry,
        db_index=True,
    )
    moderation_reason = models.TextField(
        _("moderation reason"),
        blank=True,
        default="",
    )
    moderated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="moderated_reviews",
        verbose_name=_("moderated by"),
    )
    moderated_at = models.DateTimeField(
        _("moderated at"),
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        db_table = "reviews_patientreview"
        verbose_name = _("patient review")
        verbose_name_plural = _("patient reviews")
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(overall_rating__gte=1, overall_rating__lte=5),
                name="valid_review_overall_rating",
            ),
            models.CheckConstraint(
                condition=models.Q(communication_rating__isnull=True)
                | models.Q(communication_rating__gte=1, communication_rating__lte=5),
                name="valid_review_communication_rating",
            ),
            models.CheckConstraint(
                condition=models.Q(punctuality_rating__isnull=True)
                | models.Q(punctuality_rating__gte=1, punctuality_rating__lte=5),
                name="valid_review_punctuality_rating",
            ),
            models.CheckConstraint(
                condition=models.Q(service_rating__isnull=True)
                | models.Q(service_rating__gte=1, service_rating__lte=5),
                name="valid_review_service_rating",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=ReviewStatus.values),
                name="valid_patient_review_status",
            ),
        ]
        indexes = [
            models.Index(fields=["doctor", "status", "-created_at"]),
            models.Index(fields=["clinic", "status", "-created_at"]),
            models.Index(fields=["organization", "status", "-created_at"]),
            models.Index(fields=["patient", "-created_at"]),
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["doctor", "overall_rating"]),
            models.Index(fields=["clinic", "overall_rating"]),
        ]

    def __str__(self) -> str:
        return f"Review({self.id}) {self.overall_rating}★ for Dr. {self.doctor.full_name} @ {self.clinic.name} [{self.status}]"

    @property
    def branch(self):
        """Semantic alias referencing the physical clinic branch."""
        return self.clinic

    @property
    def branch_id(self):
        return self.clinic_id

    @property
    def is_editable_by_patient(self) -> bool:
        """True if within edit window and not hidden/removed by moderation."""
        if self.status in (ReviewStatus.HIDDEN, ReviewStatus.REMOVED):
            return False
        return timezone.now() <= self.edit_window_expires_at

    def clean(self):
        super().clean()
        if self.overall_rating is not None and not (1 <= self.overall_rating <= 5):
            raise ValidationError({"overall_rating": _("Overall rating must be between 1 and 5.")})
        for field_name in ("communication_rating", "punctuality_rating", "service_rating"):
            val = getattr(self, field_name)
            if val is not None and not (1 <= val <= 5):
                raise ValidationError({field_name: _("Rating must be between 1 and 5.")})


class ReviewResponse(models.Model):
    """
    Official response from the reviewed Doctor or an authorized Clinic Owner.
    Enforces strictly one active response per review while keeping edits audited.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    review = models.OneToOneField(
        PatientReview,
        on_delete=models.CASCADE,
        related_name="response",
        verbose_name=_("patient review"),
    )
    responder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="review_responses",
        verbose_name=_("responder"),
    )
    responder_role = models.CharField(
        _("responder role"),
        max_length=30,
        blank=True,
        default="",
    )
    response_text = models.TextField(
        _("response text"),
        max_length=1500,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        db_table = "reviews_response"
        verbose_name = _("review response")
        verbose_name_plural = _("review responses")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Response to Review {self.review_id} by {self.responder_role or self.responder_id}"


class ReviewReport(models.Model):
    """
    Abuse / moderation report submitted against a patient review.
    Prevents duplicate reporting by the same user against the same review.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    review = models.ForeignKey(
        PatientReview,
        on_delete=models.CASCADE,
        related_name="reports",
        verbose_name=_("review"),
        db_index=True,
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="review_reports",
        verbose_name=_("reported by"),
        db_index=True,
    )
    reason = models.CharField(
        _("report reason"),
        max_length=40,
        choices=ReviewReportReason.choices,
        db_index=True,
    )
    description = models.TextField(
        _("additional details"),
        blank=True,
        default="",
        max_length=1000,
    )
    status = models.CharField(
        _("report status"),
        max_length=20,
        choices=ReviewReportStatus.choices,
        default=ReviewReportStatus.PENDING,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resolved_review_reports",
        verbose_name=_("reviewed by"),
    )
    moderation_note = models.TextField(
        _("moderation note"),
        blank=True,
        default="",
        max_length=1000,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True, db_index=True)
    resolved_at = models.DateTimeField(_("resolved at"), null=True, blank=True)

    class Meta:
        db_table = "reviews_report"
        verbose_name = _("review report")
        verbose_name_plural = _("review reports")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["review", "reported_by"],
                name="unique_review_report_per_user",
            ),
            models.CheckConstraint(
                condition=models.Q(reason__in=ReviewReportReason.values),
                name="valid_review_report_reason",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=ReviewReportStatus.values),
                name="valid_review_report_status",
            ),
        ]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["review", "status"]),
        ]

    def __str__(self) -> str:
        return f"Report({self.reason} - {self.status}) on Review {self.review_id}"


class ReviewAuditLog(models.Model):
    """
    Append-only audit trail preserving all review lifecycle, editing, response,
    reporting, and Super Admin moderation actions.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    review = models.ForeignKey(
        PatientReview,
        on_delete=models.CASCADE,
        related_name="audit_logs",
        verbose_name=_("review"),
        db_index=True,
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="review_audit_actions",
        verbose_name=_("actor"),
    )
    actor_role = models.CharField(
        _("actor role"),
        max_length=30,
        blank=True,
        default="",
    )
    action = models.CharField(
        _("audit action"),
        max_length=40,
        choices=ReviewAuditAction.choices,
        db_index=True,
    )
    previous_status = models.CharField(
        _("previous status"),
        max_length=20,
        blank=True,
        default="",
    )
    new_status = models.CharField(
        _("new status"),
        max_length=20,
        blank=True,
        default="",
    )
    metadata = models.JSONField(
        _("metadata"),
        default=dict,
        blank=True,
    )
    created_at = models.DateTimeField(_("timestamp"), auto_now_add=True, db_index=True)

    class Meta:
        db_table = "reviews_auditlog"
        verbose_name = _("review audit log")
        verbose_name_plural = _("review audit logs")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["review", "-created_at"]),
            models.Index(fields=["action", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"[{self.created_at}] {self.action} on Review {self.review_id}"
