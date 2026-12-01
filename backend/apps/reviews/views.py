import uuid
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserRole
from apps.accounts.permissions import (
    IsAuthenticatedUser,
    IsClinicOwner,
    IsDoctor,
    IsPatient,
)
from apps.clinics.models import Clinic, ClinicOrganization, ClinicStatus, DoctorClinic, DoctorClinicStatus
from apps.doctors.models import Doctor, DoctorVerificationStatus
from apps.public.pagination import StandardResultsSetPagination
from .models import PatientReview, ReviewReport, ReviewReportStatus, ReviewResponse, ReviewStatus
from .permissions import (
    CanRespondToReview,
    CanViewReviewDetail,
    IsReviewAuthorOrAdmin,
    user_owns_clinic_or_org,
)
from .serializers import (
    PatientReviewDetailSerializer,
    PublicReviewSerializer,
    ReviewCreateSerializer,
    ReviewReportCreateSerializer,
    ReviewReportSerializer,
    ReviewResponseInputSerializer,
    ReviewResponseSerializer,
    ReviewUpdateSerializer,
)
from .services import (
    compute_rating_summary,
    create_review,
    create_review_response,
    edit_review,
    edit_review_response,
    get_branch_rating_summary,
    get_clinic_or_organization_rating_payload,
    get_doctor_rating_summary,
    report_review,
)
from .throttling import (
    ReviewCreateRateThrottle,
    ReviewReportRateThrottle,
    ReviewResponseRateThrottle,
)


def _apply_review_filters_and_ordering(qs, query_params):
    """Applies shared rating filter, search, and deterministic sorting."""
    rating = query_params.get("rating")
    if rating and str(rating).isdigit():
        rating_int = int(rating)
        if 1 <= rating_int <= 5:
            qs = qs.filter(overall_rating=rating_int)

    awaiting_response = query_params.get("awaiting_response")
    if awaiting_response in ("true", "1", "True"):
        qs = qs.filter(response__isnull=True)
    elif awaiting_response in ("false", "0", "False"):
        qs = qs.filter(response__isnull=False)

    search = (query_params.get("search") or "").strip()[:100]
    if search:
        qs = qs.filter(
            Q(review_title__icontains=search)
            | Q(review_text__icontains=search)
            | Q(doctor__full_name__icontains=search)
            | Q(clinic__name__icontains=search)
        )

    ordering_param = (query_params.get("ordering") or "newest").strip().lower()
    ordering_map = {
        "newest": ["-created_at", "-id"],
        "-created_at": ["-created_at", "-id"],
        "oldest": ["created_at", "id"],
        "created_at": ["created_at", "id"],
        "highest": ["-overall_rating", "-created_at"],
        "-overall_rating": ["-overall_rating", "-created_at"],
        "lowest": ["overall_rating", "-created_at"],
        "overall_rating": ["overall_rating", "-created_at"],
    }
    order_fields = ordering_map.get(ordering_param, ["-created_at", "-id"])
    return qs.order_by(*order_fields)


class ReviewListCreateView(APIView):
    """
    POST /api/v1/reviews/
    Creates a verified patient review for a COMPLETED appointment.
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]
    throttle_classes = [ReviewCreateRateThrottle]

    @extend_schema(
        summary="Submit Verified Patient Review",
        request=ReviewCreateSerializer,
        responses={201: PatientReviewDetailSerializer},
    )
    def post(self, request):
        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        review = create_review(
            patient=request.user,
            appointment_id=data["appointment_id"],
            overall_rating=data["overall_rating"],
            review_text=data["review_text"],
            review_title=data.get("review_title", ""),
            communication_rating=data.get("communication_rating"),
            punctuality_rating=data.get("punctuality_rating"),
            service_rating=data.get("service_rating"),
            is_anonymous=data.get("is_anonymous", False),
            request=request,
        )
        out = PatientReviewDetailSerializer(review, context={"request": request})
        return Response(out.data, status=status.HTTP_201_CREATED)


class PatientMyReviewsView(APIView):
    """
    GET /api/v1/reviews/my-reviews/
    Lists all reviews authored by the authenticated patient.
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]
    pagination_class = StandardResultsSetPagination

    @extend_schema(
        summary="List Patient's Own Reviews",
        responses={200: PatientReviewDetailSerializer(many=True)},
    )
    def get(self, request):
        qs = (
            PatientReview.objects.filter(patient=request.user)
            .select_related("patient", "doctor", "clinic", "organization", "appointment", "response")
        )
        status_param = (request.query_params.get("status") or "").strip().upper()
        if status_param and status_param in ReviewStatus.values:
            qs = qs.filter(status=status_param)

        qs = _apply_review_filters_and_ordering(qs, request.query_params)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = PatientReviewDetailSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)


