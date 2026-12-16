import { createBrowserRouter } from "react-router-dom";
import PublicLayout from "@/layouts/PublicLayout";
import AuthLayout from "@/layouts/AuthLayout";
import DashboardLayout from "@/layouts/DashboardLayout";

import HomePage from "@/pages/HomePage";
import LoginPage from "@/pages/LoginPage";
import RegisterPage from "@/pages/RegisterPage";
import VerifyEmailPage from "@/pages/VerifyEmailPage";
import ForgotPasswordPage from "@/pages/ForgotPasswordPage";
import ResetPasswordPage from "@/pages/ResetPasswordPage";

import ClinicPage from "@/pages/ClinicPage";
import ClinicRegisterPage from "@/pages/clinic/ClinicRegisterPage";
import MyClinicsPage from "@/pages/clinic/MyClinicsPage";
import ClinicDetailPage from "@/pages/clinic/ClinicDetailPage";
import { ClinicAppointmentsPage } from "@/pages/clinic/ClinicAppointmentsPage";
import { ClinicCalendarPage } from "@/pages/clinic/ClinicCalendarPage";
import { ClinicDoctorsPage } from "@/pages/clinic/ClinicDoctorsPage";
import { ClinicStaffPage } from "@/pages/clinic/ClinicStaffPage";
import { ClinicFinancePage } from "@/pages/clinic/ClinicFinancePage";
import { ClinicSettingsPage } from "@/pages/clinic/ClinicSettingsPage";
import { ClinicSubscriptionPage } from "@/pages/clinic/ClinicSubscriptionPage";
import OrganizationOverviewPage from "@/pages/clinic/OrganizationOverviewPage";
import BranchManagementPage from "@/pages/clinic/BranchManagementPage";
import BranchBrandingPage from "@/pages/clinic/BranchBrandingPage";
import BranchDomainsPage from "@/pages/clinic/BranchDomainsPage";
import { ClinicProvider } from "@/features/clinicOperations";
import DoctorPage from "@/pages/DoctorPage";
import DoctorProfilePage from "@/pages/doctor/DoctorProfilePage";
import DoctorVerificationPage from "@/pages/doctor/DoctorVerificationPage";
import DoctorClinicsPage from "@/pages/doctor/DoctorClinicsPage";
import DoctorSchedulesPage from "@/pages/doctor/DoctorSchedulesPage";
import DoctorAppointmentsPage from "@/pages/doctor/DoctorAppointmentsPage";
import DoctorAppointmentDetailPage from "@/pages/doctor/DoctorAppointmentDetailPage";
import DoctorTimeOffPage from "@/pages/doctor/DoctorTimeOffPage";
import DoctorEarningsPage from "@/pages/doctor/DoctorEarningsPage";
import DoctorSettingsPage from "@/pages/doctor/DoctorSettingsPage";
import PatientPage from "@/pages/PatientPage";
import AdminPage from "@/pages/AdminPage";
import AdminClinicsPage from "@/pages/admin/AdminClinicsPage";
import AdminClinicDetailPage from "@/pages/admin/AdminClinicDetailPage";
import AdminDoctorsPage from "@/pages/admin/AdminDoctorsPage";
import AdminDoctorDetailPage from "@/pages/admin/AdminDoctorDetailPage";
import AdminUsersPage from "@/pages/admin/AdminUsersPage";
import AdminAppointmentsPage from "@/pages/admin/AdminAppointmentsPage";
import AdminFinancePage from "@/pages/admin/AdminFinancePage";
import AdminCommissionSettingsPage from "@/pages/admin/AdminCommissionSettingsPage";
import AdminAuditLogsPage from "@/pages/admin/AdminAuditLogsPage";
import AdminSubscriptionsPage from "@/pages/admin/AdminSubscriptionsPage";

import { ProtectedRoute } from "@/features/auth";

import DoctorSearchPage from "@/pages/discovery/DoctorSearchPage";
import DoctorDetailPage from "@/pages/discovery/DoctorDetailPage";
import ClinicSearchPage from "@/pages/discovery/ClinicSearchPage";
import PublicClinicDetailPage from "@/pages/discovery/PublicClinicDetailPage";

