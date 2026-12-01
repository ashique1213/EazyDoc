import uuid
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAuthenticatedUser, IsSuperAdmin
from apps.public.pagination import StandardResultsSetPagination
from .models import PatientReview, ReviewAuditLog, ReviewReport, ReviewReportStatus, ReviewStatus
from .serializers import (
    AdminReviewSerializer,
    ReviewAuditLogSerializer,
    ReviewModerationSerializer,
    ReviewReportResolveSerializer,
    ReviewReportSerializer,
)
from .services import moderate_review, resolve_review_report


class AdminReviewListView(APIView):
    """
    GET /api/v1/admin/reviews/
    Lists all reviews across tenants with KPI overview cards, filtering, search, and sorting.
    """
    permission_classes = [IsAuthenticatedUser, IsSuperAdmin]
    pagination_class = StandardResultsSetPagination

    @extend_schema(
        summary="Admin List & Filter All Reviews",
        parameters=[
            OpenApiParameter(name="status", type=str, required=False),
            OpenApiParameter(name="rating", type=int, required=False),
            OpenApiParameter(name="clinic_id", type=str, required=False),
            OpenApiParameter(name="doctor_id", type=str, required=False),
            OpenApiParameter(name="reported_only", type=bool, required=False),
            OpenApiParameter(name="search", type=str, required=False),
            OpenApiParameter(name="ordering", type=str, required=False),
        ],
        responses={200: AdminReviewSerializer(many=True)},
    )
    def get(self, request):
        # Platform-wide KPIs
        kpi_agg = PatientReview.objects.aggregate(
            total_reviews=Count("id"),
            published_reviews=Count("id", filter=Q(status=ReviewStatus.PUBLISHED)),
            flagged_reviews=Count("id", filter=Q(status=ReviewStatus.FLAGGED)),
            hidden_reviews=Count("id", filter=Q(status=ReviewStatus.HIDDEN)),
            removed_reviews=Count("id", filter=Q(status=ReviewStatus.REMOVED)),
            avg_platform_rating=Avg("overall_rating", filter=Q(status=ReviewStatus.PUBLISHED)),
        )
        pending_reports_count = ReviewReport.objects.filter(status=ReviewReportStatus.PENDING).count()

        qs = (
            PatientReview.objects.select_related(
                "patient",
                "doctor",
                "clinic",
                "organization",
                "appointment",
                "response",
                "moderated_by",
            )
            .prefetch_related("reports", "reports__reported_by")
            .annotate(
                pending_reports_count=Count("reports", filter=Q(reports__status=ReviewReportStatus.PENDING), distinct=True),
                total_reports_count=Count("reports", distinct=True),
            )
        )

        status_param = (request.query_params.get("status") or "").strip().upper()
        if status_param and status_param in ReviewStatus.values:
            qs = qs.filter(status=status_param)

        rating = request.query_params.get("rating")
        if rating and str(rating).isdigit() and 1 <= int(rating) <= 5:
            qs = qs.filter(overall_rating=int(rating))

        clinic_id = request.query_params.get("clinic_id")
        if clinic_id:
            try:
                qs = qs.filter(clinic_id=uuid.UUID(str(clinic_id)))
            except ValueError:
                pass

        doctor_id = request.query_params.get("doctor_id")
        if doctor_id:
            try:
                qs = qs.filter(doctor_id=uuid.UUID(str(doctor_id)))
            except ValueError:
                pass

        if request.query_params.get("reported_only") in ("true", "1", "True"):
            qs = qs.filter(total_reports_count__gt=0)

        search = (request.query_params.get("search") or "").strip()[:100]
        if search:
            qs = qs.filter(
                Q(review_title__icontains=search)
                | Q(review_text__icontains=search)
                | Q(doctor__full_name__icontains=search)
                | Q(clinic__name__icontains=search)
                | Q(patient__email__icontains=search)
                | Q(patient__first_name__icontains=search)
            )

        ordering_param = (request.query_params.get("ordering") or "-created_at").strip().lower()
        order_map = {
            "-created_at": ["-created_at"],
            "created_at": ["created_at"],
            "-overall_rating": ["-overall_rating", "-created_at"],
            "overall_rating": ["overall_rating", "-created_at"],
            "-pending_reports": ["-pending_reports_count", "-created_at"],
        }
        qs = qs.order_by(*order_map.get(ordering_param, ["-created_at"]))

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = AdminReviewSerializer(page, many=True, context={"request": request})

        return Response(
            {
                "kpis": {
                    "total_reviews": kpi_agg["total_reviews"] or 0,
                    "published_reviews": kpi_agg["published_reviews"] or 0,
                    "flagged_reviews": kpi_agg["flagged_reviews"] or 0,
                    "hidden_reviews": kpi_agg["hidden_reviews"] or 0,
                    "removed_reviews": kpi_agg["removed_reviews"] or 0,
                    "pending_reports": pending_reports_count,
                    "average_platform_rating": (
                        round(float(kpi_agg["avg_platform_rating"]), 2)
                        if kpi_agg["avg_platform_rating"] is not None
                        else 0.0
                    ),
                },
                "count": paginator.page.paginator.count,
                "total_pages": paginator.page.paginator.num_pages,
                "current_page": paginator.page.number,
                "page_size": paginator.get_page_size(request),
                "next": paginator.get_next_link(),
                "previous": paginator.get_previous_link(),
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class AdminReviewModerateView(APIView):
    """
    PATCH /api/v1/admin/reviews/{review_id}/moderate/
    Applies Super Admin moderation status transition with mandatory reason and audit log.
    """
    permission_classes = [IsAuthenticatedUser, IsSuperAdmin]

    @extend_schema(
        summary="Moderate a Patient Review",
        request=ReviewModerationSerializer,
        responses={200: AdminReviewSerializer},
    )
    def patch(self, request, review_id):
        review = get_object_or_404(PatientReview, id=review_id)
        serializer = ReviewModerationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        moderated = moderate_review(
            admin_user=request.user,
            review=review,
            target_status=serializer.validated_data["status"],
            moderation_reason=serializer.validated_data["moderation_reason"],
            request=request,
        )
        # Annotate counts for response consistency
        annotated = (
            PatientReview.objects.select_related(
                "patient", "doctor", "clinic", "organization", "appointment", "response", "moderated_by"
            )
            .prefetch_related("reports", "reports__reported_by")
            .annotate(
                pending_reports_count=Count("reports", filter=Q(reports__status=ReviewReportStatus.PENDING), distinct=True),
                total_reports_count=Count("reports", distinct=True),
            )
            .get(id=moderated.id)
        )
        return Response(AdminReviewSerializer(annotated, context={"request": request}).data, status=status.HTTP_200_OK)


class AdminReviewAuditLogListView(APIView):
    """
    GET /api/v1/admin/reviews/{review_id}/audit-logs/
    Returns the immutable audit log trail for a review.
    """
    permission_classes = [IsAuthenticatedUser, IsSuperAdmin]

    @extend_schema(summary="Retrieve Review Audit Trail", responses={200: ReviewAuditLogSerializer(many=True)})
    def get(self, request, review_id):
        review = get_object_or_404(PatientReview, id=review_id)
        logs = ReviewAuditLog.objects.filter(review=review).select_related("actor").order_by("-created_at")
        return Response({"success": True, "data": ReviewAuditLogSerializer(logs, many=True).data}, status=status.HTTP_200_OK)


class AdminReportListView(APIView):
    """
    GET /api/v1/admin/reports/
    Lists review abuse/moderation reports across all clinics.
    """
    permission_classes = [IsAuthenticatedUser, IsSuperAdmin]
    pagination_class = StandardResultsSetPagination

    @extend_schema(summary="List Review Reports", responses={200: ReviewReportSerializer(many=True)})
    def get(self, request):
        qs = (
            ReviewReport.objects.select_related(
                "review", "review__doctor", "review__clinic", "reported_by", "reviewed_by"
            )
            .order_by("-created_at")
        )

        status_param = (request.query_params.get("status") or "").strip().upper()
        if status_param and status_param in ReviewReportStatus.values:
            qs = qs.filter(status=status_param)

        reason_param = (request.query_params.get("reason") or "").strip().upper()
        if reason_param:
            qs = qs.filter(reason=reason_param)

        search = (request.query_params.get("search") or "").strip()[:100]
        if search:
            qs = qs.filter(
                Q(description__icontains=search)
                | Q(review__review_text__icontains=search)
                | Q(review__doctor__full_name__icontains=search)
                | Q(review__clinic__name__icontains=search)
            )

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = ReviewReportSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)


class AdminReportResolveView(APIView):
    """
    PATCH /api/v1/admin/reports/{report_id}/resolve/
    Resolves a review report and optionally transitions the target review status.
    """
    permission_classes = [IsAuthenticatedUser, IsSuperAdmin]

    @extend_schema(
        summary="Resolve a Review Report",
        request=ReviewReportResolveSerializer,
        responses={200: ReviewReportSerializer},
    )
    def patch(self, request, report_id):
        report = get_object_or_404(ReviewReport, id=report_id)
        serializer = ReviewReportResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        resolved = resolve_review_report(
            admin_user=request.user,
            report=report,
            new_report_status=serializer.validated_data["status"],
            moderation_note=serializer.validated_data.get("moderation_note", ""),
            review_action=serializer.validated_data.get("review_action"),
            request=request,
        )
        return Response(ReviewReportSerializer(resolved, context={"request": request}).data, status=status.HTTP_200_OK)
