from decimal import Decimal
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.accounts.models import User, UserStatus
from apps.appointments.models import Appointment, AppointmentStatus
from apps.appointments.services import (
    check_patient_cancellation_eligibility,
    check_patient_rescheduling_eligibility,
    get_appointment_cancellation_cutoff,
)
from apps.clinics.models import ClinicStatus, DoctorClinicStatus
from apps.doctors.models import Doctor, DoctorVerificationStatus
from apps.doctors.validators import validate_doctor_photo
from apps.payments.models import PaymentStatus
from .models import (
    AccountDeletionRequest,
    GenderChoices,
    PatientFavoriteDoctor,
    PatientProfile,
    ReviewDisplayPreference,
)
from .services import get_refund_status_summary


class PatientDoctorCardSerializer(serializers.ModelSerializer):
    """Public-safe doctor summary attached to patient appointments & dashboard."""
    class Meta:
        model = Doctor
        fields = [
            "id",
            "full_name",
            "specialization",
            "qualifications",
            "profile_photo",
            "years_of_experience",
        ]
        read_only_fields = fields


class PatientClinicBranchSerializer(serializers.Serializer):
    """Safe clinic & branch address summary without internal tenant/owner/commission secrets."""
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    slug = serializers.CharField(read_only=True)
    branch_code = serializers.CharField(read_only=True)
    organization_name = serializers.SerializerMethodField()
    address_line_1 = serializers.CharField(read_only=True)
    address_line_2 = serializers.CharField(read_only=True, allow_null=True)
    city = serializers.CharField(read_only=True)
    state = serializers.CharField(read_only=True)
    pincode = serializers.CharField(read_only=True)
    country = serializers.CharField(read_only=True)
    phone = serializers.CharField(read_only=True)
    timezone = serializers.CharField(read_only=True)

    def get_organization_name(self, obj) -> Optional[str]:
        return obj.organization.name if obj.organization_id and obj.organization else None


