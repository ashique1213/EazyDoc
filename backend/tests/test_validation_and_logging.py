import logging
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.doctors.models import Doctor, DoctorVerificationStatus
from config.logging import SensitiveDataFilter

User = get_user_model()


class ProjectValidationAndLoggingTestCase(APITestCase):
    """
    Verifies project-wide input/query parameter validation and structured request/redaction logging:
    - Malformed integer query parameters (days, page, page_size, limit) return HTTP 400 instead of 500
    - Malformed UUID and inverted date_from/date_to query params return HTTP 400 cleanly
    - Patient and Doctor profile serializers enforce domain bounds and reject invalid payloads
    - RequestIDMiddleware attaches X-Request-ID and emits logs under `apps.requests`
    - SensitiveDataFilter scrubs passwords, tokens, and secrets before emission
    """

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="secadmin@eazydoc.test",
            password="password123",
            first_name="Sec",
            last_name="Admin",
            role="SUPER_ADMIN",
        )
        self.patient = User.objects.create_user(
            email="valpatient@eazydoc.test",
            password="password123",
            first_name="Val",
            last_name="Patient",
            role="PATIENT",
        )
        self.doc_user = User.objects.create_user(
            email="valdoc@eazydoc.test",
            password="password123",
            first_name="Val",
            last_name="Doctor",
            role="DOCTOR",
        )
        self.doctor = Doctor.objects.create(
            user=self.doc_user,
            full_name="Val Doctor",
            specialization="General Medicine",
            qualifications="MBBS",
            registration_number="MMC-99100",
            registration_council="Maharashtra Medical Council",
            verification_status=DoctorVerificationStatus.VERIFIED,
            is_verified=True,
        )

    def test_malformed_query_params_return_400_instead_of_500(self):
        # Super Admin analytics & subscription endpoints
        self.client.force_authenticate(user=self.admin)

        r_days = self.client.get("/api/v1/admin/dashboard/appointments-trend/?days=notanint")
        self.assertEqual(r_days.status_code, status.HTTP_400_BAD_REQUEST)

        r_fin = self.client.get("/api/v1/admin/dashboard/financial-summary/?days=abc")
        self.assertEqual(r_fin.status_code, status.HTTP_400_BAD_REQUEST)

        r_admin_uuid = self.client.get("/api/v1/admin/dashboard/summary/?clinic_id=bad-uuid")
        self.assertEqual(r_admin_uuid.status_code, status.HTTP_400_BAD_REQUEST)

        r_sub_limit = self.client.get("/api/v1/admin/subscriptions/events/?limit=0")
        self.assertEqual(r_sub_limit.status_code, status.HTTP_400_BAD_REQUEST)

        # Patient endpoints
        self.client.force_authenticate(user=self.patient)
        r_pat_page = self.client.get("/api/v1/patients/activity/?page=xyz")
        self.assertEqual(r_pat_page.status_code, status.HTTP_400_BAD_REQUEST)

        r_pat_uuid = self.client.get("/api/v1/patients/appointments/?clinic_id=invalid-uuid")
        self.assertEqual(r_pat_uuid.status_code, status.HTTP_400_BAD_REQUEST)

        r_pat_dates = self.client.get(
            "/api/v1/patients/appointments/?date_from=2026-12-20&date_to=2026-12-10"
        )
        self.assertEqual(r_pat_dates.status_code, status.HTTP_400_BAD_REQUEST)

        # Doctor endpoints
        self.client.force_authenticate(user=self.doc_user)
        r_doc_uuid = self.client.get("/api/v1/doctors/me/dashboard/?clinic_id=invalid-uuid")
        self.assertEqual(r_doc_uuid.status_code, status.HTTP_400_BAD_REQUEST)

        r_doc_dates = self.client.get(
            "/api/v1/doctors/me/earnings/?date_from=2026-12-25&date_to=2026-12-01"
        )
        self.assertEqual(r_doc_dates.status_code, status.HTTP_400_BAD_REQUEST)

    def test_profile_serializer_validations(self):
        self.client.force_authenticate(user=self.patient)

        future_dob = (timezone.now().date() + timedelta(days=30)).isoformat()
        r_dob = self.client.patch("/api/v1/patients/profile/", {"date_of_birth": future_dob}, format="json")
        self.assertEqual(r_dob.status_code, status.HTTP_400_BAD_REQUEST)

        r_phone = self.client.patch("/api/v1/patients/profile/", {"phone": "not-a-phone"}, format="json")
        self.assertEqual(r_phone.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.force_authenticate(user=self.doc_user)
        r_exp = self.client.patch("/api/v1/doctors/me/profile/", {"years_of_experience": 99}, format="json")
        self.assertEqual(r_exp.status_code, status.HTTP_400_BAD_REQUEST)

        r_prefs = self.client.patch(
            "/api/v1/doctors/me/profile/",
            {"consultation_preferences": ["not", "a", "dict"]},
            format="json",
        )
        self.assertEqual(r_prefs.status_code, status.HTTP_400_BAD_REQUEST)

    def test_request_logger_and_sensitive_data_redaction(self):
        self.client.force_authenticate(user=self.patient)
        with self.assertLogs("apps.requests", level="INFO") as captured:
            resp = self.client.get("/api/v1/patients/dashboard/")

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(resp.has_header("X-Request-ID"))
        self.assertTrue(any("GET /api/v1/patients/dashboard/ -> 200" in line for line in captured.output))

        # Verify SensitiveDataFilter masks tokens & passwords
        filt = SensitiveDataFilter()
        record = logging.LogRecord(
            name="apps.security_test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Attempt login password=SuperSecret99 Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc",
            args=(),
            exc_info=None,
        )
        filt.filter(record)
        self.assertNotIn("SuperSecret99", record.msg)
        self.assertNotIn("eyJhbGciOiJIUzI1NiJ9", record.msg)
        self.assertIn("[REDACTED]", record.msg)
