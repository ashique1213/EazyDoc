import logging
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiResponse

from apps.clinics.models import (
    Clinic,
    ClinicOrganization,
    ClinicBranding,
    BranchSettings,
    ClinicDomain,
    BranchApprovalAudit,
)
from apps.clinics.organization_serializers import (
    ClinicOrganizationSerializer,
    ClinicOrganizationCreateSerializer,
    BranchSummarySerializer,
    BranchCreateSerializer,
    ClinicBrandingSerializer,
    BranchSettingsSerializer,
    ClinicDomainSerializer,
    ClinicDomainCreateSerializer,
    BranchApprovalAuditSerializer,
)
from apps.clinics.services.organizations import OrganizationService
from apps.clinics.services.branding import BrandingService
from apps.clinics.services.domains import DomainService
from apps.clinics.services.analytics import BranchAnalyticsService

logger = logging.getLogger("apps.clinics")


def check_clinic_access(user, clinic: Clinic) -> bool:
    """Verifies that the user has administrative/owner access to the clinic or organization."""
    if user.is_staff or getattr(user, "is_superuser", False) or getattr(user, "role", "") == "SUPER_ADMIN":
        return True
    if clinic.owner == user:
        return True
    if clinic.organization and clinic.organization.owner == user:
        return True
    # Staff check
    if hasattr(user, "staff_profile") and user.staff_profile.clinic == clinic and user.staff_profile.is_active:
        return True
    return False


class OrganizationListCreateView(APIView):
    """
    List user's clinic organizations or register a new healthcare organization.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="List User Organizations",
        responses={200: ClinicOrganizationSerializer(many=True)},
    )
    def get(self, request):
        orgs = OrganizationService.get_user_organizations(request.user)
        serializer = ClinicOrganizationSerializer(orgs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Create Clinic Organization",
        request=ClinicOrganizationCreateSerializer,
        responses={201: ClinicOrganizationSerializer},
    )
    def post(self, request):
        serializer = ClinicOrganizationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            org = OrganizationService.create_organization(
                owner=request.user,
                **serializer.validated_data,
            )
            return Response(ClinicOrganizationSerializer(org).data, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            return Response({"error": e.message_dict if hasattr(e, "message_dict") else str(e)}, status=status.HTTP_400_BAD_REQUEST)


class OrganizationDetailView(APIView):
    """
    Retrieve or update organization details and its branches.
    """
    permission_classes = [IsAuthenticated]

    def get_object(self, pk, user):
        org = get_object_or_404(ClinicOrganization.objects.prefetch_related("branches"), pk=pk)
        if not (user.is_staff or getattr(user, "is_superuser", False) or getattr(user, "role", "") == "SUPER_ADMIN" or org.owner == user):
            self.permission_denied(self.request, message="You do not have access to this organization.")
        return org

    @extend_schema(
        summary="Retrieve Organization",
        responses={200: ClinicOrganizationSerializer},
    )
    def get(self, request, pk):
        org = self.get_object(pk, request.user)
        return Response(ClinicOrganizationSerializer(org).data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Update Organization",
        request=ClinicOrganizationCreateSerializer,
        responses={200: ClinicOrganizationSerializer},
    )
    def patch(self, request, pk):
        org = self.get_object(pk, request.user)
        serializer = ClinicOrganizationCreateSerializer(org, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ClinicOrganizationSerializer(org).data, status=status.HTTP_200_OK)


class OrganizationBranchListCreateView(APIView):
    """
    List branches belonging to an organization or provision a new branch.
    Enforces subscription plan branch limits.
    """
    permission_classes = [IsAuthenticated]

    def get_organization(self, pk, user):
        org = get_object_or_404(ClinicOrganization, pk=pk)
        if not (user.is_staff or getattr(user, "is_superuser", False) or getattr(user, "role", "") == "SUPER_ADMIN" or org.owner == user):
            self.permission_denied(self.request, message="You do not have access to this organization.")
        return org

    @extend_schema(
        summary="List Organization Branches",
        responses={200: BranchSummarySerializer(many=True)},
    )
    def get(self, request, pk):
        org = self.get_organization(pk, request.user)
        branches = org.branches.all().order_by("-is_main_branch", "name")
        return Response(BranchSummarySerializer(branches, many=True).data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Add Branch to Organization",
        request=BranchCreateSerializer,
        responses={201: BranchSummarySerializer},
    )
    def post(self, request, pk):
        org = self.get_organization(pk, request.user)
        serializer = BranchCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            branch = OrganizationService.add_branch_to_organization(
                organization=org,
                user=request.user,
                **serializer.validated_data,
            )
            return Response(BranchSummarySerializer(branch).data, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            return Response(
                {"error": e.message_dict if hasattr(e, "message_dict") else str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class ClinicBrandingView(APIView):
    """
    Retrieve or update white-label branding assets and color schemes for a clinic branch.
    """
    permission_classes = [IsAuthenticated]

    def get_clinic(self, clinic_id, user):
        clinic = get_object_or_404(Clinic, pk=clinic_id)
        if not check_clinic_access(user, clinic):
            self.permission_denied(self.request, message="You do not have permission to manage this clinic's branding.")
        return clinic

    @extend_schema(
        summary="Retrieve Clinic Branding",
        responses={200: ClinicBrandingSerializer},
    )
    def get(self, request, clinic_id):
        clinic = self.get_clinic(clinic_id, request.user)
        branding = BrandingService.get_or_create_branding(clinic)
        return Response(ClinicBrandingSerializer(branding).data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Update Clinic Branding",
        request=ClinicBrandingSerializer,
        responses={200: ClinicBrandingSerializer},
    )
    def put(self, request, clinic_id):
        clinic = self.get_clinic(clinic_id, request.user)
        try:
            branding = BrandingService.update_branding(clinic, request.data, request.user)
            return Response(ClinicBrandingSerializer(branding).data, status=status.HTTP_200_OK)
        except ValidationError as e:
            return Response(
                {"error": e.message_dict if hasattr(e, "message_dict") else str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class BranchSettingsView(APIView):
    """
    Retrieve or update branch operational lead times and booking rules.
    """
    permission_classes = [IsAuthenticated]

    def get_clinic(self, clinic_id, user):
        clinic = get_object_or_404(Clinic, pk=clinic_id)
        if not check_clinic_access(user, clinic):
            self.permission_denied(self.request, message="You do not have permission to manage this clinic's settings.")
        return clinic

    @extend_schema(
        summary="Retrieve Branch Settings",
        responses={200: BranchSettingsSerializer},
    )
    def get(self, request, clinic_id):
        clinic = self.get_clinic(clinic_id, request.user)
        settings_obj, _ = BranchSettings.objects.get_or_create(clinic=clinic)
        return Response(BranchSettingsSerializer(settings_obj).data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Update Branch Settings",
        request=BranchSettingsSerializer,
        responses={200: BranchSettingsSerializer},
    )
    def put(self, request, clinic_id):
        clinic = self.get_clinic(clinic_id, request.user)
        settings_obj, _ = BranchSettings.objects.get_or_create(clinic=clinic)
        serializer = BranchSettingsSerializer(settings_obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class ClinicDomainListCreateView(APIView):
    """
    List and register custom domains or platform subdomains for a clinic.
    """
    permission_classes = [IsAuthenticated]

    def get_clinic(self, clinic_id, user):
        clinic = get_object_or_404(Clinic, pk=clinic_id)
        if not check_clinic_access(user, clinic):
            self.permission_denied(self.request, message="You do not have permission to manage this clinic's domains.")
        return clinic

    @extend_schema(
        summary="List Clinic Custom Domains",
        responses={200: ClinicDomainSerializer(many=True)},
    )
    def get(self, request, clinic_id):
        clinic = self.get_clinic(clinic_id, request.user)
        domains = clinic.custom_domains.all().order_by("-created_at")
        return Response(ClinicDomainSerializer(domains, many=True).data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Add Custom Domain or Subdomain",
        request=ClinicDomainCreateSerializer,
        responses={201: ClinicDomainSerializer},
    )
    def post(self, request, clinic_id):
        clinic = self.get_clinic(clinic_id, request.user)
        serializer = ClinicDomainCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            domain = DomainService.add_domain(
                clinic=clinic,
                domain_name=serializer.validated_data["domain_name"],
                is_subdomain=serializer.validated_data.get("is_subdomain", False),
                user=request.user,
            )
            return Response(ClinicDomainSerializer(domain).data, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            return Response(
                {"error": e.message_dict if hasattr(e, "message_dict") else str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class ClinicDomainVerifyView(APIView):
    """
    Trigger DNS verification challenge for a custom domain.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Verify Custom Domain DNS",
        responses={200: OpenApiResponse(description="Domain verification status")},
    )
    def post(self, request, clinic_id, domain_id):
        clinic = get_object_or_404(Clinic, pk=clinic_id)
        if not check_clinic_access(request.user, clinic):
            self.permission_denied(request, message="You do not have permission to verify domains for this clinic.")

        domain = get_object_or_404(ClinicDomain, pk=domain_id, clinic=clinic)
        success, message = DomainService.verify_domain(domain, request.user)

        return Response(
            {
                "success": success,
                "message": message,
                "domain": ClinicDomainSerializer(domain).data,
            },
            status=status.HTTP_200_OK if success else status.HTTP_400_BAD_REQUEST,
        )