class PatientAppointmentSerializer(serializers.ModelSerializer):
    """
    Comprehensive patient self-service representation of an appointment.
    Includes clinic-timezone local date/time formatting, cutoff explanations,
    verified payment/refund details, receipt availability, and patient review flags.
    """
    doctor = PatientDoctorCardSerializer(read_only=True)
    clinic = PatientClinicBranchSerializer(read_only=True)
    consultation_type = serializers.SerializerMethodField()
    duration_minutes = serializers.IntegerField(read_only=True)
    local_date = serializers.SerializerMethodField()
    local_start_time = serializers.SerializerMethodField()
    local_end_time = serializers.SerializerMethodField()
    cancellation_cutoff = serializers.SerializerMethodField()
    is_cancellable = serializers.SerializerMethodField()
    cancellation_ineligible_reason = serializers.SerializerMethodField()
    is_reschedulable = serializers.SerializerMethodField()
    reschedule_ineligible_reason = serializers.SerializerMethodField()
    payment_method = serializers.SerializerMethodField()
    refund_status = serializers.SerializerMethodField()
    refund_message = serializers.SerializerMethodField()
    receipt_available = serializers.SerializerMethodField()
    has_review = serializers.SerializerMethodField()
    review_id = serializers.SerializerMethodField()
    can_review = serializers.SerializerMethodField()
    review_editable = serializers.SerializerMethodField()

    class Meta:
        model = Appointment
        fields = [
            "id",
            "booking_reference",
            "consultation_type",
            "status",
            "payment_status",
            "payment_method",
            "refund_status",
            "refund_message",
            "receipt_available",
            "start_at",
            "end_at",
            "local_date",
            "local_start_time",
            "local_end_time",
            "duration_minutes",
            "consultation_fee",
            "currency",
            "patient_note",
            "cancellation_reason",
            "cancelled_at",
            "reschedule_required",
            "cancellation_cutoff",
            "is_cancellable",
            "cancellation_ineligible_reason",
            "is_reschedulable",
            "reschedule_ineligible_reason",
            "has_review",
            "review_id",
            "can_review",
            "review_editable",
            "doctor",
            "clinic",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def _get_clinic_tz(self, obj: Appointment) -> ZoneInfo:
        tz_name = getattr(obj.clinic, "timezone", None) or "Asia/Kolkata"
        try:
            return ZoneInfo(tz_name)
        except Exception:
            return ZoneInfo("Asia/Kolkata")

    def _get_latest_payment(self, obj: Appointment):
        payments = list(obj.payments.all()) if hasattr(obj, "payments") else []
        if not payments:
            return None
        verified = [
            p
            for p in payments
            if p.status in (PaymentStatus.PAID, PaymentStatus.REFUNDED, PaymentStatus.PARTIALLY_REFUNDED)
        ]
        target = verified or payments
        target.sort(key=lambda p: p.created_at, reverse=True)
        return target[0]

    def get_consultation_type(self, obj: Appointment) -> str:
        return "In-Clinic Consultation"

    def get_local_date(self, obj: Appointment) -> str:
        return obj.start_at.astimezone(self._get_clinic_tz(obj)).strftime("%Y-%m-%d")

    def get_local_start_time(self, obj: Appointment) -> str:
        return obj.start_at.astimezone(self._get_clinic_tz(obj)).strftime("%I:%M %p")

    def get_local_end_time(self, obj: Appointment) -> str:
        return obj.end_at.astimezone(self._get_clinic_tz(obj)).strftime("%I:%M %p")

    def get_cancellation_cutoff(self, obj: Appointment) -> Optional[str]:
        try:
            return get_appointment_cancellation_cutoff(obj).isoformat()
        except Exception:
            return None

    def get_is_cancellable(self, obj: Appointment) -> bool:
        try:
            eligible, _, _ = check_patient_cancellation_eligibility(obj)
            return eligible
        except Exception:
            return False

    def get_cancellation_ineligible_reason(self, obj: Appointment) -> str:
        try:
            eligible, msg, _ = check_patient_cancellation_eligibility(obj)
            return "" if eligible else (msg or "")
        except Exception as exc:
            return str(getattr(exc, "detail", exc))

    def get_is_reschedulable(self, obj: Appointment) -> bool:
        try:
            eligible, _, _ = check_patient_rescheduling_eligibility(obj)
            return eligible
        except Exception:
            return False

    def get_reschedule_ineligible_reason(self, obj: Appointment) -> str:
        try:
            eligible, msg, _ = check_patient_rescheduling_eligibility(obj)
            return "" if eligible else (msg or "")
        except Exception as exc:
            return str(getattr(exc, "detail", exc))

    def get_payment_method(self, obj: Appointment) -> Optional[str]:
        payment = self._get_latest_payment(obj)
        if not payment:
            return None
        method = (payment.metadata or {}).get("method") or payment.gateway_name
        return str(method).upper() if method else None

    def get_refund_status(self, obj: Appointment) -> str:
        payment = self._get_latest_payment(obj)
        return get_refund_status_summary(obj, payment)["refund_status"]

    def get_refund_message(self, obj: Appointment) -> str:
        payment = self._get_latest_payment(obj)
        return get_refund_status_summary(obj, payment)["refund_message"]

    def get_receipt_available(self, obj: Appointment) -> bool:
        payment = self._get_latest_payment(obj)
        return bool(
            payment
            and payment.status in (PaymentStatus.PAID, PaymentStatus.REFUNDED, PaymentStatus.PARTIALLY_REFUNDED)
        )

    def _get_review(self, obj: Appointment):
        try:
            return obj.review
        except Exception:
            return None

    def get_has_review(self, obj: Appointment) -> bool:
        return self._get_review(obj) is not None

    def get_review_id(self, obj: Appointment) -> Optional[str]:
        rev = self._get_review(obj)
        return str(rev.id) if rev else None

    def get_can_review(self, obj: Appointment) -> bool:
        return obj.status == AppointmentStatus.COMPLETED and self._get_review(obj) is None

    def get_review_editable(self, obj: Appointment) -> bool:
        rev = self._get_review(obj)
        return bool(rev and rev.is_editable_by_patient)


class PatientFavoriteDoctorSerializer(serializers.ModelSerializer):
    """
    Representation of a patient's saved doctor.
    Handles doctors who became suspended/unavailable gracefully without leaking inactive clinic slots.
    """
    doctor_id = serializers.UUIDField(source="doctor.id", read_only=True)
    full_name = serializers.CharField(source="doctor.full_name", read_only=True)
    specialization = serializers.CharField(source="doctor.specialization", read_only=True)
    qualifications = serializers.CharField(source="doctor.qualifications", read_only=True)
    years_of_experience = serializers.IntegerField(source="doctor.years_of_experience", read_only=True)
    profile_photo = serializers.ImageField(source="doctor.profile_photo", read_only=True, allow_null=True)
    is_currently_available = serializers.SerializerMethodField()
    availability_notice = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    min_consultation_fee = serializers.SerializerMethodField()
    practice_locations = serializers.SerializerMethodField()

    class Meta:
        model = PatientFavoriteDoctor
        fields = [
            "id",
            "doctor_id",
            "full_name",
            "specialization",
            "qualifications",
            "years_of_experience",
            "profile_photo",
            "is_currently_available",
            "availability_notice",
            "average_rating",
            "review_count",
            "min_consultation_fee",
            "practice_locations",
            "created_at",
        ]
        read_only_fields = fields

    def _active_locations(self, obj: PatientFavoriteDoctor):
        if not self.get_is_currently_available(obj):
            return []
        return [
            assoc
            for assoc in obj.doctor.clinic_associations.all()
            if assoc.status == DoctorClinicStatus.ACTIVE and assoc.clinic.status == ClinicStatus.APPROVED
        ]

    def get_is_currently_available(self, obj: PatientFavoriteDoctor) -> bool:
        doc = obj.doctor
        if (
            doc.verification_status != DoctorVerificationStatus.VERIFIED
            or not doc.is_verified
            or not doc.user.is_active
            or doc.user.status != UserStatus.ACTIVE
        ):
            return False
        active_clinics = [
            assoc
            for assoc in doc.clinic_associations.all()
            if assoc.status == DoctorClinicStatus.ACTIVE and assoc.clinic.status == ClinicStatus.APPROVED
        ]
        return len(active_clinics) > 0

    def get_availability_notice(self, obj: PatientFavoriteDoctor) -> str:
        if self.get_is_currently_available(obj):
            return ""
        return "This doctor is currently unavailable or suspended from public booking."

    def get_average_rating(self, obj: PatientFavoriteDoctor) -> float:
        val = getattr(obj.doctor, "average_rating", None)
        return round(float(val), 2) if val is not None else 0.0

    def get_review_count(self, obj: PatientFavoriteDoctor) -> int:
        return int(getattr(obj.doctor, "review_count", 0) or 0)

    def get_min_consultation_fee(self, obj: PatientFavoriteDoctor) -> Optional[str]:
        locs = self._active_locations(obj)
        fees = [l.consultation_fee for l in locs if l.consultation_fee is not None]
        return str(min(fees)) if fees else None

    def get_practice_locations(self, obj: PatientFavoriteDoctor) -> list:
        locs = self._active_locations(obj)
        return [
            {
                "clinic_id": str(l.clinic_id),
                "clinic_name": l.clinic.name,
                "city": l.clinic.city,
                "consultation_fee": str(l.consultation_fee),
            }
            for l in locs
        ]


class PatientProfileSerializer(serializers.ModelSerializer):
    """Combined read serializer for Patient User identity and PatientProfile attributes."""
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True, allow_null=True)
    is_email_verified = serializers.BooleanField(source="user.is_verified", read_only=True)
    role = serializers.CharField(source="user.role", read_only=True)
    profile_image = serializers.ImageField(read_only=True, allow_null=True)

    class Meta:
        model = PatientProfile
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone",
            "role",
            "is_email_verified",
            "phone_verified",
            "phone_verified_at",
            "profile_image",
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
            "updated_at",
        ]
        read_only_fields = fields


