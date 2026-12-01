from django.urls import path
from .admin_views import (
    AdminReportListView,
    AdminReportResolveView,
    AdminReviewAuditLogListView,
    AdminReviewListView,
    AdminReviewModerateView,
)

app_name = "admin-reviews"

urlpatterns = [
    path("reviews/", AdminReviewListView.as_view(), name="admin-review-list"),
    path("reviews/<uuid:review_id>/moderate/", AdminReviewModerateView.as_view(), name="admin-review-moderate"),
    path("reviews/<uuid:review_id>/audit-logs/", AdminReviewAuditLogListView.as_view(), name="admin-review-audit-logs"),
    path("reports/", AdminReportListView.as_view(), name="admin-report-list"),
    path("reports/<uuid:report_id>/resolve/", AdminReportResolveView.as_view(), name="admin-report-resolve"),
]
