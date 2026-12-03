import io
from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from apps.appointments.models import Appointment, AppointmentStatus
from apps.clinics.models import (
    Clinic,
    ClinicOrganization,
    ClinicStatus,
    DoctorClinic,
    DoctorClinicStatus,
)
from apps.doctors.models import Doctor, DoctorVerificationStatus
from apps.notifications.models import (
    Notification,
    NotificationPreference,
    NotificationType,
)
from apps.notifications.services import NotificationService
from apps.patients.models import (
    AccountDeletionRequest,
    DeletionRequestStatus,
    PatientFavoriteDoctor,
    PatientProfile,
    ReviewDisplayPreference,
)
from apps.payments.models import Payment, PaymentStatus
from apps.reviews.models import PatientReview, ReviewStatus
from apps.reviews.services import get_public_author_display

User = get_user_model()


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (64, 64), color=(15, 118, 110))
    img.save(buf, format="PNG")
    return buf.getvalue()


class PatientPortalSelfServiceTestCase(APITestCase):
    """
    Comprehensive test suite for Patient Portal Enhancements & Appointment Self-Service:
    - Dashboard KPIs, Recent Activity, cross-patient & role RBAC
    - Appointment filters, multi-timezone calendar feed, cutoff metadata
    - Booking confirmation vs verified Payment Receipt (JSON/HTML/PDF) + IDOR checks
    - Saved Doctors (favorites), duplicate unique constraint, suspended doctor handling, discovery flag
    - Profile editing, role/status tampering protection, email re-verification reset, Pillow photo upload
    - Unified NotificationPreference + review display privacy + password change + data export + non-destructive deletion
    """

    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner@eazydoc.test",
            password="password123",
            first_name="Clinic",
            last_name="Owner",
            role="CLINIC_OWNER",
        )
        self.doc_user_1 = User.objects.create_user(
            email="doc1@eazydoc.test",
            password="password123",
            first_name="Vikram",
            last_name="Sharma",
            role="DOCTOR",
        )
        self.doc_user_suspended = User.objects.create_user(
            email="docsusp@eazydoc.test",
            password="password123",
            first_name="Rohan",
            last_name="Suspended",
            role="DOCTOR",
            is_active=False,
        )
        self.patient_1 = User.objects.create_user(
            email="patient1@eazydoc.test",
            phone="+919900112233",
            password="password123",
            first_name="Ayesha",
            last_name="Khan",
            role="PATIENT",
            is_verified=True,
        )
        self.patient_2 = User.objects.create_user(
            email="patient2@eazydoc.test",
            phone="+919900112244",
            password="password123",
            first_name="Karan",
            last_name="Mehta",
            role="PATIENT",
            is_verified=True,
        )

        self.doctor_1 = Doctor.objects.create(
            user=self.doc_user_1,
            full_name="Vikram Sharma",
            specialization="Cardiology",
            qualifications="MBBS, MD",
            registration_number="MMC-50001",
            registration_council="Maharashtra Medical Council",
            verification_status=DoctorVerificationStatus.VERIFIED,
            is_verified=True,
        )
        self.doctor_suspended = Doctor.objects.create(
            user=self.doc_user_suspended,
            full_name="Rohan Suspended",
            specialization="General Medicine",
            qualifications="MBBS",
            registration_number="MMC-50002",
            registration_council="Maharashtra Medical Council",
            verification_status=DoctorVerificationStatus.SUSPENDED,
            is_verified=False,
        )

        self.org = ClinicOrganization.objects.create(
            name="EazyDoc Health Network",
            owner=self.owner,
        )
        self.clinic_ist = Clinic.objects.create(
            name="Mumbai Heart Clinic",
            owner=self.owner,
            organization=self.org,
            branch_code="MUM-01",
            is_main_branch=True,
            email="mumbai@clinic.test",
            phone="02211111111",
            address_line_1="10 Marine Drive",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
            timezone="Asia/Kolkata",
            status=ClinicStatus.APPROVED,
            is_verified=True,
        )
        self.clinic_est = Clinic.objects.create(
            name="New York Partner Clinic",
            owner=self.owner,
            organization=self.org,
            branch_code="NYC-01",
            is_main_branch=False,
            email="nyc@clinic.test",
            phone="2125550101",
            address_line_1="200 Park Ave",
            city="New York",
            state="NY",
            pincode="10001",
            country="USA",
            timezone="America/New_York",
            status=ClinicStatus.APPROVED,
            is_verified=True,
        )

        self.dc_ist = DoctorClinic.objects.create(
            doctor=self.doctor_1,
            clinic=self.clinic_ist,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("650.00"),
        )
        self.dc_est = DoctorClinic.objects.create(
            doctor=self.doctor_1,
            clinic=self.clinic_est,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("900.00"),
        )

        now = timezone.now()
        self.appt_upcoming = Appointment.objects.create(
            booking_reference="EZD-202612-PT001",
            patient=self.patient_1,
            doctor_clinic=self.dc_ist,
            doctor=self.doctor_1,
            clinic=self.clinic_ist,
            start_at=now + timedelta(days=3),
            end_at=now + timedelta(days=3, minutes=30),
            status=AppointmentStatus.CONFIRMED,
            consultation_fee=Decimal("650.00"),
            payment_status="PENDING",
        )
        self.appt_completed_paid = Appointment.objects.create(
            booking_reference="EZD-202612-PT002",
            patient=self.patient_1,
            doctor_clinic=self.dc_ist,
            doctor=self.doctor_1,
            clinic=self.clinic_ist,
            start_at=now - timedelta(days=2),
            end_at=now - timedelta(days=2) + timedelta(minutes=30),
            status=AppointmentStatus.COMPLETED,
            consultation_fee=Decimal("650.00"),
            payment_status="PAID",
        )
        self.payment_paid = Payment.objects.create(
            appointment=self.appt_completed_paid,
            patient=self.patient_1,
            clinic=self.clinic_ist,
            amount=Decimal("650.00"),
            currency="INR",
            status=PaymentStatus.PAID,
            gateway_order_id="order_test_002",
            gateway_payment_id="pay_test_002",
            paid_at=now - timedelta(days=2),
        )
        self.appt_cancelled_refunded = Appointment.objects.create(
            booking_reference="EZD-202612-PT003",
            patient=self.patient_1,
            doctor_clinic=self.dc_ist,
            doctor=self.doctor_1,
            clinic=self.clinic_ist,
            start_at=now - timedelta(days=5),
            end_at=now - timedelta(days=5) + timedelta(minutes=30),
            status=AppointmentStatus.CANCELLED,
            consultation_fee=Decimal("650.00"),
            payment_status="REFUNDED",
            cancellation_reason="Travel conflict",
            cancelled_at=now - timedelta(days=6),
        )
        Payment.objects.create(
            appointment=self.appt_cancelled_refunded,
            patient=self.patient_1,
            clinic=self.clinic_ist,
            amount=Decimal("650.00"),
            currency="INR",
            status=PaymentStatus.REFUNDED,
            gateway_order_id="order_test_003",
            gateway_payment_id="pay_test_003",
            paid_at=now - timedelta(days=7),
        )
        self.appt_other_patient = Appointment.objects.create(
            booking_reference="EZD-202612-PT999",
            patient=self.patient_2,
            doctor_clinic=self.dc_ist,
            doctor=self.doctor_1,
            clinic=self.clinic_ist,
            start_at=now + timedelta(days=4),
            end_at=now + timedelta(days=4, minutes=30),
            status=AppointmentStatus.CONFIRMED,
            consultation_fee=Decimal("650.00"),
            payment_status="PAID",
        )

    # ------------------------------------------------------------------
    # 1. Dashboard & Activity & RBAC
    # ------------------------------------------------------------------

    def test_dashboard_kpis_and_role_isolation(self):
        # Non-patient blocked
        self.client.force_authenticate(user=self.doc_user_1)
        resp_doc = self.client.get("/api/v1/patients/dashboard/")
        self.assertEqual(resp_doc.status_code, status.HTTP_403_FORBIDDEN)

        PatientFavoriteDoctor.objects.create(patient=self.patient_1, doctor=self.doctor_1)
        Notification.objects.create(
            recipient=self.patient_1,
            title="Appointment Confirmed",
            message="Confirmed EZD-202612-PT001",
            notification_type=NotificationType.APPOINTMENT_CONFIRMED,
        )

        self.client.force_authenticate(user=self.patient_1)
        resp = self.client.get("/api/v1/patients/dashboard/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        kpis = resp.data["kpis"]
        self.assertEqual(kpis["total_appointments"], 3)
        self.assertEqual(kpis["upcoming_appointments"], 1)
        self.assertEqual(kpis["completed_appointments"], 1)
        self.assertEqual(kpis["cancelled_appointments"], 1)
        self.assertEqual(kpis["pending_payments"], 1)
        self.assertEqual(kpis["saved_doctors"], 1)
        self.assertGreaterEqual(len(resp.data["recent_activity"]), 1)

    # ------------------------------------------------------------------
    # 2. Appointments Filters, Multi-Timezone Calendar & IDOR
    # ------------------------------------------------------------------

    def test_appointments_filters_calendar_timezone_and_idor(self):
        # Appointment at 2026-12-15 02:30 UTC:
        # In America/New_York (UTC-5) it is 2026-12-14 21:30!
        from datetime import datetime
        from zoneinfo import ZoneInfo

        utc_dt = datetime(2026, 12, 15, 2, 30, tzinfo=ZoneInfo("UTC"))
        Appointment.objects.create(
            booking_reference="EZD-202612-EST01",
            patient=self.patient_1,
            doctor_clinic=self.dc_est,
            doctor=self.doctor_1,
            clinic=self.clinic_est,
            start_at=utc_dt,
            end_at=utc_dt + timedelta(minutes=30),
            status=AppointmentStatus.CONFIRMED,
            consultation_fee=Decimal("900.00"),
            payment_status="PENDING",
        )

        self.client.force_authenticate(user=self.patient_1)

        # Search by booking ref
        resp_search = self.client.get("/api/v1/patients/appointments/?category=all&search=PT002")
        self.assertEqual(resp_search.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_search.data["count"], 1)
        self.assertEqual(resp_search.data["results"][0]["booking_reference"], "EZD-202612-PT002")

        # Calendar localization check
        resp_cal = self.client.get(
            "/api/v1/patients/appointments/calendar/?start_date=2026-12-01&end_date=2026-12-31"
        )
        self.assertEqual(resp_cal.status_code, status.HTTP_200_OK)
        est_events = [e for e in resp_cal.data["events"] if e["booking_reference"] == "EZD-202612-EST01"]
        self.assertEqual(len(est_events), 1)
        self.assertEqual(est_events[0]["local_date"], "2026-12-14")
        self.assertEqual(est_events[0]["clinic_timezone"], "America/New_York")

        # IDOR check: patient_1 cannot fetch patient_2's appointment
        resp_idor = self.client.get(f"/api/v1/patients/appointments/{self.appt_other_patient.id}/")
        self.assertIn(resp_idor.status_code, (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND))

    # ------------------------------------------------------------------
    # 3. Booking Confirmation vs Payment Receipt (JSON / HTML / PDF)
    # ------------------------------------------------------------------

    def test_receipt_requires_verified_payment_and_downloads_pdf(self):
        self.client.force_authenticate(user=self.patient_1)

        # Paid appointment -> official PAYMENT_RECEIPT + valid PDF
        resp_paid = self.client.get(f"/api/v1/patients/appointments/{self.appt_completed_paid.id}/receipt/")
        self.assertEqual(resp_paid.status_code, status.HTTP_200_OK)
        self.assertTrue(resp_paid.data["data"]["receipt_available"])
        self.assertEqual(resp_paid.data["data"]["document_type"], "PAYMENT_RECEIPT")
        self.assertEqual(resp_paid.data["data"]["payment_receipt"]["receipt_number"], "RCP-EZD-202612-PT002")

        resp_pdf = self.client.get(
            f"/api/v1/patients/appointments/{self.appt_completed_paid.id}/receipt/?download=pdf"
        )
        self.assertEqual(resp_pdf.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_pdf["Content-Type"], "application/pdf")
        self.assertTrue(resp_pdf.content.startswith(b"%PDF-1.4"))

        # Unpaid appointment -> BOOKING_CONFIRMATION only, NO fake payment receipt
        resp_unpaid = self.client.get(f"/api/v1/patients/appointments/{self.appt_upcoming.id}/receipt/")
        self.assertEqual(resp_unpaid.status_code, status.HTTP_200_OK)
        self.assertFalse(resp_unpaid.data["data"]["receipt_available"])
        self.assertEqual(resp_unpaid.data["data"]["document_type"], "BOOKING_CONFIRMATION")
        self.assertIsNone(resp_unpaid.data["data"]["payment_receipt"])

        # Refunded appointment -> honest refund message
        resp_ref = self.client.get(f"/api/v1/patients/appointments/{self.appt_cancelled_refunded.id}/receipt/")
        self.assertEqual(resp_ref.status_code, status.HTTP_200_OK)
        self.assertIn("refunded", resp_ref.data["data"]["payment_receipt"]["refund_message"].lower())

        # Cross-patient receipt download denied
        self.client.force_authenticate(user=self.patient_2)
        resp_cross = self.client.get(f"/api/v1/patients/appointments/{self.appt_completed_paid.id}/receipt/")
        self.assertIn(resp_cross.status_code, (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND))

    # ------------------------------------------------------------------
    # 4. Saved Doctors / Favorites & Suspended Doctor Rules
    # ------------------------------------------------------------------

    def test_favorite_doctors_lifecycle_constraints_and_discovery(self):
        self.client.force_authenticate(user=self.patient_1)

        # Cannot save suspended doctor
        resp_susp = self.client.post(f"/api/v1/patients/favorites/{self.doctor_suspended.id}/")
        self.assertEqual(resp_susp.status_code, status.HTTP_400_BAD_REQUEST)

        # Save verified active doctor
        resp_add = self.client.post(f"/api/v1/patients/favorites/{self.doctor_1.id}/")
        self.assertEqual(resp_add.status_code, status.HTTP_201_CREATED)
        self.assertTrue(resp_add.data["data"]["is_currently_available"])

        # DB unique constraint prevents duplicate favorites
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                PatientFavoriteDoctor.objects.create(patient=self.patient_1, doctor=self.doctor_1)

        # Discovery detail reflects is_favorited=True
        resp_detail = self.client.get(f"/api/v1/public/doctors/{self.doctor_1.id}/")
        self.assertEqual(resp_detail.status_code, status.HTTP_200_OK)
        self.assertTrue(resp_detail.data["is_favorited"])

        # Remove favorite
        resp_del = self.client.delete(f"/api/v1/patients/favorites/{self.doctor_1.id}/")
        self.assertEqual(resp_del.status_code, status.HTTP_200_OK)
        self.assertEqual(PatientFavoriteDoctor.objects.filter(patient=self.patient_1).count(), 0)

    # ------------------------------------------------------------------
    # 5. Profile Editing, Security Tampering, Image Upload & Privacy
    # ------------------------------------------------------------------

    def test_profile_update_tampering_rejection_and_photo_upload(self):
        self.client.force_authenticate(user=self.patient_1)

        # Tampering with protected role/verification flags rejected
        resp_tamper = self.client.patch(
            "/api/v1/patients/profile/",
            {"first_name": "Hacker", "role": "SUPER_ADMIN", "is_staff": True},
            format="json",
        )
        self.assertEqual(resp_tamper.status_code, status.HTTP_400_BAD_REQUEST)
        self.patient_1.refresh_from_db()
        self.assertEqual(self.patient_1.role, "PATIENT")
        self.assertFalse(self.patient_1.is_staff)

        # Valid update including new email -> resets verification flags
        resp_ok = self.client.patch(
            "/api/v1/patients/profile/",
            {
                "city": "Pune",
                "emergency_contact_name": "Sameer Khan",
                "email": "ayesha.new@eazydoc.test",
            },
            format="json",
        )
        self.assertEqual(resp_ok.status_code, status.HTTP_200_OK)
        self.patient_1.refresh_from_db()
        self.assertFalse(self.patient_1.is_verified)
        self.assertEqual(self.patient_1.patient_profile.city, "Pune")

        # Invalid image rejected
        bad_file = SimpleUploadedFile("virus.txt", b"not an image", content_type="text/plain")
        resp_bad_img = self.client.post("/api/v1/patients/profile/image/", {"profile_image": bad_file})
        self.assertEqual(resp_bad_img.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid PNG accepted
        good_file = SimpleUploadedFile("avatar.png", _make_png_bytes(), content_type="image/png")
        resp_good_img = self.client.post("/api/v1/patients/profile/image/", {"profile_image": good_file})
        self.assertEqual(resp_good_img.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(resp_good_img.data["data"]["profile_image"])

    def test_settings_notification_preferences_review_privacy_export_and_deletion(self):
        self.client.force_authenticate(user=self.patient_1)

        # Update notification & review privacy settings
        resp_settings = self.client.patch(
            "/api/v1/patients/settings/",
            {
                "review_responses_enabled": False,
                "review_display_preference": ReviewDisplayPreference.ANONYMOUS,
            },
            format="json",
        )
        self.assertEqual(resp_settings.status_code, status.HTTP_200_OK)

        # Suppressed review response notification
        sent = NotificationService.send_notification(
            recipient=self.patient_1,
            notification_type=NotificationType.REVIEW_RESPONSE_ADDED,
            title="Clinic responded",
            message="Thank you",
        )
        self.assertIsNone(sent)

        # Review display preference honored by review author formatter
        review = PatientReview.objects.create(
            appointment=self.appt_completed_paid,
            patient=self.patient_1,
            doctor=self.doctor_1,
            clinic=self.clinic_ist,
            overall_rating=5,
            review_title="Great care",
            review_text="Great visit",
            is_anonymous=False,
            status=ReviewStatus.PUBLISHED,
        )
        self.assertEqual(get_public_author_display(review), "Verified Patient")

        # Change password
        resp_pw = self.client.post(
            "/api/v1/patients/settings/change-password/",
            {"current_password": "password123", "new_password": "NewStrongPassword!99"},
            format="json",
        )
        self.assertEqual(resp_pw.status_code, status.HTTP_200_OK)
        self.patient_1.refresh_from_db()
        self.assertTrue(self.patient_1.check_password("NewStrongPassword!99"))

        # Export personal data JSON (only patient_1's data)
        resp_export = self.client.get("/api/v1/patients/account/export/")
        self.assertEqual(resp_export.status_code, status.HTTP_200_OK)
        refs = [a["booking_reference"] for a in resp_export.data["data"]["appointments"]]
        self.assertIn("EZD-202612-PT002", refs)
        self.assertNotIn("EZD-202612-PT999", refs)

        # Account deletion request with immediate deactivation retains Payment & Appointment ledgers
        resp_del = self.client.post(
            "/api/v1/patients/account/deletion-request/",
            {
                "password": "NewStrongPassword!99",
                "reason": "Testing GDPR workflow",
                "confirm_deletion": True,
                "deactivate_immediately": True,
            },
            format="json",
        )
        self.assertEqual(resp_del.status_code, status.HTTP_201_CREATED)
        self.patient_1.refresh_from_db()
        self.assertFalse(self.patient_1.is_active)
        self.assertTrue(
            AccountDeletionRequest.objects.filter(
                user=self.patient_1,
                status=DeletionRequestStatus.APPROVED,
            ).exists()
        )
        # Critical financial & appointment audit records preserved
        self.assertTrue(Payment.objects.filter(id=self.payment_paid.id).exists())
        self.assertTrue(Appointment.objects.filter(id=self.appt_completed_paid.id).exists())
