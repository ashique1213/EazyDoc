from decimal import Decimal
from typing import List, Optional
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.clinics.models import Clinic, DoctorClinic
from apps.doctors.models import Doctor, Specialization


class PublicClinicLocationSerializer(serializers.Serializer):
    """
    Public representation of a clinic location where a doctor actively practices.
    Maintains clean separation of clinic-specific commercial fees and operational parameters.
    """
    doctor_clinic_id = serializers.UUIDField(source="id", read_only=True)
    clinic_id = serializers.UUIDField(source="clinic.id", read_only=True)
    clinic_name = serializers.CharField(source="clinic.name", read_only=True)
    clinic_slug = serializers.CharField(source="clinic.slug", read_only=True)
    address_line_1 = serializers.CharField(source="clinic.address_line_1", read_only=True)
    address_line_2 = serializers.CharField(source="clinic.address_line_2", read_only=True, allow_null=True)
    city = serializers.CharField(source="clinic.city", read_only=True)
    state = serializers.CharField(source="clinic.state", read_only=True)
    pincode = serializers.CharField(source="clinic.pincode", read_only=True)
    country = serializers.CharField(source="clinic.country", read_only=True)
    phone = serializers.CharField(source="clinic.phone", read_only=True)
    email = serializers.EmailField(source="clinic.email", read_only=True)
    logo = serializers.ImageField(source="clinic.logo", read_only=True, allow_null=True)
    timezone = serializers.CharField(source="clinic.timezone", read_only=True)
    consultation_fee = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    follow_up_fee = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    appointment_duration_minutes = serializers.IntegerField(read_only=True)


class PublicDoctorListSerializer(serializers.ModelSerializer):
    """
    Safe public summary serializer for doctor search results.
    Includes verified credentials, experience, and eligible practice locations.
    """
    profile_photo = serializers.ImageField(read_only=True, allow_null=True)
    practice_locations = serializers.SerializerMethodField()
    min_consultation_fee = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.IntegerField(read_only=True, default=0)
    is_favorited = serializers.SerializerMethodField()

    class Meta:
        model = Doctor
        fields = [
            "id",
            "full_name",
            "specialization",
            "qualifications",
            "years_of_experience",
            "languages",
            "bio",
            "profile_photo",
            "is_verified",
            "practice_locations",
            "min_consultation_fee",
            "average_rating",
            "review_count",
            "is_favorited",
        ]
        read_only_fields = fields

    def get_average_rating(self, obj: Doctor) -> float:
        val = getattr(obj, "average_rating", None)
        return round(float(val), 2) if val is not None else 0.0

    def get_is_favorited(self, obj: Doctor) -> bool:
        fav_ids = self.context.get("favorite_doctor_ids")
        if fav_ids is not None:
            return obj.id in fav_ids
        return bool(getattr(obj, "is_favorited", False))

    @extend_schema_field(PublicClinicLocationSerializer(many=True))
    def get_practice_locations(self, obj: Doctor):
        # Locations passed or prefetched on doctor
        locations = getattr(obj, "filtered_locations", None)
        if locations is None:
            locations = [
                assoc for assoc in obj.clinic_associations.all()
                if assoc.status == "ACTIVE" and assoc.clinic.status == "APPROVED"
            ]
        return PublicClinicLocationSerializer(locations, many=True, context=self.context).data

    def get_min_consultation_fee(self, obj: Doctor) -> Optional[Decimal]:
        locations = getattr(obj, "filtered_locations", None)
        if locations is None:
            locations = [
                assoc for assoc in obj.clinic_associations.all()
                if assoc.status == "ACTIVE" and assoc.clinic.status == "APPROVED"
            ]
        if not locations:
            return None
        fees = [loc.consultation_fee for loc in locations if loc.consultation_fee is not None]
        return min(fees) if fees else None


class PublicDoctorDetailSerializer(serializers.ModelSerializer):
    """
    Detailed public doctor profile for doctor detail page.
    Exposes complete practitioner info, verified status, and practice clinics with fees.
    """
    profile_photo = serializers.ImageField(read_only=True, allow_null=True)
    practice_locations = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.IntegerField(read_only=True, default=0)
    is_favorited = serializers.SerializerMethodField()

    class Meta:
        model = Doctor
        fields = [
            "id",
            "full_name",
            "specialization",
            "qualifications",
            "years_of_experience",
            "languages",
            "bio",
            "profile_photo",
            "is_verified",
            "practice_locations",
            "average_rating",
            "review_count",
            "is_favorited",
        ]
        read_only_fields = fields

    def get_average_rating(self, obj: Doctor) -> float:
        val = getattr(obj, "average_rating", None)
        return round(float(val), 2) if val is not None else 0.0

    def get_is_favorited(self, obj: Doctor) -> bool:
        return bool(getattr(obj, "is_favorited", False))

    @extend_schema_field(PublicClinicLocationSerializer(many=True))
    def get_practice_locations(self, obj: Doctor):
        locations = [
            assoc for assoc in obj.clinic_associations.all()
            if assoc.status == "ACTIVE" and assoc.clinic.status == "APPROVED"
        ]
        return PublicClinicLocationSerializer(locations, many=True, context=self.context).data


