from datetime import datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.appointments.models import (
    Appointment,
    AppointmentHistory,
    AppointmentHistoryEventType,
    AppointmentStatus,
)
from apps.clinics.models import (
    Clinic,
    ClinicOrganization,
    ClinicStatus,
    DoctorClinic,
    DoctorClinicStatus,
)
from apps.doctors.models import Doctor, DoctorVerificationStatus
from apps.notifications.models import Notification, NotificationType
from apps.payments.models import CommissionRecord, Payment, PaymentStatus
from apps.reviews.models import PatientReview, ReviewStatus
from apps.schedules.models import (
    DoctorSchedule,
    DoctorTimeOffRequest,
    DoctorUnavailability,
    TimeOffLeaveType,
    TimeOffRequestStatus,
    UnavailabilityReason,
)

User = get_user_model()


class DoctorPortalTestCase(APITestCase):
    """
    Comprehensive test suite for the Doctor Portal & Professional Dashboard:
    - Dashboard metrics, multi-clinic filtering, and cross-doctor/cross-clinic isolation
    - Clinic associations: invitations, voluntary leave without affecting other clinics
    - Appointments & visit workflow: confirm, complete (no duplicate completion), no-show, history audit, IDOR checks
    - Schedules & availability calendar: clinic-specific slot calculation & time-off approval workflow
      (never silently cancelling overlapping appointments; creates unavailability & sets RESCHEDULE_REQUIRED)
    - Earnings: real Payment + CommissionRecord aggregation, clinic-specific fees, estimate labeling, isolation
    - Reviews & profile security: role/verification tampering rejection, re-verification trigger, patient privacy
    """

    def setUp(self):
        self.owner_a = User.objects.create_user(
            email="ownera@doctorportal.test",
            password="password123",
            first_name="Alice",
            last_name="Owner",
            role="CLINIC_OWNER",
        )
        self.owner_b = User.objects.create_user(
            email="ownerb@doctorportal.test",
            password="password123",
            first_name="Bob",
            last_name="Owner",
            role="CLINIC_OWNER",
        )
        self.doc_user_1 = User.objects.create_user(
            email="doc1@doctorportal.test",
            password="password123",
            first_name="Arjun",
            last_name="Menon",
            role="DOCTOR",
        )
        self.doc_user_2 = User.objects.create_user(
            email="doc2@doctorportal.test",
            password="password123",
            first_name="Priya",
            last_name="Rao",
            role="DOCTOR",
        )
        self.patient_1 = User.objects.create_user(
            email="patient1@doctorportal.test",
            phone="+919988776655",
            password="password123",
            first_name="Sneha",
            last_name="Kapoor",
            role="PATIENT",
        )

        self.doctor_1 = Doctor.objects.create(
            user=self.doc_user_1,
            full_name="Arjun Menon",
            specialization="Cardiology",
            qualifications="MBBS, DM",
            registration_number="MMC-70001",
            registration_council="Maharashtra Medical Council",
            verification_status=DoctorVerificationStatus.VERIFIED,
            is_verified=True,
        )
        self.doctor_2 = Doctor.objects.create(
            user=self.doc_user_2,
            full_name="Priya Rao",
            specialization="Dermatology",
            qualifications="MBBS, MD",
            registration_number="KMC-70002",
            registration_council="Karnataka Medical Council",
            verification_status=DoctorVerificationStatus.VERIFIED,
            is_verified=True,
        )

        self.org_a = ClinicOrganization.objects.create(
            name="Apex Care Network",
            owner=self.owner_a,
        )
        self.clinic_a1 = Clinic.objects.create(
            name="Apex Heart Center",
            owner=self.owner_a,
            organization=self.org_a,
            branch_code="APX-01",
            is_main_branch=True,
            email="a1@apex.test",
            phone="02212345678",
            address_line_1="101 Seaface Road",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
            timezone="Asia/Kolkata",
            status=ClinicStatus.APPROVED,
            is_verified=True,
        )
        self.clinic_b = Clinic.objects.create(
            name="Summit Wellness Clinic",
            owner=self.owner_b,
            branch_code="SUM-01",
            email="b@summit.test",
            phone="08012345678",
            address_line_1="20 Residency Road",
            city="Bengaluru",
            state="Karnataka",
            pincode="560001",
            timezone="Asia/Kolkata",
            status=ClinicStatus.APPROVED,
            is_verified=True,
        )

        # Doctor 1 affiliated with Clinic A1 (₹500) & Clinic B (₹800)
        self.dc_1_a1 = DoctorClinic.objects.create(
            doctor=self.doctor_1,
            clinic=self.clinic_a1,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("500.00"),
            appointment_duration_minutes=30,
        )
        self.dc_1_b = DoctorClinic.objects.create(
            doctor=self.doctor_1,
            clinic=self.clinic_b,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("800.00"),
            appointment_duration_minutes=30,
        )
        # Doctor 2 affiliated strictly with Clinic B
        self.dc_2_b = DoctorClinic.objects.create(
            doctor=self.doctor_2,
            clinic=self.clinic_b,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("900.00"),
            appointment_duration_minutes=30,
        )

        # Active weekly shift for Doctor 1 at Clinic A1 on tomorrow's weekday
        now = timezone.now()
        tomorrow_local = (now + timedelta(days=1)).astimezone(ZoneInfo("Asia/Kolkata")).date()
        self.tomorrow_date = tomorrow_local
        self.shift_a1 = DoctorSchedule.objects.create(
            doctor_clinic=self.dc_1_a1,
            day_of_week=tomorrow_local.weekday(),
            start_time=time(9, 0),
            end_time=time(11, 0),
            slot_duration_minutes=30,
            is_active=True,
        )

        # Appointments for Doctor 1
        start_tomorrow = datetime.combine(tomorrow_local, time(9, 0), tzinfo=ZoneInfo("Asia/Kolkata"))
        self.appt_upcoming = Appointment.objects.create(
            booking_reference="EZD-DOC-UP01",
            patient=self.patient_1,
            doctor_clinic=self.dc_1_a1,
            doctor=self.doctor_1,
            clinic=self.clinic_a1,
            start_at=start_tomorrow,
            end_at=start_tomorrow + timedelta(minutes=30),
            status=AppointmentStatus.CONFIRMED,
            consultation_fee=Decimal("500.00"),
            payment_status="PENDING",
        )
        self.appt_pending_confirm = Appointment.objects.create(
            booking_reference="EZD-DOC-PD01",
            patient=self.patient_1,
            doctor_clinic=self.dc_1_b,
            doctor=self.doctor_1,
            clinic=self.clinic_b,
            start_at=now + timedelta(days=2),
            end_at=now + timedelta(days=2, minutes=30),
            status=AppointmentStatus.PENDING_CONFIRMATION,
            consultation_fee=Decimal("800.00"),
            payment_status="PENDING",
        )
        self.appt_completed_a1 = Appointment.objects.create(
            booking_reference="EZD-DOC-CP01",
            patient=self.patient_1,
            doctor_clinic=self.dc_1_a1,
            doctor=self.doctor_1,
            clinic=self.clinic_a1,
            start_at=now - timedelta(days=3),
            end_at=now - timedelta(days=3) + timedelta(minutes=30),
            status=AppointmentStatus.COMPLETED,
            consultation_fee=Decimal("500.00"),
            payment_status="PAID",
        )
        self.payment_a1 = Payment.objects.create(
            appointment=self.appt_completed_a1,
            patient=self.patient_1,
            clinic=self.clinic_a1,
            amount=Decimal("500.00"),
            currency="INR",
            status=PaymentStatus.PAID,
            gateway_order_id="order_doc_a1_01",
            gateway_payment_id="pay_doc_a1_01",
            paid_at=now - timedelta(days=3),
        )
        CommissionRecord.objects.create(
            payment=self.payment_a1,
            appointment=self.appt_completed_a1,
            clinic=self.clinic_a1,
            gross_amount=Decimal("500.00"),
            commission_rate=Decimal("5.00"),
            commission_amount=Decimal("25.00"),
            clinic_share=Decimal("475.00"),
        )

        # Appointment strictly for Doctor 2 (isolation target)
        self.appt_doc2 = Appointment.objects.create(
            booking_reference="EZD-DOC2-001",
            patient=self.patient_1,
            doctor_clinic=self.dc_2_b,
            doctor=self.doctor_2,
            clinic=self.clinic_b,
            start_at=now + timedelta(days=3),
            end_at=now + timedelta(days=3, minutes=30),
            status=AppointmentStatus.CONFIRMED,
            consultation_fee=Decimal("900.00"),
            payment_status="PAID",
        )

    # ------------------------------------------------------------------
    # 1. Dashboard & Clinic Filtering & RBAC
    # ------------------------------------------------------------------

    def test_dashboard_metrics_clinic_filtering_and_rbac(self):
        # Patient role blocked
        self.client.force_authenticate(user=self.patient_1)
        resp_pat = self.client.get("/api/v1/doctors/me/dashboard/")
        self.assertEqual(resp_pat.status_code, status.HTTP_403_FORBIDDEN)

        PatientReview.objects.create(
            appointment=self.appt_completed_a1,
            patient=self.patient_1,
            doctor=self.doctor_1,
            clinic=self.clinic_a1,
            overall_rating=5,
            review_title="Thorough checkup",
            review_text="Very helpful doctor.",
            status=ReviewStatus.PUBLISHED,
        )

        self.client.force_authenticate(user=self.doc_user_1)

        # Global dashboard
        resp_all = self.client.get("/api/v1/doctors/me/dashboard/")
        self.assertEqual(resp_all.status_code, status.HTTP_200_OK)
        kpis = resp_all.data["kpis"]
        self.assertEqual(kpis["total_appointments"], 3)
        self.assertEqual(kpis["completed_appointments"], 1)
        self.assertEqual(kpis["upcoming_appointments"], 2)
        self.assertEqual(kpis["active_clinics_count"], 2)
        self.assertEqual(kpis["total_published_reviews"], 1)
        self.assertEqual(kpis["estimated_consultation_earnings"], "475.00")
        self.assertTrue(kpis["earnings_is_estimate"])

        # Clinic A1 filter
        resp_a1 = self.client.get(f"/api/v1/doctors/me/dashboard/?clinic_id={self.clinic_a1.id}")
        self.assertEqual(resp_a1.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_a1.data["kpis"]["total_appointments"], 2)

        # Doctor 2 cannot filter by Clinic A1 (unaffiliated)
        self.client.force_authenticate(user=self.doc_user_2)
        resp_cross = self.client.get(f"/api/v1/doctors/me/dashboard/?clinic_id={self.clinic_a1.id}")
        self.assertEqual(resp_cross.status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------
    # 2. Associations & Leave Clinic Isolation
    # ------------------------------------------------------------------

    def test_invitation_and_leave_clinic_preserves_other_associations(self):
        # Pending invitation for Doctor 2 to Clinic A1
        inv_2_a1 = DoctorClinic.objects.create(
            doctor=self.doctor_2,
            clinic=self.clinic_a1,
            status=DoctorClinicStatus.INVITED,
            invited_by=self.owner_a,
            consultation_fee=Decimal("600.00"),
            appointment_duration_minutes=20,
        )

        # Doctor 1 cannot accept Doctor 2's invitation
        self.client.force_authenticate(user=self.doc_user_1)
        resp_hijack = self.client.post(f"/api/v1/doctors/me/clinic-invitations/{inv_2_a1.id}/accept/")
        self.assertEqual(resp_hijack.status_code, status.HTTP_404_NOT_FOUND)

        # Doctor 2 accepts their invitation
        self.client.force_authenticate(user=self.doc_user_2)
        resp_acc = self.client.post(f"/api/v1/doctors/me/clinic-invitations/{inv_2_a1.id}/accept/")
        self.assertEqual(resp_acc.status_code, status.HTTP_200_OK)
        inv_2_a1.refresh_from_db()
        self.assertEqual(inv_2_a1.status, DoctorClinicStatus.ACTIVE)

        # Leaving Clinic A1 succeeds for Doctor 2 (no upcoming visits at A1) without harming Clinic B
        resp_leave = self.client.post(f"/api/v1/doctors/me/clinics/{inv_2_a1.id}/leave/", {"reason": "Schedule shift"}, format="json")
        self.assertEqual(resp_leave.status_code, status.HTTP_200_OK)
        inv_2_a1.refresh_from_db()
        self.dc_2_b.refresh_from_db()
        self.assertEqual(inv_2_a1.status, DoctorClinicStatus.REMOVED)
        self.assertEqual(self.dc_2_b.status, DoctorClinicStatus.ACTIVE)

    # ------------------------------------------------------------------
    # 3. Appointment Visit Workflow, Transitions & IDOR
    # ------------------------------------------------------------------

    def test_appointment_visit_workflow_and_cross_doctor_isolation(self):
        self.client.force_authenticate(user=self.doc_user_1)

        # List shows only Doctor 1 appointments (not Doctor 2's)
        resp_list = self.client.get("/api/v1/doctors/me/appointments/?category=all")
        self.assertEqual(resp_list.status_code, status.HTTP_200_OK)
        refs = [item["booking_reference"] for item in resp_list.data["results"]]
        self.assertNotIn("EZD-DOC2-001", refs)

        # Doctor 1 cannot view or complete Doctor 2's appointment (IDOR protection)
        resp_idor_get = self.client.get(f"/api/v1/doctors/me/appointments/{self.appt_doc2.id}/")
        self.assertEqual(resp_idor_get.status_code, status.HTTP_403_FORBIDDEN)
        resp_idor_comp = self.client.post(f"/api/v1/doctors/me/appointments/{self.appt_doc2.id}/complete/")
        self.assertEqual(resp_idor_comp.status_code, status.HTTP_403_FORBIDDEN)

        # Confirm pending appointment
        resp_conf = self.client.post(f"/api/v1/doctors/me/appointments/{self.appt_pending_confirm.id}/confirm/")
        self.assertEqual(resp_conf.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_conf.data["data"]["status"], AppointmentStatus.CONFIRMED)

        # Complete confirmed appointment -> prevents duplicate completion afterwards
        resp_comp = self.client.post(f"/api/v1/doctors/me/appointments/{self.appt_pending_confirm.id}/complete/")
        self.assertEqual(resp_comp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_comp.data["data"]["status"], AppointmentStatus.COMPLETED)
        resp_dup = self.client.post(f"/api/v1/doctors/me/appointments/{self.appt_pending_confirm.id}/complete/")
        self.assertEqual(resp_dup.status_code, status.HTTP_409_CONFLICT)

        # Mark another confirmed appointment as NO_SHOW & audit history recorded
        resp_noshow = self.client.post(f"/api/v1/doctors/me/appointments/{self.appt_upcoming.id}/no-show/")
        self.assertEqual(resp_noshow.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_noshow.data["data"]["status"], AppointmentStatus.NO_SHOW)
        self.assertTrue(
            AppointmentHistory.objects.filter(
                appointment=self.appt_upcoming,
                event_type=AppointmentHistoryEventType.NO_SHOW,
                actor=self.doc_user_1,
            ).exists()
        )

    # ------------------------------------------------------------------
    # 4. Schedule Calendar & Time-Off Request Approval Workflow
    # ------------------------------------------------------------------

    def test_availability_calendar_and_time_off_approval_preserves_appointments(self):
        self.client.force_authenticate(user=self.doc_user_1)

        # Availability calendar shows 09:00 booked by self.appt_upcoming and 09:30 open
        date_str = self.tomorrow_date.isoformat()
        resp_cal = self.client.get(
            f"/api/v1/doctors/me/availability/?clinic_id={self.clinic_a1.id}&start_date={date_str}&end_date={date_str}"
        )
        self.assertEqual(resp_cal.status_code, status.HTTP_200_OK)
        day_data = resp_cal.data["days"][0]
        self.assertEqual(day_data["total_slots"], 4)
        self.assertEqual(day_data["booked_slots_count"], 1)
        self.assertEqual(day_data["available_slots_count"], 3)

        # Submit time-off overlapping tomorrow 08:30-10:30 IST
        start_req = datetime.combine(self.tomorrow_date, time(8, 30), tzinfo=ZoneInfo("Asia/Kolkata")).isoformat()
        end_req = datetime.combine(self.tomorrow_date, time(10, 30), tzinfo=ZoneInfo("Asia/Kolkata")).isoformat()

        resp_req = self.client.post(
            "/api/v1/doctors/me/time-off/",
            {
                "clinic_id": str(self.clinic_a1.id),
                "leave_type": TimeOffLeaveType.PARTIAL_DAY,
                "start_datetime": start_req,
                "end_datetime": end_req,
                "reason": UnavailabilityReason.CONFERENCE,
                "notes": "Cardiology symposium",
            },
            format="json",
        )
        self.assertEqual(resp_req.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp_req.data["affected_appointments_count"], 1)
        time_off_id = resp_req.data["data"]["id"]

        # Owner B (Clinic B) cannot approve Clinic A1's time-off request (tenant isolation)
        self.client.force_authenticate(user=self.owner_b)
        resp_cross_approve = self.client.post(
            f"/api/v1/clinics/{self.clinic_a1.id}/time-off-requests/{time_off_id}/approve/"
        )
        self.assertEqual(resp_cross_approve.status_code, status.HTTP_403_FORBIDDEN)

        # Owner A approves Clinic A1 time-off -> creates DoctorUnavailability & flags appt RESCHEDULE_REQUIRED (NOT cancelled)
        self.client.force_authenticate(user=self.owner_a)
        with self.captureOnCommitCallbacks(execute=True):
            resp_approve = self.client.post(
                f"/api/v1/clinics/{self.clinic_a1.id}/time-off-requests/{time_off_id}/approve/",
                {"review_notes": "Approved"},
                format="json",
            )
        self.assertEqual(resp_approve.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_approve.data["flagged_appointments_count"], 1)
        self.assertEqual(resp_approve.data["data"]["status"], TimeOffRequestStatus.APPROVED)

        self.appt_upcoming.refresh_from_db()
        self.assertEqual(self.appt_upcoming.status, AppointmentStatus.RESCHEDULE_REQUIRED)
        self.assertTrue(self.appt_upcoming.reschedule_required)
        self.assertTrue(DoctorUnavailability.objects.filter(doctor=self.doctor_1, clinic=self.clinic_a1).exists())

        # Notification created for Doctor 1
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.doc_user_1,
                notification_type=NotificationType.TIME_OFF_APPROVED,
            ).exists()
        )

    # ------------------------------------------------------------------
    # 5. Earnings, Commission & Profile Security
    # ------------------------------------------------------------------

    def test_earnings_accuracy_and_profile_verification_security(self):
        self.client.force_authenticate(user=self.doc_user_1)

        resp_earn = self.client.get("/api/v1/doctors/me/earnings/")
        self.assertEqual(resp_earn.status_code, status.HTTP_200_OK)
        summary = resp_earn.data["summary"]
        self.assertEqual(summary["completed_consultations"], 1)
        self.assertEqual(summary["gross_consultation_value"], "500.00")
        self.assertEqual(summary["collected_payment_amount"], "500.00")
        self.assertEqual(summary["platform_commission_amount"], "25.00")
        self.assertEqual(summary["estimated_doctor_earnings"], "475.00")
        self.assertEqual(summary["paid_out_amount"], "0.00")
        self.assertTrue(summary["is_estimate"])

        resp_bd = self.client.get("/api/v1/doctors/me/earnings/breakdown/")
        self.assertEqual(resp_bd.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp_bd.data["by_clinic"]), 1)
        self.assertEqual(resp_bd.data["by_clinic"][0]["clinic_name"], "Apex Heart Center")

        # Profile tampering check (role / verification_status rejected)
        resp_tamper = self.client.patch(
            "/api/v1/doctors/me/profile/",
            {"verification_status": "SUSPENDED", "role": "SUPER_ADMIN"},
            format="json",
        )
        self.assertEqual(resp_tamper.status_code, status.HTTP_400_BAD_REQUEST)

        # Modifying verified registration number resets status to PENDING for re-verification
        resp_reg = self.client.patch(
            "/api/v1/doctors/me/profile/",
            {"registration_number": "MMC-99999", "consultation_preferences": {"preferred_buffer_mins": 15}},
            format="json",
        )
        self.assertEqual(resp_reg.status_code, status.HTTP_200_OK)
        self.doctor_1.refresh_from_db()
        self.assertEqual(self.doctor_1.verification_status, DoctorVerificationStatus.PENDING)
        self.assertFalse(self.doctor_1.is_verified)
        self.assertEqual(self.doctor_1.consultation_preferences["preferred_buffer_mins"], 15)
