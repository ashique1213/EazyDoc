from rest_framework.permissions import BasePermission
from apps.accounts.models import UserRole, UserStatus


def user_owns_clinic_or_org(user, clinic) -> bool:
    """Checks if a user owns the clinic branch or its parent organization."""
    if not (user and user.is_authenticated and user.is_active and user.status == UserStatus.ACTIVE):
        return False
    if user.role == UserRole.SUPER_ADMIN:
        return True
    if user.role != UserRole.CLINIC_OWNER:
        return False
    if clinic.owner_id == user.id:
        return True
    if clinic.organization_id and clinic.organization and clinic.organization.owner_id == user.id:
        return True
    return False


class IsReviewAuthorOrAdmin(BasePermission):
    """Allows editing/viewing private review details strictly for the authoring patient or Super Admin."""

    message = "You do not have permission to manage this review."

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if not (user and user.is_authenticated and user.is_active and user.status == UserStatus.ACTIVE):
            return False
        if user.role == UserRole.SUPER_ADMIN:
            return True
        if user.role == UserRole.PATIENT:
            return obj.patient_id == user.id
        return False


class CanViewReviewDetail(BasePermission):
    """
    Allows authorized parties to view full review detail:
    - Authoring patient
    - Reviewed doctor
    - Owning clinic/organization owner (or active clinic staff of that branch)
    - Super Admin
    - Any authenticated user ONLY if review is PUBLISHED (still rendered safely without private info)
    """

    message = "You do not have permission to view this review."

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if not (user and user.is_authenticated and user.is_active and user.status == UserStatus.ACTIVE):
            return False

        if user.role == UserRole.SUPER_ADMIN:
            return True
        if obj.patient_id == user.id:
            return True
        if user.role == UserRole.DOCTOR and obj.doctor.user_id == user.id:
            return True
        if user_owns_clinic_or_org(user, obj.clinic):
            return True
        if user.role == UserRole.STAFF:
            staff_profile = getattr(user, "staff_profile", None)
            if staff_profile and staff_profile.is_active and staff_profile.clinic_id == obj.clinic_id:
                return True
        return obj.status == "PUBLISHED"


class CanRespondToReview(BasePermission):
    """
    Only the reviewed doctor OR authorized owner of the clinic/organization can respond to a review.
    Rejects unauthorized clinic owners, other doctors, and patients.
    """

    message = "Only the associated doctor or authorized clinic owner can respond to this review."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated and user.is_active and user.status == UserStatus.ACTIVE):
            return False
        return user.role in (UserRole.DOCTOR, UserRole.CLINIC_OWNER)

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if not (user and user.is_authenticated and user.is_active and user.status == UserStatus.ACTIVE):
            return False
        if user.role == UserRole.DOCTOR:
            return obj.doctor.user_id == user.id
        if user.role == UserRole.CLINIC_OWNER:
            return user_owns_clinic_or_org(user, obj.clinic)
        return False