class ReviewDetailUpdateView(APIView):
    """
    GET /api/v1/reviews/{review_id}/ — View review details (authorized viewer or published)
    PATCH /api/v1/reviews/{review_id}/ — Edit eligible review (patient within edit window or Super Admin)
    """
    permission_classes = [IsAuthenticatedUser]

    def get_object(self, review_id):
        return get_object_or_404(
            PatientReview.objects.select_related(
                "patient", "doctor", "doctor__user", "clinic", "organization", "appointment", "response"
            ),
            id=review_id,
        )

    @extend_schema(summary="Retrieve Review Detail", responses={200: PatientReviewDetailSerializer})
    def get(self, request, review_id):
        review = self.get_object(review_id)
        perm = CanViewReviewDetail()
        if not perm.has_object_permission(request, self, review):
            raise PermissionDenied(perm.message)

        user = request.user
        is_privileged = (
            user.role == UserRole.SUPER_ADMIN
            or review.patient_id == user.id
            or (user.role == UserRole.DOCTOR and review.doctor.user_id == user.id)
            or user_owns_clinic_or_org(user, review.clinic)
        )
        if is_privileged:
            serializer = PatientReviewDetailSerializer(review, context={"request": request})
        else:
            serializer = PublicReviewSerializer(review, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Edit Patient Review",
        request=ReviewUpdateSerializer,
        responses={200: PatientReviewDetailSerializer},
    )
    def patch(self, request, review_id):
        review = self.get_object(review_id)
        perm = IsReviewAuthorOrAdmin()
        if not perm.has_object_permission(request, self, review):
            raise PermissionDenied(perm.message)

        serializer = ReviewUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        updated = edit_review(
            actor=request.user,
            review=review,
            data=serializer.validated_data,
            request=request,
        )
        out = PatientReviewDetailSerializer(updated, context={"request": request})
        return Response(out.data, status=status.HTTP_200_OK)


class ReviewReportView(APIView):
    """
    POST /api/v1/reviews/{review_id}/report/
    Reports a review for moderation inspection (duplicate reports prevented).
    """
    permission_classes = [IsAuthenticatedUser]
    throttle_classes = [ReviewReportRateThrottle]

    @extend_schema(
        summary="Report a Review",
        request=ReviewReportCreateSerializer,
        responses={201: ReviewReportSerializer},
    )
    def post(self, request, review_id):
        review = get_object_or_404(PatientReview, id=review_id)
        serializer = ReviewReportCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        report = report_review(
            actor=request.user,
            review=review,
            reason=serializer.validated_data["reason"],
            description=serializer.validated_data.get("description", ""),
            request=request,
        )
        out = ReviewReportSerializer(report, context={"request": request})
        return Response(out.data, status=status.HTTP_201_CREATED)


class ReviewResponseView(APIView):
    """
    POST /api/v1/reviews/{review_id}/response/ — Add official doctor/clinic response
    PATCH /api/v1/reviews/{review_id}/response/ — Edit official response (audited)
    """
    permission_classes = [IsAuthenticatedUser, CanRespondToReview]
    throttle_classes = [ReviewResponseRateThrottle]

    def get_review(self, review_id, request):
        review = get_object_or_404(
            PatientReview.objects.select_related("doctor", "doctor__user", "clinic", "organization"),
            id=review_id,
        )
        self.check_object_permissions(request, review)
        return review

    @extend_schema(
        summary="Create Review Response",
        request=ReviewResponseInputSerializer,
        responses={201: ReviewResponseSerializer},
    )
    def post(self, request, review_id):
        review = self.get_review(review_id, request)
        serializer = ReviewResponseInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        response_obj = create_review_response(
            actor=request.user,
            review=review,
            response_text=serializer.validated_data["response_text"],
            request=request,
        )
        return Response(ReviewResponseSerializer(response_obj).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        summary="Edit Review Response",
        request=ReviewResponseInputSerializer,
        responses={200: ReviewResponseSerializer},
    )
    def patch(self, request, review_id):
        review = self.get_review(review_id, request)
        serializer = ReviewResponseInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        response_obj = edit_review_response(
            actor=request.user,
            review=review,
            response_text=serializer.validated_data["response_text"],
            request=request,
        )
        return Response(ReviewResponseSerializer(response_obj).data, status=status.HTTP_200_OK)


