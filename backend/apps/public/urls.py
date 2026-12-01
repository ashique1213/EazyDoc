from django.urls import path

from .views import (
    PublicCityListView,
    PublicClinicDetailView,
    PublicClinicSearchView,
    PublicDoctorAvailabilityView,
    PublicDoctorDetailView,
    PublicDoctorSearchView,
    PublicSpecializationListView,
)
from apps.reviews.views import (
    PublicBranchRatingSummaryView,
    PublicBranchReviewsListView,
    PublicClinicRatingSummaryView,
    PublicClinicReviewsListView,
    PublicDoctorRatingSummaryView,
    PublicDoctorReviewsListView,
)

app_name = "public"

urlpatterns = [
    # Public Doctor Search & Profile
    path("doctors/", PublicDoctorSearchView.as_view(), name="doctor-search"),
    path("doctors/<uuid:doctor_id>/", PublicDoctorDetailView.as_view(), name="doctor-detail"),
    path("doctors/<uuid:doctor_id>/reviews/", PublicDoctorReviewsListView.as_view(), name="public-doctor-reviews"),
    path("doctors/<uuid:doctor_id>/rating/", PublicDoctorRatingSummaryView.as_view(), name="public-doctor-rating"),
    # Public Clinic Search & Profile
    path("clinics/", PublicClinicSearchView.as_view(), name="clinic-search"),
    path("clinics/<str:clinic_id>/", PublicClinicDetailView.as_view(), name="clinic-detail"),
    path("clinics/<uuid:clinic_id>/reviews/", PublicClinicReviewsListView.as_view(), name="public-clinic-reviews"),
    path("clinics/<uuid:clinic_id>/rating/", PublicClinicRatingSummaryView.as_view(), name="public-clinic-rating"),
    # Public Branch Reviews & Rating
    path("branches/<uuid:branch_id>/reviews/", PublicBranchReviewsListView.as_view(), name="public-branch-reviews"),
    path("branches/<uuid:branch_id>/rating/", PublicBranchRatingSummaryView.as_view(), name="public-branch-rating"),
    # Public Availability Slots
    path(
        "clinics/<uuid:clinic_id>/doctors/<uuid:doctor_id>/availability/",
        PublicDoctorAvailabilityView.as_view(),
        name="doctor-availability",
    ),
    # Public Catalogs for Filter Selectors
    path("specializations/", PublicSpecializationListView.as_view(), name="specialization-list"),
    path("cities/", PublicCityListView.as_view(), name="city-list"),
]
