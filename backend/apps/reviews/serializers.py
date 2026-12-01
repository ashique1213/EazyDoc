from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from apps.clinics.models import Clinic
from apps.doctors.models import Doctor
from .models import (
    PatientReview,
    ReviewAuditLog,
    ReviewReport,
    ReviewReportReason,
    ReviewReportStatus,
    ReviewResponse,
    ReviewStatus,
)
from .services import get_public_author_display


class ReviewResponseSerializer(serializers.ModelSerializer):
    """Official response shown publicly or internally without exposing private responder emails."""
    responder_display_name = serializers.SerializerMethodField()

    class Meta:
        model = ReviewResponse
        fields = [
            "id",
            "responder_display_name",
            "responder_role",
            "response_text",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_responder_display_name(self, obj: ReviewResponse) -> str:
        review = obj.review
        if obj.responder_role == "DOCTOR":
            return f"Dr. {review.doctor.full_name}"
        if obj.responder_role == "CLINIC_OWNER":
            return review.clinic.name
        return "Clinic Administration"


class PublicReviewSerializer(serializers.ModelSerializer):
    """
    Privacy-safe public review representation.
    Strictly omits patient email, phone, user ID, appointment ID, and booking reference.
    """
    author_display_name = serializers.SerializerMethodField()
    doctor_id = serializers.UUIDField(read_only=True)
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    doctor_specialization = serializers.CharField(source="doctor.specialization", read_only=True)
    clinic_id = serializers.UUIDField(read_only=True)
    branch_id = serializers.UUIDField(source="clinic_id", read_only=True)
    clinic_name = serializers.CharField(source="clinic.name", read_only=True)
    branch_name = serializers.CharField(source="clinic.name", read_only=True)
    branch_code = serializers.CharField(source="clinic.branch_code", read_only=True)
    organization_id = serializers.UUIDField(read_only=True, allow_null=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True, allow_null=True)
    response = ReviewResponseSerializer(read_only=True)

    class Meta:
        model = PatientReview
        fields = [
            "id",
            "author_display_name",
            "is_anonymous",
            "is_verified_booking",
            "overall_rating",
            "communication_rating",
            "punctuality_rating",
            "service_rating",
            "review_title",
            "review_text",
            "doctor_id",
            "doctor_name",
            "doctor_specialization",
            "clinic_id",
            "branch_id",
            "clinic_name",
            "branch_name",
            "branch_code",
            "organization_id",
            "organization_name",
            "response",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_author_display_name(self, obj: PatientReview) -> str:
        return get_public_author_display(obj.patient, is_anonymous=obj.is_anonymous)


class PatientReviewDetailSerializer(PublicReviewSerializer):
    """
    Authenticated review representation for the authoring patient, reviewed doctor,
    or owning clinic/admin. Exposes status, editability, and appointment context
    while still protecting private patient contact details from doctors/clinics.
    """
    appointment_id = serializers.UUIDField(read_only=True)
    appointment_date = serializers.DateTimeField(source="appointment.start_at", read_only=True)
    is_editable = serializers.BooleanField(source="is_editable_by_patient", read_only=True)
    moderation_reason = serializers.SerializerMethodField()

    class Meta(PublicReviewSerializer.Meta):
        fields = [
            *PublicReviewSerializer.Meta.fields,
            "appointment_id",
            "appointment_date",
            "status",
            "is_editable",
            "edit_window_expires_at",
            "moderation_reason",
        ]
        read_only_fields = fields

    def get_moderation_reason(self, obj: PatientReview) -> str:
        request = self.context.get("request")
        user = getattr(request, "user", None) if request else None
        if not user or not user.is_authenticated:
            return ""
        if user.role == "SUPER_ADMIN" or obj.patient_id == user.id:
            return obj.moderation_reason or ""
        return ""


class ReviewCreateSerializer(serializers.Serializer):
    """Validates incoming payload for creating a verified review."""
    appointment_id = serializers.UUIDField(required=True)
    overall_rating = serializers.IntegerField(min_value=1, max_value=5, required=True)
    communication_rating = serializers.IntegerField(min_value=1, max_value=5, required=False, allow_null=True)
    punctuality_rating = serializers.IntegerField(min_value=1, max_value=5, required=False, allow_null=True)
    service_rating = serializers.IntegerField(min_value=1, max_value=5, required=False, allow_null=True)
    review_title = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    review_text = serializers.CharField(min_length=10, max_length=2000, required=True)
    is_anonymous = serializers.BooleanField(required=False, default=False)


class ReviewUpdateSerializer(serializers.Serializer):
    """Validates payload for editing an eligible review."""
    overall_rating = serializers.IntegerField(min_value=1, max_value=5, required=False)
    communication_rating = serializers.IntegerField(min_value=1, max_value=5, required=False, allow_null=True)
    punctuality_rating = serializers.IntegerField(min_value=1, max_value=5, required=False, allow_null=True)
    service_rating = serializers.IntegerField(min_value=1, max_value=5, required=False, allow_null=True)
    review_title = serializers.CharField(max_length=150, required=False, allow_blank=True)
    review_text = serializers.CharField(min_length=10, max_length=2000, required=False)
    is_anonymous = serializers.BooleanField(required=False)
    moderation_reason = serializers.CharField(max_length=500, required=False, allow_blank=True)


class ReviewResponseInputSerializer(serializers.Serializer):
    """Validates official response creation or edit payload."""
    response_text = serializers.CharField(min_length=5, max_length=1500, required=True)


class ReviewReportCreateSerializer(serializers.Serializer):
    """Validates abuse/moderation report creation."""
    reason = serializers.ChoiceField(choices=ReviewReportReason.choices, required=True)
    description = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


class ReviewReportSerializer(serializers.ModelSerializer):
    """Representation of a review report for clinic owners (scoped) and Super Admin."""
    reporter_display = serializers.SerializerMethodField()
    review_snippet = serializers.CharField(source="review.review_text", read_only=True)
    review_status = serializers.CharField(source="review.status", read_only=True)
    review_overall_rating = serializers.IntegerField(source="review.overall_rating", read_only=True)
    doctor_name = serializers.CharField(source="review.doctor.full_name", read_only=True)
    clinic_id = serializers.UUIDField(source="review.clinic_id", read_only=True)
    clinic_name = serializers.CharField(source="review.clinic.name", read_only=True)

    class Meta:
        model = ReviewReport
        fields = [
            "id",
            "review_id",
            "review_snippet",
            "review_status",
            "review_overall_rating",
            "doctor_name",
            "clinic_id",
            "clinic_name",
            "reporter_display",
            "reason",
            "description",
            "status",
            "moderation_note",
            "created_at",
            "resolved_at",
        ]
        read_only_fields = fields

    def get_reporter_display(self, obj: ReviewReport) -> str:
        request = self.context.get("request")
        user = getattr(request, "user", None) if request else None
        if user and user.is_authenticated and user.role == "SUPER_ADMIN":
            return f"{obj.reported_by.get_full_name()} ({obj.reported_by.role})"
        return obj.reported_by.role


class ReviewModerationSerializer(serializers.Serializer):
    """Validates Super Admin moderation request."""
    status = serializers.ChoiceField(choices=ReviewStatus.choices, required=True)
    moderation_reason = serializers.CharField(min_length=3, max_length=1000, required=True)


class ReviewReportResolveSerializer(serializers.Serializer):
    """Validates Super Admin report resolution payload."""
    status = serializers.ChoiceField(
        choices=[
            ReviewReportStatus.REVIEWED,
            ReviewReportStatus.DISMISSED,
            ReviewReportStatus.ACTION_TAKEN,
        ],
        required=True,
    )
    moderation_note = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")
    review_action = serializers.ChoiceField(
        choices=ReviewStatus.choices,
        required=False,
        allow_null=True,
    )


class ReviewAuditLogSerializer(serializers.ModelSerializer):
    """Audit trail entry serializer for Super Admin inspection."""
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = ReviewAuditLog
        fields = [
            "id",
            "review_id",
            "actor_name",
            "actor_role",
            "action",
            "previous_status",
            "new_status",
            "metadata",
            "created_at",
        ]
        read_only_fields = fields

    def get_actor_name(self, obj: ReviewAuditLog) -> str:
        if not obj.actor:
            return "System"
        return obj.actor.get_full_name()


class AdminReviewSerializer(PatientReviewDetailSerializer):
    """Extended review representation strictly for Super Admin moderation table."""
    pending_reports_count = serializers.IntegerField(read_only=True, default=0)
    total_reports_count = serializers.IntegerField(read_only=True, default=0)
    patient_email = serializers.EmailField(source="patient.email", read_only=True)
    moderated_by_email = serializers.EmailField(source="moderated_by.email", read_only=True, allow_null=True)
    reports = ReviewReportSerializer(many=True, read_only=True)

    class Meta(PatientReviewDetailSerializer.Meta):
        fields = [
            *PatientReviewDetailSerializer.Meta.fields,
            "patient_email",
            "moderated_by_email",
            "moderated_at",
            "pending_reports_count",
            "total_reports_count",
            "reports",
        ]
        read_only_fields = fields
