from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core import mail
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.utils import timezone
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
from apps.notifications.models import Notification, NotificationType
from apps.payments.models import Payment, PaymentStatus
from apps.reviews.models import (
    PatientReview,
    ReviewAuditAction,
    ReviewAuditLog,
    ReviewReport,
    ReviewReportReason,
    ReviewReportStatus,
    ReviewResponse,
    ReviewStatus,
)

User = get_user_model()


class PatientReviewsAndRatingsTestCase(APITestCase):
    """
    Comprehensive test suite for Day 22:
    - Review eligibility & ownership rules
    - Duplicate prevention & DB unique constraints
    - Edit window enforcement & audited admin overrides
    - Doctor/Clinic responses & permission boundaries
    - Multi-branch vs organization vs multi-clinic doctor rating aggregation
    - Moderation workflow & exclusion of non-published reviews
    - Privacy, XSS sanitization, input limits, duplicate report prevention, throttling
    - Notifications & review analytics
    """

    def setUp(self):
        # Users
        self.admin = User.objects.create_superuser(
            email="admin@eazydoc.test",
            password="password123",
            first_name="Super",
            last_name="Admin",
            role="SUPER_ADMIN",
        )
        self.owner_a = User.objects.create_user(
            email="ownera@eazydoc.test",
            password="password123",
            first_name="Alice",
            last_name="Owner",
            role="CLINIC_OWNER",
        )
        self.owner_b = User.objects.create_user(
            email="ownerb@eazydoc.test",
            password="password123",
            first_name="Bob",
            last_name="OtherOwner",
            role="CLINIC_OWNER",
        )
        self.doc_user_1 = User.objects.create_user(
            email="doc1@eazydoc.test",
            password="password123",
            first_name="Vikram",
            last_name="Sharma",
            role="DOCTOR",
        )
        self.doc_user_2 = User.objects.create_user(
            email="doc2@eazydoc.test",
            password="password123",
            first_name="Meera",
            last_name="Nair",
            role="DOCTOR",
        )
        self.patient_1 = User.objects.create_user(
            email="patient1@eazydoc.test",
            phone="+919900112233",
            password="password123",
            first_name="Rahul",
            last_name="Verma",
            role="PATIENT",
        )
        self.patient_2 = User.objects.create_user(
            email="patient2@eazydoc.test",
            phone="+919900112244",
            password="password123",
            first_name="Ananya",
            last_name="Patel",
            role="PATIENT",
        )

        # Doctors
        self.doctor_1 = Doctor.objects.create(
            user=self.doc_user_1,
            full_name="Vikram Sharma",
            specialization="Cardiology",
            qualifications="MBBS, MD",
            registration_number="MMC-10001",
            registration_council="Maharashtra Medical Council",
            verification_status=DoctorVerificationStatus.VERIFIED,
            is_verified=True,
        )
        self.doctor_2 = Doctor.objects.create(
            user=self.doc_user_2,
            full_name="Meera Nair",
            specialization="Dermatology",
            qualifications="MBBS, DDVL",
            registration_number="KMC-20002",
            registration_council="Karnataka Medical Council",
            verification_status=DoctorVerificationStatus.VERIFIED,
            is_verified=True,
        )

        # Organization & Branches for Owner A
        self.org_a = ClinicOrganization.objects.create(
            name="Apollo Health Group",
            owner=self.owner_a,
        )
        self.branch_a1 = Clinic.objects.create(
            name="Apollo Branch North",
            owner=self.owner_a,
            organization=self.org_a,
            branch_code="AP-N1",
            is_main_branch=True,
            email="north@apollo.test",
            phone="02211111111",
            address_line_1="10 North Road",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
            status=ClinicStatus.APPROVED,
            is_verified=True,
        )
        self.branch_a2 = Clinic.objects.create(
            name="Apollo Branch South",
            owner=self.owner_a,
            organization=self.org_a,
            branch_code="AP-S2",
            is_main_branch=False,
            email="south@apollo.test",
            phone="02222222222",
            address_line_1="20 South Road",
            city="Mumbai",
            state="Maharashtra",
            pincode="400002",
            status=ClinicStatus.APPROVED,
            is_verified=True,
        )
        # Separate Tenant Clinic for Owner B
        self.clinic_b = Clinic.objects.create(
            name="City Care Hospital",
            owner=self.owner_b,
            email="care@city.test",
            phone="08033333333",
            address_line_1="55 MG Road",
            city="Bengaluru",
            state="Karnataka",
            pincode="560001",
            status=ClinicStatus.APPROVED,
            is_verified=True,
        )

        # Doctor-Clinic Associations (Doctor 1 works at Branch A1 and Clinic B)
        self.dc_1_a1 = DoctorClinic.objects.create(
            doctor=self.doctor_1,
            clinic=self.branch_a1,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("500.00"),
        )
        self.dc_1_b = DoctorClinic.objects.create(
            doctor=self.doctor_1,
            clinic=self.clinic_b,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("700.00"),
        )
        self.dc_2_a2 = DoctorClinic.objects.create(
            doctor=self.doctor_2,
            clinic=self.branch_a2,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("600.00"),
        )

        # Helper to build appointments cleanly
        self.appt_counter = 0

    def _create_appointment(
        self,
        patient,
        doctor_clinic,
        appt_status=AppointmentStatus.COMPLETED,
        hours_ago=48,
    ) -> Appointment:
        self.appt_counter += 1
        start = timezone.now() - timedelta(hours=hours_ago)
        end = start + timedelta(minutes=30)
        return Appointment.objects.create(
            booking_reference=f"EZD-202612-REV{self.appt_counter:03d}",
            patient=patient,
            doctor_clinic=doctor_clinic,
            doctor=doctor_clinic.doctor,
            clinic=doctor_clinic.clinic,
            start_at=start,
            end_at=end,
            status=appt_status,
            consultation_fee=doctor_clinic.consultation_fee,
            payment_status="PAID",
        )

    # ------------------------------------------------------------------
    # 1. Review Eligibility & Business Rules
    # ------------------------------------------------------------------

    def test_completed_appointment_can_be_reviewed(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        self.client.force_authenticate(user=self.patient_1)

        res = self.client.post(
            "/api/v1/reviews/",
            {
                "appointment_id": str(appt.id),
                "overall_rating": 5,
                "communication_rating": 5,
                "punctuality_rating": 4,
                "service_rating": 5,
                "review_title": "Excellent care",
                "review_text": "Dr. Vikram explained everything clearly and the clinic was clean.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["overall_rating"], 5)
        self.assertTrue(res.data["is_verified_booking"])
        self.assertEqual(res.data["status"], ReviewStatus.PUBLISHED)
        self.assertEqual(res.data["doctor_id"], str(self.doctor_1.id))
        self.assertEqual(res.data["clinic_id"], str(self.branch_a1.id))
        self.assertEqual(res.data["organization_id"], str(self.org_a.id))
        self.assertEqual(
            ReviewAuditLog.objects.filter(review_id=res.data["id"], action=ReviewAuditAction.CREATED).count(),
            1,
        )

    def test_ineligible_appointment_statuses_cannot_be_reviewed(self):
        self.client.force_authenticate(user=self.patient_1)
        for bad_status in (
            AppointmentStatus.PENDING_CONFIRMATION,
            AppointmentStatus.CONFIRMED,
            AppointmentStatus.CANCELLED,
            AppointmentStatus.NO_SHOW,
            AppointmentStatus.RESCHEDULE_REQUIRED,
        ):
            appt = self._create_appointment(self.patient_1, self.dc_1_a1, bad_status)
            res = self.client.post(
                "/api/v1/reviews/",
                {
                    "appointment_id": str(appt.id),
                    "overall_rating": 4,
                    "review_text": "Attempting to review an incomplete appointment.",
                },
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST, f"Status {bad_status} should fail")

    def test_cannot_review_another_patients_appointment(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        self.client.force_authenticate(user=self.patient_2)
        res = self.client.post(
            "/api/v1/reviews/",
            {
                "appointment_id": str(appt.id),
                "overall_rating": 1,
                "review_text": "Trying to review another patient appointment.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_suspended_doctor_or_clinic_cannot_be_reviewed(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        self.branch_a1.status = ClinicStatus.SUSPENDED
        self.branch_a1.save(update_fields=["status"])

        self.client.force_authenticate(user=self.patient_1)
        res = self.client.post(
            "/api/v1/reviews/",
            {
                "appointment_id": str(appt.id),
                "overall_rating": 5,
                "review_text": "Clinic got suspended before review was posted.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_edit_window_enforcement(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        self.client.force_authenticate(user=self.patient_1)
        create_res = self.client.post(
            "/api/v1/reviews/",
            {
                "appointment_id": str(appt.id),
                "overall_rating": 4,
                "review_text": "Initial good consultation feedback text.",
            },
            format="json",
        )
        review_id = create_res.data["id"]

        # Editable within 7 days
        patch_res = self.client.patch(
            f"/api/v1/reviews/{review_id}/",
            {"overall_rating": 5, "review_text": "Updated feedback after follow up experience."},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["overall_rating"], 5)

        # Simulate expired edit window
        PatientReview.objects.filter(id=review_id).update(
            edit_window_expires_at=timezone.now() - timedelta(hours=1)
        )
        expired_res = self.client.patch(
            f"/api/v1/reviews/{review_id}/",
            {"review_text": "Trying to edit after window expired."},
            format="json",
        )
        self.assertEqual(expired_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Super Admin exceptional edit requires reason and is audited
        self.client.force_authenticate(user=self.admin)
        admin_edit_res = self.client.patch(
            f"/api/v1/reviews/{review_id}/",
            {
                "review_title": "Redacted headline",
                "moderation_reason": "Removed accidental surname mention per support request",
            },
            format="json",
        )
        self.assertEqual(admin_edit_res.status_code, status.HTTP_200_OK)
        self.assertTrue(
            ReviewAuditLog.objects.filter(review_id=review_id, action=ReviewAuditAction.ADMIN_EDITED).exists()
        )

    # ------------------------------------------------------------------
    # 2. Duplicate Prevention (API & DB Constraint)
    # ------------------------------------------------------------------

    def test_duplicate_review_prevented_at_api_and_db_level(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        self.client.force_authenticate(user=self.patient_1)

        payload = {
            "appointment_id": str(appt.id),
            "overall_rating": 5,
            "review_text": "Very professional consultation and minimal wait.",
        }
        res1 = self.client.post("/api/v1/reviews/", payload, format="json")
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)

        # Second API submission -> 409 Conflict
        res2 = self.client.post("/api/v1/reviews/", payload, format="json")
        self.assertEqual(res2.status_code, status.HTTP_409_CONFLICT)

        # Direct DB duplicate insertion -> IntegrityError
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                PatientReview.objects.create(
                    appointment=appt,
                    patient=self.patient_1,
                    doctor=self.doctor_1,
                    clinic=self.branch_a1,
                    overall_rating=4,
                    review_text="Direct ORM bypass attempt",
                )

    # ------------------------------------------------------------------
    # 3. Permissions & Responses
    # ------------------------------------------------------------------

    def test_patient_cannot_edit_another_patients_review(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        review = PatientReview.objects.create(
            appointment=appt,
            patient=self.patient_1,
            doctor=self.doctor_1,
            clinic=self.branch_a1,
            organization=self.org_a,
            overall_rating=5,
            review_text="Great appointment experience at north branch.",
        )

        self.client.force_authenticate(user=self.patient_2)
        res = self.client.patch(
            f"/api/v1/reviews/{review.id}/",
            {"review_text": "Malicious edit attempt by another patient."},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_doctor_and_clinic_owner_response_permissions(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        review = PatientReview.objects.create(
            appointment=appt,
            patient=self.patient_1,
            doctor=self.doctor_1,
            clinic=self.branch_a1,
            organization=self.org_a,
            overall_rating=5,
            review_text="Doctor explained the treatment plan clearly.",
        )

        # Unrelated doctor_2 cannot respond -> 403
        self.client.force_authenticate(user=self.doc_user_2)
        res_other_doc = self.client.post(
            f"/api/v1/reviews/{review.id}/response/",
            {"response_text": "Thank you from wrong doctor."},
            format="json",
        )
        self.assertEqual(res_other_doc.status_code, status.HTTP_403_FORBIDDEN)

        # Unrelated clinic owner_b cannot respond -> 403
        self.client.force_authenticate(user=self.owner_b)
        res_other_owner = self.client.post(
            f"/api/v1/reviews/{review.id}/response/",
            {"response_text": "Thank you from wrong clinic."},
            format="json",
        )
        self.assertEqual(res_other_owner.status_code, status.HTTP_403_FORBIDDEN)

        # Associated doctor_1 creates response -> 201
        self.client.force_authenticate(user=self.doc_user_1)
        res_doc_post = self.client.post(
            f"/api/v1/reviews/{review.id}/response/",
            {"response_text": "Thank you for trusting us with your care."},
            format="json",
        )
        self.assertEqual(res_doc_post.status_code, status.HTTP_201_CREATED)

        # Second POST fails with 409 (only 1 response allowed)
        res_doc_post_dup = self.client.post(
            f"/api/v1/reviews/{review.id}/response/",
            {"response_text": "Duplicate response."},
            format="json",
        )
        self.assertEqual(res_doc_post_dup.status_code, status.HTTP_409_CONFLICT)

        # Associated clinic owner_a edits response -> 200 with audit trail; rating untouched
        self.client.force_authenticate(user=self.owner_a)
        res_owner_patch = self.client.patch(
            f"/api/v1/reviews/{review.id}/response/",
            {"response_text": "Updated official response from Apollo Branch North."},
            format="json",
        )
        self.assertEqual(res_owner_patch.status_code, status.HTTP_200_OK)
        review.refresh_from_db()
        self.assertEqual(review.overall_rating, 5)
        self.assertTrue(
            ReviewAuditLog.objects.filter(review=review, action=ReviewAuditAction.RESPONSE_EDITED).exists()
        )

    def test_clinic_owner_cannot_access_another_clinics_dashboard_or_moderate_reviews(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        review = PatientReview.objects.create(
            appointment=appt,
            patient=self.patient_1,
            doctor=self.doctor_1,
            clinic=self.branch_a1,
            organization=self.org_a,
            overall_rating=2,
            review_text="Long wait time at reception desk.",
        )

        # Owner B cannot access Owner A's clinic review dashboard
        self.client.force_authenticate(user=self.owner_b)
        res_dash = self.client.get(f"/api/v1/reviews/clinic-dashboard/{self.branch_a1.id}/")
        self.assertEqual(res_dash.status_code, status.HTTP_403_FORBIDDEN)

        # Owner A cannot hide/remove negative review via admin moderation endpoint
        self.client.force_authenticate(user=self.owner_a)
        res_mod = self.client.patch(
            f"/api/v1/admin/reviews/{review.id}/moderate/",
            {"status": ReviewStatus.HIDDEN, "moderation_reason": "Disagree with negative review"},
            format="json",
        )
        self.assertEqual(res_mod.status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------
    # 4. Rating Calculations, Aggregation & Moderation Filtering
    # ------------------------------------------------------------------

    def test_doctor_branch_and_organization_rating_aggregation_and_moderation_exclusion(self):
        # Create 4 appointments:
        # 1) Patient 1 -> Doctor 1 @ Branch A1 -> 5 stars (PUBLISHED)
        # 2) Patient 2 -> Doctor 1 @ Clinic B  -> 3 stars (PUBLISHED) -> Doctor 1 avg = 4.0
        # 3) Patient 1 -> Doctor 2 @ Branch A2 -> 4 stars (PUBLISHED) -> Org A has Branch A1 (5) + Branch A2 (4) = 4.5 avg
        # 4) Patient 2 -> Doctor 1 @ Branch A1 -> 1 star  (HIDDEN by admin) -> must NOT count publicly!
        a1 = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        a2 = self._create_appointment(self.patient_2, self.dc_1_b, AppointmentStatus.COMPLETED)
        a3 = self._create_appointment(self.patient_1, self.dc_2_a2, AppointmentStatus.COMPLETED)
        a4 = self._create_appointment(self.patient_2, self.dc_1_a1, AppointmentStatus.COMPLETED)

        PatientReview.objects.create(
            appointment=a1, patient=self.patient_1, doctor=self.doctor_1,
            clinic=self.branch_a1, organization=self.org_a, overall_rating=5,
            review_text="Doctor 1 at branch A1 was fantastic.", status=ReviewStatus.PUBLISHED,
        )
        PatientReview.objects.create(
            appointment=a2, patient=self.patient_2, doctor=self.doctor_1,
            clinic=self.clinic_b, organization=None, overall_rating=3,
            review_text="Doctor 1 at clinic B was average.", status=ReviewStatus.PUBLISHED,
        )
        PatientReview.objects.create(
            appointment=a3, patient=self.patient_1, doctor=self.doctor_2,
            clinic=self.branch_a2, organization=self.org_a, overall_rating=4,
            review_text="Doctor 2 at branch A2 was helpful.", status=ReviewStatus.PUBLISHED,
        )
        hidden_rev = PatientReview.objects.create(
            appointment=a4, patient=self.patient_2, doctor=self.doctor_1,
            clinic=self.branch_a1, organization=self.org_a, overall_rating=1,
            review_text="Spam hidden review content here.", status=ReviewStatus.HIDDEN,
        )

        # Doctor 1 rating across Clinic A1 & Clinic B (only published: 5 and 3 -> avg 4.0, total 2)
        res_doc = self.client.get(f"/api/v1/doctors/{self.doctor_1.id}/rating/")
        self.assertEqual(res_doc.status_code, status.HTTP_200_OK)
        self.assertEqual(res_doc.data["data"]["total_reviews"], 2)
        self.assertEqual(res_doc.data["data"]["average_rating"], 4.0)
        self.assertEqual(res_doc.data["data"]["star_counts"]["5"], 1)
        self.assertEqual(res_doc.data["data"]["star_counts"]["3"], 1)
        self.assertEqual(res_doc.data["data"]["star_counts"]["1"], 0)

        # Branch A1 rating (only 5 star published -> avg 5.0, total 1, also includes org_a rating = 4.5, total 2)
        res_branch = self.client.get(f"/api/v1/branches/{self.branch_a1.id}/rating/")
        self.assertEqual(res_branch.status_code, status.HTTP_200_OK)
        self.assertEqual(res_branch.data["data"]["scope"], "BRANCH")
        self.assertEqual(res_branch.data["data"]["total_reviews"], 1)
        self.assertEqual(res_branch.data["data"]["average_rating"], 5.0)

        # Organization-level rating (Branch A1 + Branch A2 published reviews = 2 reviews, avg 4.5)
        res_org = self.client.get(f"/api/v1/clinics/{self.org_a.id}/rating/")
        self.assertEqual(res_org.status_code, status.HTTP_200_OK)
        self.assertEqual(res_org.data["data"]["scope"], "ORGANIZATION")
        self.assertEqual(res_org.data["data"]["total_reviews"], 2)
        self.assertEqual(res_org.data["data"]["average_rating"], 4.5)

        # Moderation: Super Admin restores hidden review -> now counts; then marks REMOVED -> excluded again
        Payment.objects.create(
            appointment=a4,
            patient=self.patient_2,
            clinic=self.branch_a1,
            amount=Decimal("500.00"),
            gateway_order_id="order_rev_test_1",
            status=PaymentStatus.PAID,
        )
        self.client.force_authenticate(user=self.admin)
        self.client.patch(
            f"/api/v1/admin/reviews/{hidden_rev.id}/moderate/",
            {"status": ReviewStatus.PUBLISHED, "moderation_reason": "Verified genuine feedback"},
            format="json",
        )
        res_doc_after = self.client.get(f"/api/v1/doctors/{self.doctor_1.id}/rating/")
        self.assertEqual(res_doc_after.data["data"]["total_reviews"], 3)

        self.client.patch(
            f"/api/v1/admin/reviews/{hidden_rev.id}/moderate/",
            {"status": ReviewStatus.REMOVED, "moderation_reason": "Confirmed spam"},
            format="json",
        )
        res_doc_removed = self.client.get(f"/api/v1/doctors/{self.doctor_1.id}/rating/")
        self.assertEqual(res_doc_removed.data["data"]["total_reviews"], 2)

        # Ensure moderation did NOT touch appointment or payment
        a4.refresh_from_db()
        self.assertEqual(a4.status, AppointmentStatus.COMPLETED)
        self.assertEqual(Payment.objects.get(appointment=a4).status, PaymentStatus.PAID)

    # ------------------------------------------------------------------
    # 5. Security, Privacy, Sanitization, Reporting & Notifications
    # ------------------------------------------------------------------

    def test_xss_sanitization_input_bounds_and_public_privacy(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        self.client.force_authenticate(user=self.patient_1)

        # Too short input rejected
        short_res = self.client.post(
            "/api/v1/reviews/",
            {"appointment_id": str(appt.id), "overall_rating": 5, "review_text": "Too short"},
            format="json",
        )
        self.assertEqual(short_res.status_code, status.HTTP_400_BAD_REQUEST)

        # XSS payload stripped before persistence
        xss_res = self.client.post(
            "/api/v1/reviews/",
            {
                "appointment_id": str(appt.id),
                "overall_rating": 5,
                "review_title": "<b>Great Visit</b><script>alert('xss')</script>",
                "review_text": "<img src=x onerror=alert(1)> Doctor was very thorough and attentive during consult.",
            },
            format="json",
        )
        self.assertEqual(xss_res.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("<script>", xss_res.data["review_title"])
        self.assertNotIn("<b>", xss_res.data["review_title"])
        self.assertNotIn("<img", xss_res.data["review_text"])

        # Public review feed must NEVER expose private patient info or appointment IDs
        self.client.force_authenticate(user=None)
        pub_res = self.client.get(f"/api/v1/doctors/{self.doctor_1.id}/reviews/")
        self.assertEqual(pub_res.status_code, status.HTTP_200_OK)
        item = pub_res.data["results"][0]
        self.assertEqual(item["author_display_name"], "Rahul V.")
        for forbidden_key in ("patient_email", "email", "phone", "appointment_id", "booking_reference", "patient"):
            self.assertNotIn(forbidden_key, item)
        self.assertNotIn(self.patient_1.email, str(pub_res.data))
        self.assertNotIn(self.patient_1.phone, str(pub_res.data))

    def test_duplicate_report_prevention_and_admin_report_resolution(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        review = PatientReview.objects.create(
            appointment=appt,
            patient=self.patient_1,
            doctor=self.doctor_1,
            clinic=self.branch_a1,
            organization=self.org_a,
            overall_rating=1,
            review_text="Offensive or spammy external link text here.",
        )

        # Owner A reports review
        self.client.force_authenticate(user=self.owner_a)
        rep1 = self.client.post(
            f"/api/v1/reviews/{review.id}/report/",
            {"reason": ReviewReportReason.SPAM, "description": "Contains irrelevant promo text"},
            format="json",
        )
        self.assertEqual(rep1.status_code, status.HTTP_201_CREATED)

        # Duplicate report by same user -> 409 Conflict
        rep2 = self.client.post(
            f"/api/v1/reviews/{review.id}/report/",
            {"reason": ReviewReportReason.ABUSIVE_LANGUAGE},
            format="json",
        )
        self.assertEqual(rep2.status_code, status.HTTP_409_CONFLICT)

        # Super Admin resolves report and hides review atomically
        self.client.force_authenticate(user=self.admin)
        resolve_res = self.client.patch(
            f"/api/v1/admin/reports/{rep1.data['id']}/resolve/",
            {
                "status": ReviewReportStatus.ACTION_TAKEN,
                "moderation_note": "Hidden due to confirmed spam policy violation",
                "review_action": ReviewStatus.HIDDEN,
            },
            format="json",
        )
        self.assertEqual(resolve_res.status_code, status.HTTP_200_OK)
        review.refresh_from_db()
        self.assertEqual(review.status, ReviewStatus.HIDDEN)
        self.assertEqual(ReviewReport.objects.get(id=rep1.data["id"]).status, ReviewReportStatus.ACTION_TAKEN)

    def test_notifications_and_analytics_endpoints(self):
        appt = self._create_appointment(self.patient_1, self.dc_1_a1, AppointmentStatus.COMPLETED)
        self.client.force_authenticate(user=self.patient_1)
        mail.outbox.clear()

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(
                "/api/v1/reviews/",
                {
                    "appointment_id": str(appt.id),
                    "overall_rating": 5,
                    "review_text": "Outstanding medical consultation and punctual scheduling.",
                },
                format="json",
            )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        # Patient, Doctor, and Clinic Owner receive notifications without patient email leakage
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.patient_1,
                notification_type=NotificationType.REVIEW_SUBMITTED,
            ).exists()
        )
        doc_notif = Notification.objects.filter(
            recipient=self.doc_user_1,
            notification_type=NotificationType.REVIEW_RECEIVED,
        ).first()
        self.assertIsNotNone(doc_notif)
        self.assertNotIn(self.patient_1.email, doc_notif.message)

        # Clinic & Admin Review Analytics endpoints respect tenant scoping
        self.client.force_authenticate(user=self.owner_b)
        forbidden_analytics = self.client.get(f"/api/v1/clinics/{self.branch_a1.id}/analytics/reviews/")
        self.assertEqual(forbidden_analytics.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.owner_a)
        clinic_analytics = self.client.get(f"/api/v1/clinics/{self.branch_a1.id}/analytics/reviews/?refresh=true")
        self.assertEqual(clinic_analytics.status_code, status.HTTP_200_OK)
        self.assertEqual(clinic_analytics.data["data"]["summary"]["total_reviews"], 1)

        self.client.force_authenticate(user=self.admin)
        admin_analytics = self.client.get("/api/v1/admin/analytics/reviews/?refresh=true")
        self.assertEqual(admin_analytics.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_analytics.data["data"]["summary"]["total_reviews"], 1)

    @override_settings(
        CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    )
    def test_review_create_rate_limiting_enforced(self):
        """Ensures scoped throttle rejects excessive review creation bursts."""
        from apps.reviews.throttling import ReviewCreateRateThrottle
        from rest_framework.test import APIRequestFactory

        throttle = ReviewCreateRateThrottle()
        throttle.rate = "2/hour"
        throttle.num_requests, throttle.duration = throttle.parse_rate("2/hour")
        factory = APIRequestFactory()
        req = factory.post("/api/v1/reviews/")
        req.user = self.patient_1

        self.assertTrue(throttle.allow_request(req, None))
        self.assertTrue(throttle.allow_request(req, None))
        self.assertFalse(throttle.allow_request(req, None))
