import logging
from typing import Any, Optional
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from apps.clinics.models import Clinic, ClinicStatus, BranchApprovalAudit

logger = logging.getLogger("apps.clinics")


class BranchLifecycleService:
    """
    Manages the review, approval, suspension, and reactivation workflow for branches.
    Records immutable audit entries for all lifecycle events.
    """

    @classmethod
    @transaction.atomic
    def submit_for_approval(cls, clinic: Clinic, user: Any) -> Clinic:
        """Submits a draft or rejected branch for verification."""
        if clinic.status not in [ClinicStatus.DRAFT, ClinicStatus.REJECTED]:
            raise ValidationError(f"Cannot submit branch with status {clinic.status} for verification.")

        clinic.status = ClinicStatus.PENDING
        clinic.save(update_fields=["status", "updated_at"])

        BranchApprovalAudit.objects.create(
            clinic=clinic,
            action=BranchApprovalAudit.ActionChoices.SUBMIT,
            performed_by=user,
            notes="Branch submitted for review by owner/staff.",
        )
        logger.info(f"Branch {clinic.name} submitted for review by {user.email}")
        return clinic

    @classmethod
    @transaction.atomic
    def approve_branch(cls, clinic: Clinic, admin_user: Any, notes: str = "") -> Clinic:
        """Super Admin approval of a clinic branch."""
        clinic.status = ClinicStatus.APPROVED
        clinic.is_verified = True
        clinic.approved_at = timezone.now()
        clinic.approved_by = admin_user
        clinic.verification_notes = notes
        clinic.save(update_fields=["status", "is_verified", "approved_at", "approved_by", "verification_notes", "updated_at"])

        BranchApprovalAudit.objects.create(
            clinic=clinic,
            action=BranchApprovalAudit.ActionChoices.APPROVE,
            performed_by=admin_user,
            notes=notes or "Branch approved by administrator.",
        )
        logger.info(f"Branch {clinic.name} approved by admin {admin_user.email}")
        return clinic

    @classmethod
    @transaction.atomic
    def reject_branch(cls, clinic: Clinic, admin_user: Any, notes: str) -> Clinic:
        """Super Admin rejection of a clinic branch with required rationale."""
        if not notes or not notes.strip():
            raise ValidationError({"notes": "Rejection reason is required."})

        clinic.status = ClinicStatus.REJECTED
        clinic.is_verified = False
        clinic.verification_notes = notes.strip()
        clinic.save(update_fields=["status", "is_verified", "verification_notes", "updated_at"])

        BranchApprovalAudit.objects.create(
            clinic=clinic,
            action=BranchApprovalAudit.ActionChoices.REJECT,
            performed_by=admin_user,
            notes=notes.strip(),
        )
        logger.info(f"Branch {clinic.name} rejected by admin {admin_user.email}: {notes}")
        return clinic

    @classmethod
    @transaction.atomic
    def suspend_branch(cls, clinic: Clinic, admin_user: Any, notes: str) -> Clinic:
        """Administrative suspension of a branch."""
        if not notes or not notes.strip():
            raise ValidationError({"notes": "Suspension reason is required."})

        clinic.status = ClinicStatus.SUSPENDED
        clinic.is_verified = False
        clinic.verification_notes = notes.strip()
        clinic.save(update_fields=["status", "is_verified", "verification_notes", "updated_at"])

        BranchApprovalAudit.objects.create(
            clinic=clinic,
            action=BranchApprovalAudit.ActionChoices.SUSPEND,
            performed_by=admin_user,
            notes=notes.strip(),
        )
        logger.info(f"Branch {clinic.name} suspended by admin {admin_user.email}: {notes}")
        return clinic

    @classmethod
    @transaction.atomic
    def reactivate_branch(cls, clinic: Clinic, admin_user: Any, notes: str = "") -> Clinic:
        """Reactivates a suspended branch."""
        if clinic.status != ClinicStatus.SUSPENDED:
            raise ValidationError("Only suspended branches can be reactivated.")

        clinic.status = ClinicStatus.APPROVED
        clinic.is_verified = True
        clinic.verification_notes = notes.strip()
        clinic.save(update_fields=["status", "is_verified", "verification_notes", "updated_at"])

        BranchApprovalAudit.objects.create(
            clinic=clinic,
            action=BranchApprovalAudit.ActionChoices.REACTIVATE,
            performed_by=admin_user,
            notes=notes or "Branch reactivated by administrator.",
        )
        logger.info(f"Branch {clinic.name} reactivated by admin {admin_user.email}")
        return clinic
