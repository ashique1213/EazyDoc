from collections import defaultdict
from datetime import timedelta
from typing import Any, Dict, Optional
import pytz
from django.db.models import Avg, Count, Q
from apps.clinics.models import Clinic
from apps.reviews.models import PatientReview, ReviewReport, ReviewReportStatus, ReviewStatus
from apps.reviews.services import compute_rating_summary
from .date_range import DateRangeBounds


def _build_review_analytics_payload(
    base_qs,
    bounds: DateRangeBounds,
    include_moderation_counts: bool = True,
    reports_qs=None,
    doctor_limit: int = 20,
    branch_limit: int = 20,
) -> Dict[str, Any]:
    """
    Shared analytics builder for Super Admin and Clinic/Branch review analytics.
    Excludes non-published reviews from public average ratings and star distributions.
    """
    try:
        local_tz = pytz.timezone(bounds.timezone_str)
    except Exception:
        local_tz = pytz.timezone("Asia/Kolkata")

    period_qs = base_qs.filter(created_at__gte=bounds.start_dt, created_at__lte=bounds.end_dt)
    published_qs = period_qs.filter(status=ReviewStatus.PUBLISHED)

    # 1. Public rating summary (strictly PUBLISHED reviews)
    rating_summary = compute_rating_summary(published_qs)

    # 2. Response rate on published reviews
    total_pub = rating_summary["total_reviews"]
    responded = published_qs.filter(response__isnull=False).count()
    response_rate_pct = round((responded / total_pub) * 100, 1) if total_pub > 0 else 0.0

    # 3. Moderation counts (internal administrative visibility)
    moderation_counts = {}
    if include_moderation_counts:
        mod_agg = period_qs.aggregate(
            total=Count("id"),
            published=Count("id", filter=Q(status=ReviewStatus.PUBLISHED)),
            hidden=Count("id", filter=Q(status=ReviewStatus.HIDDEN)),
            flagged=Count("id", filter=Q(status=ReviewStatus.FLAGGED)),
            removed=Count("id", filter=Q(status=ReviewStatus.REMOVED)),
        )
        pending_reports = 0
        if reports_qs is not None:
            pending_reports = reports_qs.filter(
                status=ReviewReportStatus.PENDING,
                created_at__gte=bounds.start_dt,
                created_at__lte=bounds.end_dt,
            ).count()
        moderation_counts = {
            "total": mod_agg["total"] or 0,
            "published": mod_agg["published"] or 0,
            "hidden": mod_agg["hidden"] or 0,
            "flagged": mod_agg["flagged"] or 0,
            "removed": mod_agg["removed"] or 0,
            "pending_reports": pending_reports,
        }

    # 4. Daily trend (average rating & review count over time, strictly PUBLISHED)
    daily_buckets = defaultdict(list)
    for dt, rating in published_qs.values_list("created_at", "overall_rating"):
        local_date = dt.astimezone(local_tz).date().isoformat()
        daily_buckets[local_date].append(rating)

    daily_trend = []
    cursor = bounds.start_date
    while cursor <= bounds.end_date:
        key = cursor.isoformat()
        vals = daily_buckets.get(key, [])
        cnt = len(vals)
        avg = round(sum(vals) / cnt, 2) if cnt > 0 else 0.0
        daily_trend.append({
            "date": key,
            "review_count": cnt,
            "average_rating": avg,
        })
        cursor += timedelta(days=1)

    # 5. Doctor rating comparisons (PUBLISHED only)
    doc_rows = (
        published_qs.values("doctor_id", "doctor__full_name", "doctor__specialization")
        .annotate(
            average_rating=Avg("overall_rating"),
            review_count=Count("id"),
            responded_count=Count("id", filter=Q(response__isnull=False)),
        )
        .order_by("-average_rating", "-review_count")[:doctor_limit]
    )
    doctor_comparisons = [
        {
            "doctor_id": str(row["doctor_id"]),
            "doctor_name": row["doctor__full_name"],
            "specialization": row["doctor__specialization"],
            "average_rating": round(float(row["average_rating"]), 2) if row["average_rating"] is not None else 0.0,
            "review_count": row["review_count"],
            "response_rate_pct": (
                round((row["responded_count"] / row["review_count"]) * 100, 1)
                if row["review_count"] > 0
                else 0.0
            ),
        }
        for row in doc_rows
    ]

    # 6. Branch rating comparisons (PUBLISHED only)
    branch_rows = (
        published_qs.values("clinic_id", "clinic__name", "clinic__city", "clinic__branch_code")
        .annotate(
            average_rating=Avg("overall_rating"),
            review_count=Count("id"),
            responded_count=Count("id", filter=Q(response__isnull=False)),
        )
        .order_by("-average_rating", "-review_count")[:branch_limit]
    )
    branch_comparisons = [
        {
            "clinic_id": str(row["clinic_id"]),
            "clinic_name": row["clinic__name"],
            "city": row["clinic__city"],
            "branch_code": row["clinic__branch_code"],
            "average_rating": round(float(row["average_rating"]), 2) if row["average_rating"] is not None else 0.0,
            "review_count": row["review_count"],
            "response_rate_pct": (
                round((row["responded_count"] / row["review_count"]) * 100, 1)
                if row["review_count"] > 0
                else 0.0
            ),
        }
        for row in branch_rows
    ]

    return {
        "period": {
            "name": bounds.period,
            "start_date": bounds.start_date.isoformat(),
            "end_date": bounds.end_date.isoformat(),
            "days_count": bounds.days_count,
        },
        "summary": {
            **rating_summary,
            "responded_count": responded,
            "awaiting_response_count": max(0, total_pub - responded),
            "response_rate_pct": response_rate_pct,
        },
        "moderation": moderation_counts,
        "daily_trend": daily_trend,
        "doctor_comparisons": doctor_comparisons,
        "branch_comparisons": branch_comparisons,
    }


