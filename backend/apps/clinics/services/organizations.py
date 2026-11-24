import logging
import uuid
from typing import Any, Dict, List, Optional
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils.text import slugify

from apps.clinics.models import (
    Clinic,
    ClinicOrganization,
    ClinicStatus,
    ClinicBranding,
    BranchSettings,
    BranchApprovalAudit,
    OrganizationStatus,
)
from apps.subscriptions.services.entitlements import EntitlementService

logger = logging.getLogger("apps.clinics")


class OrganizationService:
    """
    Service managing multi-clinic organizations and branch provisioning.
    """

    @classmethod
    @transaction.atomic
    def create_organization(
        cls,
        owner: Any,
        name: str,
        legal_name: str = "",
        business_registration_number: str = "",
        tax_id: str = "",
        phone: str = "",
        email: str = "",
        website: str = "",
    ) -> ClinicOrganization:
        """Creates a new top-level healthcare organization."""
        slug = slugify(name) or f"org-{uuid.uuid4().hex[:8]}"
        base_slug = slug
        counter = 1
        while ClinicOrganization.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1

        org = ClinicOrganization.objects.create(
            owner=owner,
            name=name,
            slug=slug,
            legal_name=legal_name,
            business_registration_number=business_registration_number,
            tax_id=tax_id,
            phone=phone,
            email=email,
            website=website,
            status=OrganizationStatus.ACTIVE,
        )
        logger.info(f"Created organization {org.name} (id={org.id}) for owner {owner.email}")
        return org

    @classmethod
    @transaction.atomic
    def get_or_create_default_organization(cls, clinic: Clinic) -> ClinicOrganization:
        """
        Ensures a standalone or legacy clinic has a linked ClinicOrganization.
        """
        if clinic.organization:
            return clinic.organization

        org_name = f"{clinic.name} Group"
        org = ClinicOrganization.objects.filter(owner=clinic.owner, name=org_name).first()
        if not org:
            org = cls.create_organization(
                owner=clinic.owner,
                name=org_name,
                phone=clinic.phone,
                email=clinic.email,
            )

        clinic.organization = org
        clinic.is_main_branch = True
        if not clinic.branch_code:
            clinic.branch_code = "MAIN-01"
        clinic.save(update_fields=["organization", "is_main_branch", "branch_code"])

        # Ensure default branding and settings exist
        ClinicBranding.objects.get_or_create(clinic=clinic, defaults={"display_name": clinic.name})
        BranchSettings.objects.get_or_create(clinic=clinic)

        return org

    @classmethod
    @transaction.atomic
    def add_branch_to_organization(
        cls,
        organization: ClinicOrganization,
        user: Any,
        name: str,
        email: str,
        phone: str,
        address_line_1: str,
        city: str,
        state: str,
        pincode: str,
        branch_code: str = "",
        country: str = "India",
        address_line_2: str = "",
        description: str = "",
        timezone: str = "Asia/Kolkata",
    ) -> Clinic:
        """
        Creates a new physical branch clinic under an existing organization.
        Enforces plan branch limits.
        """
        can_add, reason = EntitlementService.can_add_branch(organization)
        if not can_add:
            raise ValidationError({"branch_limit": reason})

        branch_count = organization.branches.count()
        if not branch_code:
            prefix = slugify(name)[:4].upper() or "BR"
            branch_code = f"{prefix}-{branch_count + 1:02d}"

        # Generate unique slug for the branch
        base_slug = slugify(f"{organization.name}-{name}") or f"branch-{uuid.uuid4().hex[:8]}"
        slug = base_slug
        counter = 1
        while Clinic.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1

        branch = Clinic.objects.create(
            organization=organization,
            owner=organization.owner,
            name=name,
            slug=slug,
            branch_code=branch_code,
            is_main_branch=(branch_count == 0),
            email=email,
            phone=phone,
            address_line_1=address_line_1,
            address_line_2=address_line_2,
            city=city,
            state=state,
            pincode=pincode,
            country=country,
            description=description,
            timezone=timezone,
            status=ClinicStatus.PENDING,
        )

        # Create branch settings & default branding
        BranchSettings.objects.create(clinic=branch)
        ClinicBranding.objects.create(
            clinic=branch,
            display_name=branch.name,
            description=branch.description,
        )

        # Log audit entry
        BranchApprovalAudit.objects.create(
            clinic=branch,
            action=BranchApprovalAudit.ActionChoices.SUBMIT,
            performed_by=user,
            notes=f"Branch registered under organization '{organization.name}'.",
        )

        logger.info(f"Registered branch {branch.name} ({branch.branch_code}) for org {organization.name}")
        return branch

    @classmethod
    def get_user_organizations(cls, user: Any) -> List[ClinicOrganization]:
        """Returns organizations owned by or affiliated with the given user."""
        if user.is_staff or getattr(user, "is_superuser", False) or getattr(user, "role", "") == "SUPER_ADMIN":
            return list(ClinicOrganization.objects.all().order_by("name"))
        return list(ClinicOrganization.objects.filter(owner=user).order_by("name"))