class PublicDoctorReviewsListView(APIView):
    """
    GET /api/v1/doctors/{doctor_id}/reviews/
    Returns paginated PUBLISHED reviews for a doctor across clinics/branches.
    """
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination

    @extend_schema(
        summary="List Doctor Public Reviews",
        parameters=[
            OpenApiParameter(name="rating", type=int, required=False),
            OpenApiParameter(name="clinic_id", type=str, required=False),
            OpenApiParameter(name="ordering", type=str, required=False),
        ],
        responses={200: PublicReviewSerializer(many=True)},
    )
    def get(self, request, doctor_id):
        doctor = get_object_or_404(Doctor, id=doctor_id)
        qs = (
            PatientReview.objects.filter(
                doctor=doctor,
                status=ReviewStatus.PUBLISHED,
            )
            .select_related("patient", "doctor", "clinic", "organization", "response")
        )

        clinic_id = request.query_params.get("clinic_id")
        if clinic_id:
            try:
                qs = qs.filter(clinic_id=uuid.UUID(str(clinic_id)))
            except ValueError:
                pass

        qs = _apply_review_filters_and_ordering(qs, request.query_params)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = PublicReviewSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)


class PublicDoctorRatingSummaryView(APIView):
    """
    GET /api/v1/doctors/{doctor_id}/rating/
    Returns aggregate rating and distribution for a doctor using PUBLISHED reviews only.
    """
    permission_classes = [AllowAny]

    @extend_schema(summary="Retrieve Doctor Rating Summary", responses={200: dict})
    def get(self, request, doctor_id):
        doctor = get_object_or_404(Doctor, id=doctor_id)
        summary = get_doctor_rating_summary(doctor.id)
        summary["doctor_name"] = doctor.full_name
        return Response({"success": True, "data": summary}, status=status.HTTP_200_OK)


class PublicClinicReviewsListView(APIView):
    """
    GET /api/v1/clinics/{clinic_id}/reviews/
    Accepts either a Clinic (branch) UUID or a ClinicOrganization UUID.
    Returns PUBLISHED reviews cleanly annotated with branch and organization metadata.
    """
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination

    @extend_schema(summary="List Clinic or Organization Public Reviews", responses={200: PublicReviewSerializer(many=True)})
    def get(self, request, clinic_id):
        qs = PatientReview.objects.filter(status=ReviewStatus.PUBLISHED).select_related(
            "patient", "doctor", "clinic", "organization", "response"
        )

        clinic = Clinic.objects.filter(id=clinic_id).first()
        if clinic:
            qs = qs.filter(clinic_id=clinic.id)
        else:
            org = get_object_or_404(ClinicOrganization, id=clinic_id)
            qs = qs.filter(Q(clinic__organization_id=org.id) | Q(organization_id=org.id)).distinct()
            branch_id = request.query_params.get("branch_id")
            if branch_id:
                try:
                    qs = qs.filter(clinic_id=uuid.UUID(str(branch_id)))
                except ValueError:
                    pass

        doctor_id = request.query_params.get("doctor_id")
        if doctor_id:
            try:
                qs = qs.filter(doctor_id=uuid.UUID(str(doctor_id)))
            except ValueError:
                pass

        qs = _apply_review_filters_and_ordering(qs, request.query_params)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = PublicReviewSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)


class PublicClinicRatingSummaryView(APIView):
    """
    GET /api/v1/clinics/{clinic_id}/rating/
    Accepts Clinic (branch) UUID or ClinicOrganization UUID and separates branch vs org rating.
    """
    permission_classes = [AllowAny]

    @extend_schema(summary="Retrieve Clinic or Organization Rating Summary", responses={200: dict})
    def get(self, request, clinic_id):
        payload = get_clinic_or_organization_rating_payload(clinic_id)
        return Response({"success": True, "data": payload}, status=status.HTTP_200_OK)


class PublicBranchReviewsListView(APIView):
    """
    GET /api/v1/branches/{branch_id}/reviews/
    Strictly returns PUBLISHED reviews for the specified Clinic branch.
    """
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination

    @extend_schema(summary="List Branch Public Reviews", responses={200: PublicReviewSerializer(many=True)})
    def get(self, request, branch_id):
        branch = get_object_or_404(Clinic, id=branch_id)
        qs = (
            PatientReview.objects.filter(clinic=branch, status=ReviewStatus.PUBLISHED)
            .select_related("patient", "doctor", "clinic", "organization", "response")
        )
        doctor_id = request.query_params.get("doctor_id")
        if doctor_id:
            try:
                qs = qs.filter(doctor_id=uuid.UUID(str(doctor_id)))
            except ValueError:
                pass

        qs = _apply_review_filters_and_ordering(qs, request.query_params)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = PublicReviewSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)