import AppointmentDetailPage from "@/pages/appointments/AppointmentDetailPage";
import PatientAppointmentsPage from "@/pages/appointments/PatientAppointmentsPage";
import PatientReviewsPage from "@/pages/patient/PatientReviewsPage";
import { SavedDoctorsPage } from "@/pages/patient/SavedDoctorsPage";
import { PatientProfilePage } from "@/pages/patient/PatientProfilePage";
import { PatientSettingsPage } from "@/pages/patient/PatientSettingsPage";
import { PatientCalendarPage } from "@/pages/patient/PatientCalendarPage";
import DoctorReviewsPage from "@/pages/doctor/DoctorReviewsPage";
import ClinicReviewsPage from "@/pages/clinic/ClinicReviewsPage";
import AdminReviewsPage from "@/pages/admin/AdminReviewsPage";
import NotificationsPage from "@/pages/NotificationsPage";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <PublicLayout />,
    children: [
      {
        index: true,
        element: <HomePage />,
      },
      {
        path: "doctors",
        element: <DoctorSearchPage />,
      },
      {
        path: "doctors/:doctorId",
        element: <DoctorDetailPage />,
      },
      {
        path: "clinics",
        element: <ClinicSearchPage />,
      },
      {
        path: "clinics/:clinicId",
        element: <PublicClinicDetailPage />,
      },
      {
        path: "appointments/:appointmentId",
        element: <AppointmentDetailPage />,
      },
      {
        path: "my-appointments",
        element: (
          <ProtectedRoute allowedRoles={["PATIENT"]}>
            <PatientAppointmentsPage />
          </ProtectedRoute>
        ),
      },
      {
        path: "notifications",
        element: (
          <ProtectedRoute>
            <NotificationsPage />
          </ProtectedRoute>
        ),
      },
    ],
  },
  {
    element: <AuthLayout />,
    children: [
      {
        path: "login",
        element: <LoginPage />,
      },
      {
        path: "register",
        element: <RegisterPage />,
      },
      {
        path: "verify-email",
        element: <VerifyEmailPage />,
      },
      {
        path: "forgot-password",
        element: <ForgotPasswordPage />,
      },
      {
        path: "reset-password",
        element: <ResetPasswordPage />,
      },
    ],
  },
  {
    path: "clinic",
    element: (
      <ProtectedRoute allowedRoles={["CLINIC_OWNER", "STAFF"]}>
        <ClinicProvider>
          <DashboardLayout roleTitle="Clinic SaaS Portal" />
        </ClinicProvider>
      </ProtectedRoute>
    ),
    children: [
      {
        index: true,
        element: <ClinicPage />,
      },
      {
        path: "dashboard",
        element: <ClinicPage />,
      },
      {
        path: "appointments",
        element: <ClinicAppointmentsPage />,
      },
      {
        path: "calendar",
        element: <ClinicCalendarPage />,
      },
      {
        path: "doctors",
        element: <ClinicDoctorsPage />,
      },
      {
        path: "staff",
        element: <ClinicStaffPage />,
      },
      {
        path: "finance",
        element: <ClinicFinancePage />,
      },
      {
        path: "subscription",
        element: <ClinicSubscriptionPage />,
      },
      {
        path: "organizations",
        element: <OrganizationOverviewPage />,
      },
      {
        path: "branches",
        element: <BranchManagementPage />,
      },
      {
        path: "branding",
        element: <BranchBrandingPage />,
      },
      {
        path: "domains",
        element: <BranchDomainsPage />,
      },
      {
        path: "settings",
        element: <ClinicSettingsPage />,
      },
      {
        path: "register",
        element: <ClinicRegisterPage />,
      },
      {
        path: "my-clinics",
        element: <MyClinicsPage />,
      },
      {
        path: "my-clinics/:id",
        element: <ClinicDetailPage />,
      },
      {
        path: "reviews",
        element: <ClinicReviewsPage />,
      },
    ],
  },
  {
    path: "doctor",
    element: (
      <ProtectedRoute allowedRoles={["DOCTOR"]}>
        <DashboardLayout roleTitle="Doctor Practice Suite" />
      </ProtectedRoute>
    ),
    children: [
      {
        index: true,
        element: <DoctorPage />,
      },
      {
        path: "appointments",
        element: <DoctorAppointmentsPage />,
      },
      {
        path: "appointments/:appointmentId",
        element: <DoctorAppointmentDetailPage />,
      },
      {
        path: "profile",
        element: <DoctorProfilePage />,
      },
      {
        path: "verification",
        element: <DoctorVerificationPage />,
      },
      {
        path: "clinics",
        element: <DoctorClinicsPage />,
      },
      {
        path: "schedules",
        element: <DoctorSchedulesPage />,
      },
      {
        path: "time-off",
        element: <DoctorTimeOffPage />,
      },
      {
        path: "earnings",
        element: <DoctorEarningsPage />,
      },
      {
        path: "reviews",
        element: <DoctorReviewsPage />,
      },
      {
        path: "notifications",
        element: <NotificationsPage />,
      },
      {
        path: "settings",
        element: <DoctorSettingsPage />,
      },
    ],
  },
  {
    path: "patient",
    element: (
      <ProtectedRoute allowedRoles={["PATIENT"]}>
        <DashboardLayout roleTitle="Patient Portal" />
      </ProtectedRoute>
    ),
    children: [
      {
        index: true,
        element: <PatientPage />,
      },
      {
        path: "appointments",
        element: <PatientAppointmentsPage />,
      },
      {
        path: "calendar",
        element: <PatientCalendarPage />,
      },
      {
        path: "favorites",
        element: <SavedDoctorsPage />,
      },
      {
        path: "reviews",
        element: <PatientReviewsPage />,
      },
      {
        path: "profile",
        element: <PatientProfilePage />,
      },
      {
        path: "settings",
        element: <PatientSettingsPage />,
      },
    ],
  },
  {
    path: "admin",
    element: (
      <ProtectedRoute allowedRoles={["SUPER_ADMIN"]}>
        <DashboardLayout roleTitle="Super Admin Controls" />
      </ProtectedRoute>
    ),
    children: [
      {
        index: true,
        element: <AdminPage />,
      },
      {
        path: "dashboard",
        element: <AdminPage />,
      },
      {
        path: "clinics",
        element: <AdminClinicsPage />,
      },
      {
        path: "clinics/:id",
        element: <AdminClinicDetailPage />,
      },
      {
        path: "doctors",
        element: <AdminDoctorsPage />,
      },
      {
        path: "doctors/:id",
        element: <AdminDoctorDetailPage />,
      },
      {
        path: "users",
        element: <AdminUsersPage />,
      },
      {
        path: "appointments",
        element: <AdminAppointmentsPage />,
      },
      {
        path: "finance",
        element: <AdminFinancePage />,
      },
      {
        path: "settings/commission",
        element: <AdminCommissionSettingsPage />,
      },
      {
        path: "subscriptions",
        element: <AdminSubscriptionsPage />,
      },
      {
        path: "reviews",
        element: <AdminReviewsPage />,
      },
      {
        path: "audit-logs",
        element: <AdminAuditLogsPage />,
      },
    ],
  },
]);

export default router;
