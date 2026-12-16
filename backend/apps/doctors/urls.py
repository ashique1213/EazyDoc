from django.urls import path
from .portal_views import (
    DoctorAppointmentCompleteView,
    DoctorAppointmentConfirmView,
    DoctorAppointmentDetailView,
    DoctorAppointmentNoShowView,
    DoctorAvailabilityCalendarView,
    DoctorDashboardView,
    DoctorEarningsBreakdownView,
    DoctorEarningsOverviewView,
    DoctorLeaveClinicView,
    DoctorPortalAppointmentsListView,
    DoctorPortalProfileView,
    DoctorPortalReviewResponseView,
    DoctorPortalReviewsListView,
    DoctorSchedulesOverviewView,
    DoctorTimeOffDetailView,
    DoctorTimeOffListCreateView,
)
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
from apps.appointments.views import DoctorAppointmentReportUnavailabilityView
from apps.reviews.views import (
    PublicDoctorRatingSummaryView,
    PublicDoctorReviewsListView,
)

app_name = "doctors"

urlpatterns = [
    # Doctor Profile & Portal Dashboard
    path("profile/", DoctorProfileCreateView.as_view(), name="doctor-profile-create"),
    path("me/", DoctorMeView.as_view(), name="doctor-me"),
    path("me/profile/", DoctorPortalProfileView.as_view(), name="doctor-portal-profile"),
    path("me/dashboard/", DoctorDashboardView.as_view(), name="doctor-dashboard"),
    path("me/submit-verification/", DoctorSubmitVerificationView.as_view(), name="doctor-submit-verification"),
    # Documents
    path("me/documents/", DoctorDocumentListCreateView.as_view(), name="doctor-documents"),
    path("me/documents/<uuid:pk>/", DoctorDocumentDeleteView.as_view(), name="doctor-document-delete"),
    path("me/documents/<uuid:pk>/download/", DoctorDocumentDownloadView.as_view(), name="doctor-document-download"),
    # Doctor Clinic Association Endpoints
    path("me/clinics/", DoctorMyClinicsListView.as_view(), name="doctor-my-clinics"),
    path("me/clinics/<uuid:association_id>/leave/", DoctorLeaveClinicView.as_view(), name="doctor-leave-clinic"),
    path("me/clinic-invitations/", DoctorMyClinicInvitationsListView.as_view(), name="doctor-my-clinic-invitations"),
    path("me/clinic-invitations/<uuid:association_id>/accept/", DoctorAcceptInvitationView.as_view(), name="doctor-accept-invitation"),
    path("me/clinic-invitations/<uuid:association_id>/reject/", DoctorRejectInvitationView.as_view(), name="doctor-reject-invitation"),
    # Registration Lookup (for Clinic Owners)
    path("registration-lookup/", DoctorRegistrationLookupView.as_view(), name="doctor-registration-lookup"),
    # Specializations Catalog
    path("specializations/", SpecializationListView.as_view(), name="specializations-list"),
    # Doctor Schedules, Availability Calendar & Time-Off
    path("me/master-schedule/", DoctorMasterScheduleView.as_view(), name="doctor-master-schedule"),
    path("me/schedules/", DoctorSchedulesOverviewView.as_view(), name="doctor-schedules-overview"),
    path("me/availability/", DoctorAvailabilityCalendarView.as_view(), name="doctor-availability-calendar"),
    path("me/time-off/", DoctorTimeOffListCreateView.as_view(), name="doctor-time-off-list-create"),
    path("me/time-off/<uuid:request_id>/", DoctorTimeOffDetailView.as_view(), name="doctor-time-off-detail"),
    # Doctor Appointments & Visit Workflow
    path("me/appointments/", DoctorPortalAppointmentsListView.as_view(), name="doctor-appointments"),
    path("me/appointments/<uuid:appointment_id>/", DoctorAppointmentDetailView.as_view(), name="doctor-appointment-detail"),
    path("me/appointments/<uuid:appointment_id>/confirm/", DoctorAppointmentConfirmView.as_view(), name="doctor-appointment-confirm"),
    path("me/appointments/<uuid:appointment_id>/complete/", DoctorAppointmentCompleteView.as_view(), name="doctor-appointment-complete"),
    path("me/appointments/<uuid:appointment_id>/no-show/", DoctorAppointmentNoShowView.as_view(), name="doctor-appointment-no-show"),
    path("me/appointments/<uuid:appointment_id>/report-unavailability/", DoctorAppointmentReportUnavailabilityView.as_view(), name="doctor-appointment-report-unavailability"),
    # Doctor Earnings & Financial Overview
    path("me/earnings/", DoctorEarningsOverviewView.as_view(), name="doctor-earnings-overview"),
    path("me/earnings/breakdown/", DoctorEarningsBreakdownView.as_view(), name="doctor-earnings-breakdown"),
    # Doctor Portal Reviews & Responses
    path("me/reviews/", DoctorPortalReviewsListView.as_view(), name="doctor-portal-reviews"),
    path("me/reviews/<uuid:review_id>/response/", DoctorPortalReviewResponseView.as_view(), name="doctor-portal-review-response"),
    # Public Doctor Reviews & Ratings
    path("<uuid:doctor_id>/reviews/", PublicDoctorReviewsListView.as_view(), name="doctor-reviews"),
    path("<uuid:doctor_id>/rating/", PublicDoctorRatingSummaryView.as_view(), name="doctor-rating"),
]

