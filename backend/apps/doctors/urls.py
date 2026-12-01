from django.urls import path
from .views import (
    DoctorAcceptInvitationView,
    DoctorDocumentDeleteView,
    DoctorDocumentDownloadView,
    DoctorDocumentListCreateView,
    DoctorMeView,
    DoctorMyClinicInvitationsListView,
    DoctorMyClinicsListView,
    DoctorProfileCreateView,
    DoctorRegistrationLookupView,
    DoctorRejectInvitationView,
    DoctorSubmitVerificationView,
    SpecializationListView,
)
from apps.schedules.views import DoctorMasterScheduleView
from apps.appointments.views import (
    DoctorAppointmentReportUnavailabilityView,
    DoctorAppointmentsListView,
)
from apps.reviews.views import (
    PublicDoctorRatingSummaryView,
    PublicDoctorReviewsListView,
)

app_name = "doctors"

urlpatterns = [
    # Doctor Profile
    path("profile/", DoctorProfileCreateView.as_view(), name="doctor-profile-create"),
    path("me/", DoctorMeView.as_view(), name="doctor-me"),
    path("me/submit-verification/", DoctorSubmitVerificationView.as_view(), name="doctor-submit-verification"),
    # Documents
    path("me/documents/", DoctorDocumentListCreateView.as_view(), name="doctor-documents"),
    path("me/documents/<uuid:pk>/", DoctorDocumentDeleteView.as_view(), name="doctor-document-delete"),
    path("me/documents/<uuid:pk>/download/", DoctorDocumentDownloadView.as_view(), name="doctor-document-download"),
    # Doctor Clinic Association Endpoints
    path("me/clinics/", DoctorMyClinicsListView.as_view(), name="doctor-my-clinics"),
    path("me/clinic-invitations/", DoctorMyClinicInvitationsListView.as_view(), name="doctor-my-clinic-invitations"),
    path("me/clinic-invitations/<uuid:association_id>/accept/", DoctorAcceptInvitationView.as_view(), name="doctor-accept-invitation"),
    path("me/clinic-invitations/<uuid:association_id>/reject/", DoctorRejectInvitationView.as_view(), name="doctor-reject-invitation"),
    # Registration Lookup (for Clinic Owners)
    path("registration-lookup/", DoctorRegistrationLookupView.as_view(), name="doctor-registration-lookup"),
    # Specializations Catalog
    path("specializations/", SpecializationListView.as_view(), name="specializations-list"),
    # Doctor Multi-Clinic Master Schedule
    path("me/master-schedule/", DoctorMasterScheduleView.as_view(), name="doctor-master-schedule"),
    # Doctor Appointments
    path("me/appointments/", DoctorAppointmentsListView.as_view(), name="doctor-appointments"),
    path("me/appointments/<uuid:appointment_id>/report-unavailability/", DoctorAppointmentReportUnavailabilityView.as_view(), name="doctor-appointment-report-unavailability"),
    # Public Doctor Reviews & Ratings
    path("<uuid:doctor_id>/reviews/", PublicDoctorReviewsListView.as_view(), name="doctor-reviews"),
    path("<uuid:doctor_id>/rating/", PublicDoctorRatingSummaryView.as_view(), name="doctor-rating"),
]

