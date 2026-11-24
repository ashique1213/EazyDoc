import re
from rest_framework import serializers
from apps.accounts.models import User
from apps.clinics.models import (
    Clinic,
    ClinicOrganization,
    ClinicBranding,
    BranchSettings,
    ClinicDomain,
    BranchApprovalAudit,
    DoctorClinic,
    DoctorClinicStatus,
)


class OrganizationOwnerSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "role"]
        read_only_fields = fields


class BranchSummarySerializer(serializers.ModelSerializer):
    active_doctor_count = serializers.SerializerMethodField()

    class Meta:
        model = Clinic
        fields = [
            "id",
            "name",
            "slug",
            "branch_code",
            "is_main_branch",
            "email",
            "phone",
            "city",
            "state",
            "pincode",
            "status",
            "is_verified",
            "active_doctor_count",
            "created_at",
        ]
        read_only_fields = fields

    def get_active_doctor_count(self, obj: Clinic) -> int:
        return obj.doctor_associations.filter(status=DoctorClinicStatus.ACTIVE).count()


class ClinicOrganizationSerializer(serializers.ModelSerializer):
    owner = OrganizationOwnerSummarySerializer(read_only=True)
    branches = BranchSummarySerializer(many=True, read_only=True)
    branch_count = serializers.SerializerMethodField()

    class Meta:
        model = ClinicOrganization
        fields = [
            "id",
            "name",
            "slug",
            "owner",
            "legal_name",
            "business_registration_number",
            "tax_id",
            "phone",
            "email",
            "website",
            "status",
            "branch_count",
            "branches",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "owner", "branch_count", "branches", "created_at", "updated_at"]

    def get_branch_count(self, obj: ClinicOrganization) -> int:
        return obj.branches.count()


class ClinicOrganizationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClinicOrganization
        fields = [
            "name",
            "legal_name",
            "business_registration_number",
            "tax_id",
            "phone",
            "email",
            "website",
        ]

    def validate_name(self, value: str) -> str:
        trimmed = value.strip()
        if len(trimmed) < 2:
            raise serializers.ValidationError("Organization name must be at least 2 characters.")
        return trimmed


class BranchCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    branch_code = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")
    email = serializers.EmailField(max_length=255)
    phone = serializers.CharField(max_length=20)
    address_line_1 = serializers.CharField(max_length=255)
    address_line_2 = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=100)
    state = serializers.CharField(max_length=100)
    pincode = serializers.CharField(max_length=20)
    country = serializers.CharField(max_length=100, default="India")
    description = serializers.CharField(required=False, allow_blank=True, default="")
    timezone = serializers.CharField(max_length=50, default="Asia/Kolkata")


class ClinicBrandingSerializer(serializers.ModelSerializer):
    clinic_id = serializers.UUIDField(source="clinic.id", read_only=True)
    clinic_name = serializers.CharField(source="clinic.name", read_only=True)

    class Meta:
        model = ClinicBranding
        fields = [
            "id",
            "clinic_id",
            "clinic_name",
            "display_name",
            "tagline",
            "description",
            "primary_color",
            "secondary_color",
            "accent_color",
            "logo_url",
            "header_banner_url",
            "website_url",
            "social_links",
            "footer_text",
            "is_custom_branding_enabled",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "clinic_id", "clinic_name", "created_at", "updated_at"]

    def validate_primary_color(self, value: str) -> str:
        if value and not re.match(r"^#[0-9A-Fa-f]{6}$", value):
            raise serializers.ValidationError("Primary color must be a 6-character hex code, e.g. #0284c7")
        return value

    def validate_secondary_color(self, value: str) -> str:
        if value and not re.match(r"^#[0-9A-Fa-f]{6}$", value):
            raise serializers.ValidationError("Secondary color must be a 6-character hex code, e.g. #0f172a")
        return value

    def validate_accent_color(self, value: str) -> str:
        if value and not re.match(r"^#[0-9A-Fa-f]{6}$", value):
            raise serializers.ValidationError("Accent color must be a 6-character hex code, e.g. #06b6d4")
        return value


class BranchSettingsSerializer(serializers.ModelSerializer):
    clinic_id = serializers.UUIDField(source="clinic.id", read_only=True)

    class Meta:
        model = BranchSettings
        fields = [
            "id",
            "clinic_id",
            "booking_lead_time_hours",
            "cancellation_lead_time_hours",
            "allow_patient_cancellation",
            "public_booking_enabled",
            "auto_confirm_appointments",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "clinic_id", "created_at", "updated_at"]


class ClinicDomainSerializer(serializers.ModelSerializer):
    clinic_id = serializers.UUIDField(source="clinic.id", read_only=True)
    clinic_name = serializers.CharField(source="clinic.name", read_only=True)

    class Meta:
        model = ClinicDomain
        fields = [
            "id",
            "clinic_id",
            "clinic_name",
            "domain_name",
            "is_subdomain",
            "verification_token",
            "verification_status",
            "verified_at",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "clinic_id",
            "clinic_name",
            "verification_token",
            "verification_status",
            "verified_at",
            "created_at",
            "updated_at",
        ]


class ClinicDomainCreateSerializer(serializers.Serializer):
    domain_name = serializers.CharField(max_length=255)
    is_subdomain = serializers.BooleanField(default=False)


class BranchApprovalAuditSerializer(serializers.ModelSerializer):
    performed_by_email = serializers.SerializerMethodField()

    class Meta:
        model = BranchApprovalAudit
        fields = [
            "id",
            "action",
            "performed_by_email",
            "notes",
            "created_at",
        ]
        read_only_fields = fields

    def get_performed_by_email(self, obj: BranchApprovalAudit) -> str:
        return obj.performed_by.email if obj.performed_by else "System"