class PublicBranchRatingSummaryView(APIView):
    """
    GET /api/v1/branches/{branch_id}/rating/
    Strictly returns rating summary for a single Clinic branch.
    """
    permission_classes = [AllowAny]

    @extend_schema(summary="Retrieve Branch Rating Summary", responses={200: dict})
    def get(self, request, branch_id):
        branch = get_object_or_404(Clinic.objects.select_related("organization"), id=branch_id)
        summary = get_branch_rating_summary(branch.id)
        summary["clinic_name"] = branch.name
        summary["branch_code"] = branch.branch_code
        summary["organization_id"] = str(branch.organization_id) if branch.organization_id else None
        summary["organization_name"] = branch.organization.name if branch.organization else None
        return Response({"success": True, "data": summary}, status=status.HTTP_200_OK)


class DoctorReviewDashboardView(APIView):
    """
    GET /api/v1/reviews/doctor-dashboard/
    Authenticated dashboard view for Doctors to track their ratings, response rate,
    awaiting responses, and reply to patient reviews.
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]
    pagination_class = StandardResultsSetPagination

    @extend_schema(summary="Doctor Review Management Dashboard", responses={200: dict})
    def get(self, request):
        doctor = getattr(request.user, "doctor_profile", None)
        if not doctor:
            raise NotFound(_("Doctor profile not found."))

        base_qs = (
            PatientReview.objects.filter(doctor=doctor, status__in=[ReviewStatus.PUBLISHED, ReviewStatus.FLAGGED])
            .select_related("patient", "doctor", "clinic", "organization", "appointment", "response")
        )

        published_qs = PatientReview.objects.filter(doctor=doctor, status=ReviewStatus.PUBLISHED)
        rating_summary = compute_rating_summary(published_qs)
        total_published = rating_summary["total_reviews"]
        responded_count = published_qs.filter(response__isnull=False).count()
        awaiting_count = max(0, total_published - responded_count)
        response_rate = round((responded_count / total_published) * 100, 1) if total_published > 0 else 0.0

        # Clinic breakdown for multi-clinic doctor
        clinic_breakdown_rows = (
            published_qs.values("clinic_id", "clinic__name", "clinic__city")
            .annotate(average_rating=Avg("overall_rating"), total_reviews=Count("id"))
            .order_by("-total_reviews")
        )
        clinic_breakdown = [
            {
                "clinic_id": str(r["clinic_id"]),
                "clinic_name": r["clinic__name"],
                "city": r["clinic__city"],
                "average_rating": round(float(r["average_rating"]), 2) if r["average_rating"] is not None else 0.0,
                "total_reviews": r["total_reviews"],
            }
            for r in clinic_breakdown_rows
        ]

        filtered_qs = _apply_review_filters_and_ordering(base_qs, request.query_params)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(filtered_qs, request, view=self)
        reviews_data = PatientReviewDetailSerializer(page, many=True, context={"request": request}).data

        return Response(
            {
                "success": True,
                "summary": {
                    **rating_summary,
                    "responded_count": responded_count,
                    "awaiting_response_count": awaiting_count,
                    "response_rate_pct": response_rate,
                    "clinic_breakdown": clinic_breakdown,
                },
                "reviews": {
                    "count": paginator.page.paginator.count,
                    "total_pages": paginator.page.paginator.num_pages,
                    "current_page": paginator.page.number,
                    "page_size": paginator.get_page_size(request),
                    "results": reviews_data,
                },
            },
            status=status.HTTP_200_OK,
        )


class ClinicReviewDashboardView(APIView):
    """
    GET /api/v1/reviews/clinic-dashboard/<uuid:clinic_id>/
    Tenant-isolated dashboard for Clinic Owners (and authorized branch scope) showing:
    - Branch rating summary & organization-level summary (if linked)
    - Branch-wise rating comparison across owner's org branches
    - Doctor-wise rating comparison within this branch
    - Paginated reviews & response status
    - Clinic-scoped review reports
    """
    permission_classes = [IsAuthenticatedUser, IsClinicOwner]
    pagination_class = StandardResultsSetPagination

    @extend_schema(summary="Clinic Owner Review Management Dashboard", responses={200: dict})
    def get(self, request, clinic_id):
        clinic = get_object_or_404(Clinic.objects.select_related("organization"), id=clinic_id)
        if not user_owns_clinic_or_org(request.user, clinic):
            raise PermissionDenied(_("You do not have permission to view reviews for this clinic."))

        scope = (request.query_params.get("scope") or "branch").lower()
        if scope == "organization" and clinic.organization_id:
            scoped_reviews = PatientReview.objects.filter(
                Q(clinic__organization_id=clinic.organization_id) | Q(organization_id=clinic.organization_id),
                status__in=[ReviewStatus.PUBLISHED, ReviewStatus.FLAGGED],
            ).distinct()
            published_scoped = PatientReview.objects.filter(
                Q(clinic__organization_id=clinic.organization_id) | Q(organization_id=clinic.organization_id),
                status=ReviewStatus.PUBLISHED,
            ).distinct()
        else:
            scoped_reviews = PatientReview.objects.filter(
                clinic=clinic,
                status__in=[ReviewStatus.PUBLISHED, ReviewStatus.FLAGGED],
            )
            published_scoped = PatientReview.objects.filter(
                clinic=clinic,
                status=ReviewStatus.PUBLISHED,
            )

        scoped_reviews = scoped_reviews.select_related(
            "patient", "doctor", "clinic", "organization", "appointment", "response"
        )

        # Branch rating + Org rating
        branch_summary = get_branch_rating_summary(clinic.id)
        org_summary = None
        branch_comparison = []
        if clinic.organization_id:
            org_payload = get_clinic_or_organization_rating_payload(clinic.organization_id)
            org_summary = {
                "organization_id": str(clinic.organization_id),
                "organization_name": clinic.organization.name,
                "average_rating": org_payload["average_rating"],
                "total_reviews": org_payload["total_reviews"],
                "star_counts": org_payload["star_counts"],
            }
            branch_comparison = org_payload.get("branches", [])

        # Response rate on published reviews in scope
        total_pub = published_scoped.count()
        responded_count = published_scoped.filter(response__isnull=False).count()
        awaiting_count = max(0, total_pub - responded_count)
        response_rate = round((responded_count / total_pub) * 100, 1) if total_pub > 0 else 0.0

        # Doctor-wise ratings in scope
        doctor_rows = (
            published_scoped.values("doctor_id", "doctor__full_name", "doctor__specialization")
            .annotate(
                average_rating=Avg("overall_rating"),
                total_reviews=Count("id"),
                responded=Count("id", filter=Q(response__isnull=False)),
            )
            .order_by("-average_rating", "-total_reviews")
        )
        doctor_comparison = [
            {
                "doctor_id": str(r["doctor_id"]),
                "doctor_name": r["doctor__full_name"],
                "specialization": r["doctor__specialization"],
                "average_rating": round(float(r["average_rating"]), 2) if r["average_rating"] is not None else 0.0,
                "total_reviews": r["total_reviews"],
                "response_rate_pct": round((r["responded"] / r["total_reviews"]) * 100, 1) if r["total_reviews"] else 0.0,
            }
            for r in doctor_rows
        ]

        # Tenant-scoped reports
        if scope == "organization" and clinic.organization_id:
            reports_qs = ReviewReport.objects.filter(
                Q(review__clinic__organization_id=clinic.organization_id) | Q(review__organization_id=clinic.organization_id)
            )
        else:
            reports_qs = ReviewReport.objects.filter(review__clinic=clinic)

        reports_qs = reports_qs.select_related(
            "review", "review__doctor", "review__clinic", "reported_by"
        ).order_by("-created_at")[:20]

        reports_data = ReviewReportSerializer(reports_qs, many=True, context={"request": request}).data

        # Filter & paginate reviews
        doctor_filter = request.query_params.get("doctor_id")
        if doctor_filter:
            try:
                scoped_reviews = scoped_reviews.filter(doctor_id=uuid.UUID(str(doctor_filter)))
            except ValueError:
                pass

        filtered_qs = _apply_review_filters_and_ordering(scoped_reviews, request.query_params)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(filtered_qs, request, view=self)
        reviews_data = PatientReviewDetailSerializer(page, many=True, context={"request": request}).data

        return Response(
            {
                "success": True,
                "clinic": {
                    "id": str(clinic.id),
                    "name": clinic.name,
                    "branch_code": clinic.branch_code,
                    "organization_id": str(clinic.organization_id) if clinic.organization_id else None,
                    "organization_name": clinic.organization.name if clinic.organization else None,
                },
                "branch_rating": branch_summary,
                "organization_rating": org_summary,
                "response_metrics": {
                    "responded_count": responded_count,
                    "awaiting_response_count": awaiting_count,
                    "response_rate_pct": response_rate,
                },
                "branch_comparison": branch_comparison,
                "doctor_comparison": doctor_comparison,
                "reports": reports_data,
                "reviews": {
                    "count": paginator.page.paginator.count,
                    "total_pages": paginator.page.paginator.num_pages,
                    "current_page": paginator.page.number,
                    "page_size": paginator.get_page_size(request),
                    "results": reviews_data,
                },
            },
            status=status.HTTP_200_OK,
        )
