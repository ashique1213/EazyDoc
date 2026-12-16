from rest_framework import serializers
from django.utils.translation import gettext_lazy as _

from apps.schedules.models import (
    DoctorTimeOffRequest,
    TimeOffLeaveType,
    UnavailabilityReason,
)


class DoctorLeaveClinicSerializer(serializers.Serializer):
    """Optional reason when a doctor voluntarily leaves a clinic association."""
    reason = serializers.CharField(required=False, allow_blank=True, max_length=500, default="")


class DoctorTimeOffCreateSerializer(serializers.Serializer):
    """Validates a doctor's clinic-scoped time-off / unavailability request."""
    clinic_id = serializers.UUIDField(required=True)
    leave_type = serializers.ChoiceField(
        choices=TimeOffLeaveType.choices,
        default=TimeOffLeaveType.FULL_DAY,
    )
    start_datetime = serializers.DateTimeField(required=True)
    end_datetime = serializers.DateTimeField(required=True)
    reason = serializers.ChoiceField(
        choices=UnavailabilityReason.choices,
        default=UnavailabilityReason.PERSONAL,
    )
    notes = serializers.CharField(required=False, allow_blank=True, max_length=1000, default="")

    def validate(self, attrs):
        if attrs["end_datetime"] <= attrs["start_datetime"]:
            raise serializers.ValidationError({"end_datetime": _("End datetime must be strictly after start datetime.")})
        return attrs


class DoctorTimeOffRequestSerializer(serializers.ModelSerializer):
    """Read serializer for DoctorTimeOffRequest entries."""
    clinic_name = serializers.CharField(source="clinic.name", read_only=True)
    branch_code = serializers.CharField(source="clinic.branch_code", read_only=True)
    clinic_timezone = serializers.CharField(source="clinic.timezone", read_only=True)
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    leave_type_display = serializers.CharField(source="get_leave_type_display", read_only=True)
    reason_display = serializers.CharField(source="get_reason_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    reviewed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = DoctorTimeOffRequest
        fields = [
            "id",
            "doctor_id",
            "doctor_name",
            "clinic_id",
            "clinic_name",
            "branch_code",
            "clinic_timezone",
            "doctor_clinic_id",
            "leave_type",
            "leave_type_display",
            "start_datetime",
            "end_datetime",
            "reason",
            "reason_display",
            "notes",
            "status",
            "status_display",
            "reviewed_by_name",
            "reviewed_at",
            "review_notes",
            "unavailability_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_reviewed_by_name(self, obj) -> str | None:
        if not obj.reviewed_by:
            return None
        full = f"{obj.reviewed_by.first_name} {obj.reviewed_by.last_name}".strip()
        return full or obj.reviewed_by.email


class ClinicTimeOffReviewSerializer(serializers.Serializer):
    """Payload for clinic owner / staff approving or declining a time-off request."""
    review_notes = serializers.CharField(required=False, allow_blank=True, max_length=1000, default="")


class DoctorAppointmentActionSerializer(serializers.Serializer):
    """Optional clinical-ops audit note for confirming an appointment."""
    reason = serializers.CharField(required=False, allow_blank=True, max_length=500, default="")