class PatientProfileUpdateSerializer(serializers.Serializer):
    """Validates writable patient profile & account attributes, forbidding role/permission tampering."""
    first_name = serializers.CharField(max_length=100, required=False, allow_blank=False)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=False)
    email = serializers.EmailField(max_length=255, required=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(choices=GenderChoices.choices, required=False, allow_blank=True)
    address_line_1 = serializers.CharField(max_length=255, required=False, allow_blank=True)
    address_line_2 = serializers.CharField(max_length=255, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    state = serializers.CharField(max_length=100, required=False, allow_blank=True)
    postal_code = serializers.CharField(max_length=20, required=False, allow_blank=True)
    emergency_contact_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    emergency_contact_phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    emergency_contact_relation = serializers.CharField(max_length=80, required=False, allow_blank=True)

    def validate_first_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError(_("First name cannot be blank."))
        return cleaned

    def validate_last_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError(_("Last name cannot be blank."))
        return cleaned

    def validate_phone(self, value):
        from config.validators import validate_optional_phone
        return validate_optional_phone(value)

    def validate_emergency_contact_phone(self, value):
        from config.validators import validate_optional_phone
        return validate_optional_phone(value)

    def validate_postal_code(self, value):
        from config.validators import validate_optional_postal_code
        return validate_optional_postal_code(value)

    def validate_date_of_birth(self, value):
        if value and value > timezone.now().date():
            raise serializers.ValidationError(_("Date of birth cannot be in the future."))
        return value

    def validate(self, attrs):
        forbidden_keys = {"role", "status", "is_verified", "is_staff", "is_superuser", "is_active"}
        raw_input = getattr(self, "initial_data", {}) or {}
        tampered = forbidden_keys.intersection(set(raw_input.keys()))
        if tampered:
            raise serializers.ValidationError(
                {"detail": f"Unauthorized modification attempted on protected fields: {', '.join(sorted(tampered))}."}
            )
        return attrs


class PatientProfileImageSerializer(serializers.Serializer):
    """Validates profile photo upload size, extension, MIME type, and Pillow integrity."""
    profile_image = serializers.ImageField(required=True)

    def validate_profile_image(self, value):
        validate_doctor_photo(value)
        return value


class PatientSettingsUpdateSerializer(serializers.Serializer):
    """Validates notification preference updates + privacy settings updates."""
    email_enabled = serializers.BooleanField(required=False)
    in_app_enabled = serializers.BooleanField(required=False)
    appointment_reminders_enabled = serializers.BooleanField(required=False)
    appointment_updates_enabled = serializers.BooleanField(required=False)
    payment_updates_enabled = serializers.BooleanField(required=False)
    clinic_announcements_enabled = serializers.BooleanField(required=False)
    review_responses_enabled = serializers.BooleanField(required=False)
    review_display_preference = serializers.ChoiceField(
        choices=ReviewDisplayPreference.choices,
        required=False,
    )
    default_anonymous_reviews = serializers.BooleanField(required=False)


class ChangePasswordSerializer(serializers.Serializer):
    """Validates patient password rotation."""
    current_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True, min_length=8)


class AccountDeletionCreateSerializer(serializers.Serializer):
    """Validates identity-confirmed account deletion/deactivation request."""
    password = serializers.CharField(required=True, write_only=True)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=1000, default="")
    confirm_deletion = serializers.BooleanField(required=True)
    deactivate_immediately = serializers.BooleanField(required=False, default=False)

    def validate_confirm_deletion(self, value: bool) -> bool:
        if not value:
            raise serializers.ValidationError("You must explicitly confirm the account deletion request.")
        return value


class AccountDeletionRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountDeletionRequest
        fields = [
            "id",
            "status",
            "reason",
            "identity_confirmed",
            "retention_acknowledged",
            "requested_at",
            "reviewed_at",
        ]
        read_only_fields = fields
