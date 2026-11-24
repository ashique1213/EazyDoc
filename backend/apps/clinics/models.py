import uuid
from decimal import Decimal
import re
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

HEX_COLOR_VALIDATOR = RegexValidator(
    regex=r"^#[0-9A-Fa-f]{6}$",
    message=_("Must be a valid 6-character hex color code (e.g. #0284c7).")
)


class OrganizationStatus(models.TextChoices):
    """Lifecycle statuses for healthcare organizations."""
    ACTIVE = "ACTIVE", _("Active")
    PENDING_VERIFICATION = "PENDING_VERIFICATION", _("Pending Verification")
    SUSPENDED = "SUSPENDED", _("Suspended")
    INACTIVE = "INACTIVE", _("Inactive")


class ClinicOrganization(models.Model):
    """
    Top-level legal entity or healthcare group holding multiple physical clinic branches.
    Manages group-wide subscription, ownership, and master billing.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("organization name"), max_length=255, db_index=True)
    slug = models.SlugField(_("slug"), max_length=255, unique=True, db_index=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="owned_organizations",
        verbose_name=_("organization owner"),
        db_index=True,
    )
    legal_name = models.CharField(_("legal business name"), max_length=255, blank=True, default="")
    business_registration_number = models.CharField(_("registration number / CIN"), max_length=100, blank=True, default="")
    tax_id = models.CharField(_("tax ID / GSTIN"), max_length=100, blank=True, default="")
    phone = models.CharField(_("official phone"), max_length=20, blank=True, default="")
    email = models.EmailField(_("official email"), max_length=255, blank=True, default="")
    website = models.URLField(_("website"), max_length=255, blank=True, default="")
    status = models.CharField(
        _("status"),
        max_length=30,
        choices=OrganizationStatus.choices,
        default=OrganizationStatus.ACTIVE,
        db_index=True,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("clinic organization")
        verbose_name_plural = _("clinic organizations")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["owner", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.status})"

    def generate_unique_slug(self) -> str:
        base_slug = slugify(self.name) or f"org-{uuid.uuid4().hex[:8]}"
        slug = base_slug
        counter = 1
        qs = ClinicOrganization.objects.exclude(pk=self.pk) if self.pk else ClinicOrganization.objects.all()
        while qs.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        return slug

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self.generate_unique_slug()
        super().save(*args, **kwargs)


class ClinicStatus(models.TextChoices):
    """
    Clinic lifecycle and verification statuses.
    Transitions:
      DRAFT -> PENDING (Owner submits)
      PENDING -> APPROVED (Admin approves)
      PENDING -> REJECTED (Admin rejects with reason)
      REJECTED -> PENDING (Owner resubmits after correction)
      APPROVED -> SUSPENDED (Admin suspends with reason)
      SUSPENDED -> APPROVED (Admin reactivates)
    """
    DRAFT = "DRAFT", _("Draft")
    PENDING = "PENDING", _("Pending Verification")
    APPROVED = "APPROVED", _("Approved")
    REJECTED = "REJECTED", _("Rejected")
    SUSPENDED = "SUSPENDED", _("Suspended")


class Clinic(models.Model):
    """
    Core healthcare establishment entity representing a clinic/hospital facility.
    Each clinic is owned by a CLINIC_OWNER user and undergoes Super Admin verification.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("clinic name"), max_length=255, db_index=True)
    slug = models.SlugField(_("slug"), max_length=255, unique=True, db_index=True)
    description = models.TextField(_("description"), blank=True, default="")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="owned_clinics",
        verbose_name=_("clinic owner"),
        db_index=True,
    )
    organization = models.ForeignKey(
        ClinicOrganization,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="branches",
        verbose_name=_("parent organization"),
        db_index=True,
    )
    branch_code = models.CharField(
        _("branch code"),
        max_length=50,
        blank=True,
        default="",
        db_index=True,
        help_text=_("Internal branch identifier, e.g. BR-01 or MUM-CENTRAL"),
    )
    is_main_branch = models.BooleanField(
        _("is main branch / HQ"),
        default=False,
        db_index=True,
        help_text=_("Designates whether this is the primary headquarters branch."),
    )
    email = models.EmailField(_("official email"), max_length=255)
    phone = models.CharField(_("official phone"), max_length=20)
    address_line_1 = models.CharField(_("address line 1"), max_length=255)
    address_line_2 = models.CharField(
        _("address line 2"), max_length=255, blank=True, null=True, default=""
    )
    city = models.CharField(_("city"), max_length=100, db_index=True)
    state = models.CharField(_("state"), max_length=100)
    pincode = models.CharField(_("postal / pin code"), max_length=20)
    country = models.CharField(_("country"), max_length=100, default="India")
    logo = models.ImageField(
        _("clinic logo"), upload_to="clinic_logos/", blank=True, null=True
    )
    status = models.CharField(
        _("verification status"),
        max_length=20,
        choices=ClinicStatus.choices,
        default=ClinicStatus.PENDING,
        db_index=True,
    )
    verification_notes = models.TextField(
        _("verification / rejection notes"), blank=True, null=True, default=""
    )
    timezone = models.CharField(
        _("operating timezone"), max_length=50, default="Asia/Kolkata"
    )
    is_verified = models.BooleanField(
        _("is verified"), default=False, db_index=True
    )
    created_at = models.DateTimeField(
        _("created at"), auto_now_add=True, db_index=True
    )
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)
    approved_at = models.DateTimeField(
        _("approved at"), null=True, blank=True
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_clinics",
        verbose_name=_("approved by"),
    )
    commission_rate = models.DecimalField(
        _("platform commission rate percentage"),
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_("Clinic-specific platform commission percentage (0.00 to 100.00). If null, uses platform default."),
    )

    class Meta:
        verbose_name = _("clinic")
        verbose_name_plural = _("clinics")
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(commission_rate__isnull=True)
                | (models.Q(commission_rate__gte=Decimal("0.00")) & models.Q(commission_rate__lte=Decimal("100.00"))),
                name="valid_clinic_commission_rate",
            ),
        ]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["owner", "status"]),
            models.Index(fields=["city", "status"]),
            models.Index(fields=["organization", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.status})"

    @property
    def phone_number(self) -> str:
        """Alias for compatibility with legacy specifications."""
        return self.phone

    @property
    def postal_code(self) -> str:
        """Alias for compatibility with legacy specifications."""
        return self.pincode

    @property
    def is_publicly_bookable(self) -> bool:
        """Only APPROVED clinics can accept appointments and appear in public discovery."""
        return self.status == ClinicStatus.APPROVED

    def generate_unique_slug(self) -> str:
        """Generates a human-readable unique slug from the clinic name, handling collisions."""
        base_slug = slugify(self.name) or f"clinic-{uuid.uuid4().hex[:8]}"
        slug = base_slug
        counter = 1
        qs = Clinic.objects.exclude(pk=self.pk) if self.pk else Clinic.objects.all()

        while qs.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1

        return slug

    def clean(self):
        super().clean()
        if self.commission_rate is not None:
            if self.commission_rate < Decimal("0.00") or self.commission_rate > Decimal("100.00"):
                raise ValidationError({"commission_rate": _("Commission rate must be between 0.00 and 100.00 percent.")})

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self.generate_unique_slug()
        # Ensure is_verified stays aligned with status
        self.is_verified = self.status == ClinicStatus.APPROVED
        super().save(*args, **kwargs)