class PublicClinicListSerializer(serializers.ModelSerializer):
    """
    Public representation of a clinic in clinic search results.
    Includes basic address, branding, and count of verified associated doctors.
    """
    logo = serializers.ImageField(read_only=True, allow_null=True)
    doctor_count = serializers.IntegerField(read_only=True, default=0)
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Clinic
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "email",
            "phone",
            "address_line_1",
            "address_line_2",
            "city",
            "state",
            "pincode",
            "country",
            "logo",
            "timezone",
            "doctor_count",
            "average_rating",
            "review_count",
        ]
        read_only_fields = fields

    def get_average_rating(self, obj: Clinic) -> float:
        val = getattr(obj, "average_rating", None)
        return round(float(val), 2) if val is not None else 0.0


class PublicClinicDoctorSummarySerializer(serializers.Serializer):
    """
    Public representation of a verified doctor practicing at a specific clinic.
    """
    doctor_id = serializers.UUIDField(source="doctor.id", read_only=True)
    doctor_clinic_id = serializers.UUIDField(source="id", read_only=True)
    full_name = serializers.CharField(source="doctor.full_name", read_only=True)
    specialization = serializers.CharField(source="doctor.specialization", read_only=True)
    qualifications = serializers.CharField(source="doctor.qualifications", read_only=True)
    years_of_experience = serializers.IntegerField(source="doctor.years_of_experience", read_only=True)
    languages = serializers.CharField(source="doctor.languages", read_only=True)
    bio = serializers.CharField(source="doctor.bio", read_only=True)
    profile_photo = serializers.ImageField(source="doctor.profile_photo", read_only=True, allow_null=True)
    is_verified = serializers.BooleanField(source="doctor.is_verified", read_only=True)
    consultation_fee = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    follow_up_fee = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    appointment_duration_minutes = serializers.IntegerField(read_only=True)


class PublicClinicDetailSerializer(serializers.ModelSerializer):
    """
    Detailed public clinic profile with affiliated verified practitioners and custom branding.
    """
    logo = serializers.ImageField(read_only=True, allow_null=True)
    doctors = serializers.SerializerMethodField()
    branch_code = serializers.CharField(read_only=True)
    is_main_branch = serializers.BooleanField(read_only=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True, default=None)
    organization_slug = serializers.CharField(source="organization.slug", read_only=True, default=None)
    organization_id = serializers.UUIDField(read_only=True, allow_null=True)
    branding = serializers.SerializerMethodField()
    settings = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Clinic
        fields = [
            "id",
            "name",
            "slug",
            "branch_code",
            "is_main_branch",
            "organization_id",
            "organization_name",
            "organization_slug",
            "description",
            "email",
            "phone",
            "address_line_1",
            "address_line_2",
            "city",
            "state",
            "pincode",
            "country",
            "logo",
            "timezone",
            "branding",
            "settings",
            "doctors",
            "average_rating",
            "review_count",
        ]
        read_only_fields = fields

    def get_average_rating(self, obj: Clinic) -> float:
        val = getattr(obj, "average_rating", None)
        return round(float(val), 2) if val is not None else 0.0

    def get_branding(self, obj: Clinic):
        b = getattr(obj, "branding", None)
        if not b:
            return {
                "display_name": obj.name,
                "primary_color": "#0284c7",
                "secondary_color": "#0f172a",
                "accent_color": "#06b6d4",
                "logo_url": "",
                "header_banner_url": "",
                "website_url": "",
                "social_links": {},
                "footer_text": "",
                "is_custom_branding_enabled": False,
            }
        return {
            "display_name": b.display_name or obj.name,
            "tagline": b.tagline,
            "description": b.description or obj.description,
            "primary_color": b.primary_color,
            "secondary_color": b.secondary_color,
            "accent_color": b.accent_color,
            "logo_url": b.logo_url,
            "header_banner_url": b.header_banner_url,
            "website_url": b.website_url,
            "social_links": b.social_links or {},
            "footer_text": b.footer_text,
            "is_custom_branding_enabled": b.is_custom_branding_enabled,
        }

    def get_settings(self, obj: Clinic):
        s = getattr(obj, "branch_settings", None)
        if not s:
            return {
                "booking_lead_time_hours": 2,
                "cancellation_lead_time_hours": 4,
                "allow_patient_cancellation": True,
                "public_booking_enabled": True,
                "auto_confirm_appointments": True,
            }
        return {
            "booking_lead_time_hours": s.booking_lead_time_hours,
            "cancellation_lead_time_hours": s.cancellation_lead_time_hours,
            "allow_patient_cancellation": s.allow_patient_cancellation,
            "public_booking_enabled": s.public_booking_enabled,
            "auto_confirm_appointments": s.auto_confirm_appointments,
        }

    @extend_schema_field(PublicClinicDoctorSummarySerializer(many=True))
    def get_doctors(self, obj: Clinic):
        associations = [
            assoc for assoc in obj.doctor_associations.all()
            if assoc.status == "ACTIVE"
            and assoc.doctor.verification_status == "VERIFIED"
            and assoc.doctor.user.is_active
        ]
        return PublicClinicDoctorSummarySerializer(associations, many=True, context=self.context).data


class PublicSpecializationSerializer(serializers.ModelSerializer):
    """Catalog of medical specializations for search filter dropdowns."""
    class Meta:
        model = Specialization
        fields = ["id", "name", "slug", "description"]
        read_only_fields = fields
