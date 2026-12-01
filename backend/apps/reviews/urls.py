from django.urls import path
from .views import (
    ClinicReviewDashboardView,
    DoctorReviewDashboardView,
    PatientMyReviewsView,
    ReviewDetailUpdateView,
    ReviewListCreateView,
    ReviewReportView,
    ReviewResponseView,
)

app_name = "reviews"

urlpatterns = [
    path("", ReviewListCreateView.as_view(), name="review-create"),
    path("my-reviews/", PatientMyReviewsView.as_view(), name="my-reviews"),
    path("doctor-dashboard/", DoctorReviewDashboardView.as_view(), name="doctor-review-dashboard"),
    path("clinic-dashboard/<uuid:clinic_id>/", ClinicReviewDashboardView.as_view(), name="clinic-review-dashboard"),
    path("<uuid:review_id>/", ReviewDetailUpdateView.as_view(), name="review-detail-update"),
    path("<uuid:review_id>/report/", ReviewReportView.as_view(), name="review-report"),
    path("<uuid:review_id>/response/", ReviewResponseView.as_view(), name="review-response"),
]
