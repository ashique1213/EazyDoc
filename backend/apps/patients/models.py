import uuid
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.doctors.validators import validate_doctor_photo


class GenderChoices(models.TextChoices):
    MALE = "MALE", _("Male")
    FEMALE = "FEMALE", _("Female")
    OTHER = "OTHER", _("Other")
    PREFER_NOT_TO_SAY = "PREFER_NOT_TO_SAY", _("Prefer not to say")


class ReviewDisplayPreference(models.TextChoices):
    FIRST_LAST_INITIAL = "FIRST_LAST_INITIAL", _("First Name & Last Initial (e.g. Rahul V.)")
    FIRST_NAME = "FIRST_NAME", _("First Name Only")
    ANONYMOUS = "ANONYMOUS", _("Always Anonymous (Verified Patient)")


class DeletionRequestStatus(models.TextChoices):
    PENDING = "PENDING", _("Pending Review")
    APPROVED = "APPROVED", _("Approved / Account Deactivated")
    REJECTED = "REJECTED", _("Rejected")
    CANCELLED = "CANCELLED", _("Cancelled by User")


class PatientProfile(models.Model):
    """
    Extended profile, emergency contact, address, and privacy preferences for a Patient User.
    Lazily created when accessed so existing User accounts work seamlessly.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="patient_profile",
        verbose_name=_("patient user"),
    )
    profile_image = models.ImageField(
        _("profile image"),
        upload_to="patient_photos/",
        blank=True,
        null=True,
        validators=[validate_doctor_photo],
    )
    date_of_birth = models.DateField(_("date of birth"), null=True, blank=True)
    gender = models.CharField(
        _("gender"),
        max_length=30,
        choices=GenderChoices.choices,
        blank=True,
        default="",
    )
    address_line_1 = models.CharField(_("address line 1"), max_length=255, blank=True, default="")
    address_line_2 = models.CharField(_("address line 2"), max_length=255, blank=True, default="")
    city = models.CharField(_("city"), max_length=100, blank=True, default="")
    state = models.CharField(_("state"), max_length=100, blank=True, default="")
    postal_code = models.CharField(_("postal code"), max_length=20, blank=True, default="")
    emergency_contact_name = models.CharField(
        _("emergency contact name"), max_length=150, blank=True, default=""
    )
    emergency_contact_phone = models.CharField(
        _("emergency contact phone"), max_length=20, blank=True, default=""
    )
    emergency_contact_relation = models.CharField(
        _("emergency contact relationship"), max_length=80, blank=True, default=""
    )
    phone_verified = models.BooleanField(_("phone verified"), default=False)
    phone_verified_at = models.DateTimeField(_("phone verified at"), null=True, blank=True)
    review_display_preference = models.CharField(
        _("public review display name preference"),
        max_length=30,
        choices=ReviewDisplayPreference.choices,
        default=ReviewDisplayPreference.FIRST_LAST_INITIAL,
    )
    default_anonymous_reviews = models.BooleanField(
        _("anonymous reviews by default"),
        default=False,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        db_table = "patients_profile"
        verbose_name = _("patient profile")
        verbose_name_plural = _("patient profiles")

    def __str__(self) -> str:
        return f"PatientProfile({self.user.email})"

    @classmethod
    def get_for_user(cls, user) -> "PatientProfile":
        profile, _ = cls.objects.get_or_create(user=user)
        return profile


class PatientFavoriteDoctor(models.Model):
    """
    Saved / favorite doctor bookmark owned by a specific patient.
    Enforces one favorite record per (patient, doctor) pair at database level.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorite_doctors",
        verbose_name=_("patient"),
        db_index=True,
    )
    doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.CASCADE,
        related_name="favorited_by_patients",
        verbose_name=_("doctor"),
        db_index=True,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True, db_index=True)

    class Meta:
        db_table = "patients_favorite_doctor"
        verbose_name = _("patient favorite doctor")
        verbose_name_plural = _("patient favorite doctors")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["patient", "doctor"],
                name="unique_patient_favorite_doctor",
            ),
        ]
        indexes = [
            models.Index(fields=["patient", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"Favorite({self.patient.email} -> Dr. {self.doctor.full_name})"


class AccountDeletionRequest(models.Model):
    """
    Auditable account deactivation / deletion request workflow.
    Preserves legally required financial, payment, invoice, and appointment audit records
    instead of cascading hard deletes across historical ledgers.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="deletion_requests",
        verbose_name=_("user"),
        db_index=True,
    )
    status = models.CharField(
        _("request status"),
        max_length=20,
        choices=DeletionRequestStatus.choices,
        default=DeletionRequestStatus.PENDING,
        db_index=True,
    )
    reason = models.TextField(_("reason"), blank=True, default="", max_length=1000)
    identity_confirmed = models.BooleanField(_("identity confirmed"), default=True)
    retention_acknowledged = models.BooleanField(_("data retention acknowledged"), default=True)
    requested_at = models.DateTimeField(_("requested at"), auto_now_add=True, db_index=True)
    reviewed_at = models.DateTimeField(_("reviewed at"), null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_deletion_requests",
        verbose_name=_("reviewed by"),
    )
    admin_notes = models.TextField(_("admin notes"), blank=True, default="")

    class Meta:
        db_table = "patients_deletion_request"
        verbose_name = _("account deletion request")
        verbose_name_plural = _("account deletion requests")
        ordering = ["-requested_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
        ]

    def __str__(self) -> str:
        return f"DeletionRequest({self.user.email}, {self.status})"