class ClinicDomainDeleteView(APIView):
    """
    Deletes a custom domain from a clinic branch.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Delete Custom Domain",
        responses={204: None},
    )
    def delete(self, request, clinic_id, domain_id):
        clinic = get_object_or_404(Clinic, pk=clinic_id)
        if not check_clinic_access(request.user, clinic):
            self.permission_denied(request, message="You do not have permission to delete domains for this clinic.")

        domain = get_object_or_404(ClinicDomain, pk=domain_id, clinic=clinic)
        domain.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class BranchAnalyticsView(APIView):
    """
    Returns branch-level performance, utilization, and revenue statistics.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Retrieve Branch Analytics",
        responses={200: OpenApiResponse(description="Branch analytics summary")},
    )
    def get(self, request, clinic_id):
        clinic = get_object_or_404(Clinic, pk=clinic_id)
        if not check_clinic_access(request.user, clinic):
            self.permission_denied(request, message="You do not have permission to view analytics for this branch.")

        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")

        stats = BranchAnalyticsService.get_branch_analytics(clinic, start_date=start_date, end_date=end_date)
        return Response(stats, status=status.HTTP_200_OK)


class BranchApprovalAuditListView(APIView):
    """
    Returns the audit timeline of review and status actions for a branch.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="List Branch Approval Audits",
        responses={200: BranchApprovalAuditSerializer(many=True)},
    )
    def get(self, request, clinic_id):
        clinic = get_object_or_404(Clinic, pk=clinic_id)
        if not check_clinic_access(request.user, clinic):
            self.permission_denied(request, message="You do not have permission to view audits for this branch.")

        audits = clinic.approval_audits.all().order_by("-created_at")
        return Response(BranchApprovalAuditSerializer(audits, many=True).data, status=status.HTTP_200_OK)
