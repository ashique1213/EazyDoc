from django.urls import path
from .views import (
    PatientAccountDataExportView,
    PatientAccountDeletionRequestView,
    PatientActivityListView,
    PatientAppointmentCalendarView,
    PatientAppointmentDetailView,
    PatientAppointmentReceiptView,
    PatientAppointmentsListView,
    PatientChangePasswordView,
    PatientDashboardView,
    PatientFavoriteDoctorListView,
    PatientFavoriteDoctorModifyView,
    PatientProfileImageUploadView,
    PatientProfileView,
    PatientSettingsView,
)

app_name = "patients"

urlpatterns = [
    # Dashboard & Activity
    path("dashboard/", PatientDashboardView.as_view(), name="patient-dashboard"),
    path("activity/", PatientActivityListView.as_view(), name="patient-activity"),

    # Appointment Self-Service & Calendar & Receipts
    path("appointments/", PatientAppointmentsListView.as_view(), name="patient-appointments"),
    path("appointments/calendar/", PatientAppointmentCalendarView.as_view(), name="patient-appointments-calendar"),
    path("appointments/<uuid:appointment_id>/", PatientAppointmentDetailView.as_view(), name="patient-appointment-detail"),
    path("appointments/<uuid:appointment_id>/receipt/", PatientAppointmentReceiptView.as_view(), name="patient-appointment-receipt"),

    # Saved Doctors / Favorites
    path("favorites/", PatientFavoriteDoctorListView.as_view(), name="patient-favorites-list"),
    path("favorites/<uuid:doctor_id>/", PatientFavoriteDoctorModifyView.as_view(), name="patient-favorite-modify"),

    # Profile & Settings & Privacy
    path("profile/", PatientProfileView.as_view(), name="patient-profile"),
    path("profile/image/", PatientProfileImageUploadView.as_view(), name="patient-profile-image"),
    path("settings/", PatientSettingsView.as_view(), name="patient-settings"),
    path("settings/change-password/", PatientChangePasswordView.as_view(), name="patient-change-password"),
    path("account/export/", PatientAccountDataExportView.as_view(), name="patient-account-export"),
    path("account/deletion-request/", PatientAccountDeletionRequestView.as_view(), name="patient-account-deletion"),
]