class DoctorClinicStatus(models.TextChoices):
    """
    Lifecycle statuses for doctor-clinic affiliation.
    Transitions:
      INVITED -> ACTIVE (Doctor accepts invitation)
      INVITED -> REJECTED (Doctor rejects invitation)
      ACTIVE -> REMOVED (Clinic owner ends active association)
      ACTIVE -> SUSPENDED (Administrator suspends association)
      REJECTED / REMOVED -> INVITED (Clinic owner re-invites doctor)
      SUSPENDED -> ACTIVE (Administrator reactivates association)
    """
    INVITED = "INVITED", _("Invited")
    ACTIVE = "ACTIVE", _("Active")
    REJECTED = "REJECTED", _("Rejected")
    REMOVED = "REMOVED", _("Removed")
    SUSPENDED = "SUSPENDED", _("Suspended")


class DoctorClinic(models.Model):
    """
    Associative relationship linking a reusable global Doctor profile to a Clinic.
    Stores clinic-specific commercial terms (consultation fees, duration) independently per clinic.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.CASCADE,
        related_name="clinic_associations",
        verbose_name=_("doctor profile"),
        db_index=True,
    )
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name="doctor_associations",
        verbose_name=_("clinic"),
        db_index=True,
    )
    status = models.CharField(
        _("association status"),
        max_length=20,
        choices=DoctorClinicStatus.choices,
        default=DoctorClinicStatus.INVITED,
        db_index=True,
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_doctor_invitations",
        verbose_name=_("invited by"),
        help_text=_("User who initiated the invitation."),
    )
    invitation_message = models.TextField(
        _("invitation message"),
        blank=True,
        default="",
        help_text=_("Optional welcome note or affiliation terms."),
    )
    consultation_fee = models.DecimalField(
        _("consultation fee"),
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text=_("Clinic-specific consultation fee in INR."),
    )
    follow_up_fee = models.DecimalField(
        _("follow-up consultation fee"),
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text=_("Optional clinic-specific follow-up consultation fee in INR."),
    )
    appointment_duration_minutes = models.PositiveIntegerField(
        _("appointment duration (minutes)"),
        default=15,
        help_text=_("Standard appointment slot duration in minutes (between 5 and 240 minutes)."),
    )
    accepted_at = models.DateTimeField(
        _("accepted at"),
        null=True,
        blank=True,
        help_text=_("Timestamp when the doctor accepted the invitation."),
    )
    rejected_at = models.DateTimeField(
        _("rejected at"),
        null=True,
        blank=True,
        help_text=_("Timestamp when the doctor rejected the invitation."),
    )
    removed_at = models.DateTimeField(
        _("removed at"),
        null=True,
        blank=True,
        help_text=_("Timestamp when the clinic owner ended the active association."),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        db_table = "doctor_clinics_doctorclinic"
        verbose_name = _("doctor clinic association")
        verbose_name_plural = _("doctor clinic associations")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "clinic"],
                name="unique_doctor_clinic_association",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=DoctorClinicStatus.values),
                name="valid_doctor_clinic_status",
            ),
            models.CheckConstraint(
                condition=models.Q(consultation_fee__gte=0),
                name="valid_doctor_clinic_consultation_fee",
            ),
            models.CheckConstraint(
                condition=models.Q(follow_up_fee__gte=0),
                name="valid_doctor_clinic_follow_up_fee",
            ),
            models.CheckConstraint(
                condition=models.Q(appointment_duration_minutes__gte=5, appointment_duration_minutes__lte=240),
                name="valid_doctor_clinic_duration",
            ),
        ]
        indexes = [
            models.Index(fields=["clinic", "status"]),
            models.Index(fields=["doctor", "status"]),
            models.Index(fields=["status", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.doctor.full_name} @ {self.clinic.name} ({self.status})"

    def clean(self):
        super().clean()
        if self.consultation_fee is not None and self.consultation_fee < Decimal("0.00"):
            raise ValidationError({"consultation_fee": _("Consultation fee cannot be negative.")})
        if self.follow_up_fee is not None and self.follow_up_fee < Decimal("0.00"):
            raise ValidationError({"follow_up_fee": _("Follow-up fee cannot be negative.")})
        if self.appointment_duration_minutes is not None:
            if self.appointment_duration_minutes < 5 or self.appointment_duration_minutes > 240:
                raise ValidationError({"appointment_duration_minutes": _("Duration must be between 5 and 240 minutes.")})


class StaffRole(models.TextChoices):
    """Hierarchical and functional staff roles across organizations and branches."""
    ORGANIZATION_OWNER = "ORGANIZATION_OWNER", _("Organization Owner")
    ORGANIZATION_ADMIN = "ORGANIZATION_ADMIN", _("Organization Admin")
    BRANCH_MANAGER = "BRANCH_MANAGER", _("Branch Manager")
    RECEPTIONIST = "RECEPTIONIST", _("Receptionist / Desk Staff")
    BILLING_STAFF = "BILLING_STAFF", _("Billing Staff")
    DOCTOR = "DOCTOR", _("Doctor")


class ClinicStaffPermission(models.TextChoices):
    """Granular permissions that can be granted to clinic staff members."""
    VIEW_APPOINTMENTS = "VIEW_APPOINTMENTS", _("View Appointments")
    MANAGE_APPOINTMENTS = "MANAGE_APPOINTMENTS", _("Manage Appointments")
    VIEW_DOCTORS = "VIEW_DOCTORS", _("View Doctors")
    MANAGE_DOCTOR_ASSOCIATIONS = "MANAGE_DOCTOR_ASSOCIATIONS", _("Manage Doctor Associations")
    MANAGE_SCHEDULES = "MANAGE_SCHEDULES", _("Manage Schedules")
    VIEW_FINANCIAL_SUMMARY = "VIEW_FINANCIAL_SUMMARY", _("View Financial Summary")
    MANAGE_CLINIC_PROFILE = "MANAGE_CLINIC_PROFILE", _("Manage Clinic Profile")
    MANAGE_STAFF = "MANAGE_STAFF", _("Manage Staff")


class ClinicStaff(models.Model):
    """
    Associates an active user with role STAFF to a specific clinic with granular permissions.
    Enforces tenant boundaries and prevents privilege escalation.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name="staff_members",
        verbose_name=_("clinic"),
        db_index=True,
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="staff_profile",
        verbose_name=_("user account"),
        db_index=True,
    )
    role = models.CharField(
        _("staff role"),
        max_length=50,
        choices=StaffRole.choices,
        default=StaffRole.RECEPTIONIST,
        db_index=True,
    )
    role_title = models.CharField(_("staff role title"), max_length=100, default="Clinic Staff")
    permissions = models.JSONField(
        _("granted permissions"),
        default=list,
        help_text=_("List of explicit ClinicStaffPermission strings."),
    )
    is_active = models.BooleanField(_("is active"), default=True, db_index=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("clinic staff")
        verbose_name_plural = _("clinic staff members")
        indexes = [
            models.Index(fields=["clinic", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.user.get_full_name() or self.user.email} - {self.role_title} @ {self.clinic.name}"

    def has_permission(self, perm: str) -> bool:
        if not self.is_active:
            return False
        return perm in self.permissions


class ClinicClosure(models.Model):
    """
    Represents an operational closure interval for a clinic (public holiday, maintenance, emergency).
    Used to track unavailable periods, block bookings, and preview affected appointments.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name="closures",
        verbose_name=_("clinic"),
        db_index=True,
    )
    start_date = models.DateField(_("start date"), db_index=True)
    end_date = models.DateField(_("end date"), db_index=True)
    reason = models.CharField(_("reason"), max_length=255)
    notes = models.TextField(_("additional notes"), blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_clinic_closures",
        verbose_name=_("created by"),
    )
    is_active = models.BooleanField(_("is active"), default=True, db_index=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("clinic closure")
        verbose_name_plural = _("clinic closures")
        ordering = ["-start_date"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(start_date__lte=models.F("end_date")),
                name="valid_clinic_closure_dates",
            ),
        ]
        indexes = [
            models.Index(fields=["clinic", "start_date", "end_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.clinic.name} Closure ({self.start_date} to {self.end_date}): {self.reason}"


class ClinicBranding(models.Model):
    """
    White-label styling and brand customization for a clinic branch.
    Allows independent identity, custom logos, hex colors, and public copy.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.OneToOneField(
        Clinic,
        on_delete=models.CASCADE,
        related_name="branding",
        verbose_name=_("clinic branch"),
    )
    display_name = models.CharField(_("display name"), max_length=255, blank=True, default="")
    tagline = models.CharField(_("tagline"), max_length=255, blank=True, default="")
    description = models.TextField(_("public description"), blank=True, default="")
    primary_color = models.CharField(
        _("primary brand color"),
        max_length=7,
        default="#0284c7",
        validators=[HEX_COLOR_VALIDATOR],
    )
    secondary_color = models.CharField(
        _("secondary brand color"),
        max_length=7,
        default="#0f172a",
        validators=[HEX_COLOR_VALIDATOR],
    )
    accent_color = models.CharField(
        _("accent brand color"),
        max_length=7,
        default="#06b6d4",
        validators=[HEX_COLOR_VALIDATOR],
    )
    logo_url = models.URLField(_("logo URL"), max_length=500, blank=True, default="")
    header_banner_url = models.URLField(_("header banner URL"), max_length=500, blank=True, default="")
    website_url = models.URLField(_("website URL"), max_length=500, blank=True, default="")
    social_links = models.JSONField(
        _("social links"),
        default=dict,
        blank=True,
        help_text=_("Dictionary with keys like facebook, twitter, instagram, linkedin."),
    )
    footer_text = models.CharField(_("footer copyright / disclaimer"), max_length=255, blank=True, default="")
    is_custom_branding_enabled = models.BooleanField(_("is custom branding enabled"), default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("clinic branding")
        verbose_name_plural = _("clinic brandings")

    def __str__(self) -> str:
        return f"Branding for {self.clinic.name}"

    def clean(self):
        super().clean()
        for color_field, val in [("primary_color", self.primary_color), ("secondary_color", self.secondary_color), ("accent_color", self.accent_color)]:
            if val and not re.match(r"^#[0-9A-Fa-f]{6}$", val):
                raise ValidationError({color_field: _("Must be a valid 6-character hex color code.")})


class BranchSettings(models.Model):
    """
    Branch-level operational policies and appointment rules.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.OneToOneField(
        Clinic,
        on_delete=models.CASCADE,
        related_name="branch_settings",
        verbose_name=_("clinic branch"),
    )
    booking_lead_time_hours = models.PositiveIntegerField(
        _("booking lead time (hours)"),
        default=2,
        help_text=_("Minimum hours in advance an appointment must be booked."),
    )
    cancellation_lead_time_hours = models.PositiveIntegerField(
        _("cancellation lead time (hours)"),
        default=4,
        help_text=_("Minimum hours before appointment start to allow free cancellation."),
    )
    allow_patient_cancellation = models.BooleanField(
        _("allow patient cancellation"),
        default=True,
        help_text=_("Whether patients are permitted to self-cancel appointments."),
    )
    public_booking_enabled = models.BooleanField(
        _("public booking enabled"),
        default=True,
        help_text=_("Whether this branch is visible and bookable publicly."),
    )
    auto_confirm_appointments = models.BooleanField(
        _("auto confirm appointments"),
        default=True,
        help_text=_("Whether booked appointments are immediately confirmed upon payment/booking."),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("branch settings")
        verbose_name_plural = _("branch settings")

    def __str__(self) -> str:
        return f"Settings for {self.clinic.name}"


class DomainVerificationStatus(models.TextChoices):
    PENDING = "PENDING", _("Pending")
    VERIFIED = "VERIFIED", _("Verified")
    FAILED = "FAILED", _("Failed")


class ClinicDomain(models.Model):
    """
    Custom vanity domains and subdomains mapped to a specific clinic branch.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name="custom_domains",
        verbose_name=_("clinic branch"),
        db_index=True,
    )
    domain_name = models.CharField(
        _("domain or subdomain"),
        max_length=255,
        unique=True,
        db_index=True,
        help_text=_("Canonical domain (e.g. booking.careclinic.com) or slug subdomain."),
    )
    is_subdomain = models.BooleanField(
        _("is platform subdomain"),
        default=False,
        help_text=_("True if this is an internal platform subdomain (e.g. {slug}.eazydoc.com)."),
    )
    verification_token = models.CharField(
        _("DNS verification token"),
        max_length=100,
        unique=True,
        help_text=_("Expected TXT record value for DNS challenge."),
    )
    verification_status = models.CharField(
        _("verification status"),
        max_length=20,
        choices=DomainVerificationStatus.choices,
        default=DomainVerificationStatus.PENDING,
        db_index=True,
    )
    verified_at = models.DateTimeField(_("verified at"), null=True, blank=True)
    is_active = models.BooleanField(
        _("is active"),
        default=False,
        db_index=True,
        help_text=_("Whether this domain actively routes to the branch."),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("clinic domain")
        verbose_name_plural = _("clinic domains")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.domain_name} -> {self.clinic.name} ({self.verification_status})"


class BranchApprovalAudit(models.Model):
    """
    Immutable audit history of branch review actions performed by administrators or owners.
    """
    class ActionChoices(models.TextChoices):
        SUBMIT = "SUBMIT", _("Submitted for Verification")
        APPROVE = "APPROVE", _("Approved")
        REJECT = "REJECT", _("Rejected")
        SUSPEND = "SUSPEND", _("Suspended")
        REACTIVATE = "REACTIVATE", _("Reactivated")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name="approval_audits",
        verbose_name=_("clinic branch"),
        db_index=True,
    )
    action = models.CharField(
        _("action"),
        max_length=50,
        choices=ActionChoices.choices,
        db_index=True,
    )
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="branch_audits",
        verbose_name=_("performed by"),
    )
    notes = models.TextField(_("audit notes / reason"), blank=True, default="")
    created_at = models.DateTimeField(_("created at"), auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _("branch approval audit")
        verbose_name_plural = _("branch approval audits")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.clinic.name} - {self.action} at {self.created_at}"