def get_admin_review_analytics(
    bounds: DateRangeBounds,
    clinic_id: Optional[str] = None,
    doctor_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Platform-wide review analytics for Super Admin."""
    qs = PatientReview.objects.all()
    reports_qs = ReviewReport.objects.all()

    if clinic_id:
        qs = qs.filter(clinic_id=clinic_id)
        reports_qs = reports_qs.filter(review__clinic_id=clinic_id)
    if doctor_id:
        qs = qs.filter(doctor_id=doctor_id)
        reports_qs = reports_qs.filter(review__doctor_id=doctor_id)

    return _build_review_analytics_payload(
        base_qs=qs,
        bounds=bounds,
        include_moderation_counts=True,
        reports_qs=reports_qs,
    )


def get_clinic_review_analytics(
    clinic: Clinic,
    bounds: DateRangeBounds,
    doctor_id: Optional[str] = None,
    include_org_branches: bool = False,
) -> Dict[str, Any]:
    """
    Tenant-isolated review analytics for a specific Clinic branch (or its organization branches).
    """
    if include_org_branches and clinic.organization_id:
        qs = PatientReview.objects.filter(
            Q(clinic__organization_id=clinic.organization_id) | Q(organization_id=clinic.organization_id)
        ).distinct()
        reports_qs = ReviewReport.objects.filter(
            Q(review__clinic__organization_id=clinic.organization_id)
            | Q(review__organization_id=clinic.organization_id)
        ).distinct()
    else:
        qs = PatientReview.objects.filter(clinic=clinic)
        reports_qs = ReviewReport.objects.filter(review__clinic=clinic)

    if doctor_id:
        qs = qs.filter(doctor_id=doctor_id)
        reports_qs = reports_qs.filter(review__doctor_id=doctor_id)

    return _build_review_analytics_payload(
        base_qs=qs,
        bounds=bounds,
        include_moderation_counts=True,
        reports_qs=reports_qs,
    )
