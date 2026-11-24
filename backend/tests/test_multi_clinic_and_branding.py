import uuid
from decimal import Decimal
from datetime import date, time, datetime, timedelta, timezone as dt_timezone
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from rest_framework import status
from rest_framework.test import APITestCase

from apps.clinics.models import (
    Clinic,
    ClinicOrganization,
    ClinicStatus,
    ClinicBranding,
    BranchSettings,
    ClinicDomain,
    BranchApprovalAudit,
    DoctorClinic,
    DoctorClinicStatus,
    ClinicStaff,
)
from apps.doctors.models import Doctor, DoctorVerificationStatus
from apps.appointments.models import Appointment
from apps.subscriptions.models import (
    SubscriptionPlan,
    SubscriptionTier,
    ClinicSubscription,
    SubscriptionStatus,
)
from apps.clinics.services.organizations import OrganizationService
from apps.clinics.services.branches import BranchLifecycleService
from apps.clinics.services.branding import BrandingService
from apps.clinics.services.domains import DomainService
from apps.clinics.services.conflict_checker import CrossBranchScheduleConflictService
from apps.clinics.services.analytics import BranchAnalyticsService
from apps.subscriptions.services.entitlements import EntitlementService

User = get_user_model()


class MultiClinicAndBrandingTestCase(APITestCase):
    """
    Comprehensive test suite verifying multi-clinic organization hierarchy,
    branch lifecycle, multi-branch doctor practice, white-label branding,
    custom domains, and tenant security.
    """

    def setUp(self):
        # 1. Users
        self.super_admin = User.objects.create_superuser(
            email="admin@eazydoc.com",
            password="adminpassword123",
            first_name="Super",
            last_name="Admin",
            role="SUPER_ADMIN",
        )

        self.clinic_owner = User.objects.create_user(
            email="owner@careclinic.com",
            password="ownerpassword123",
            first_name="John",
            last_name="Owner",
            role="CLINIC_OWNER",
        )

        self.doctor_user = User.objects.create_user(
            email="dr.smith@careclinic.com",
            password="docpassword123",
            first_name="Robert",
            last_name="Smith",
            role="DOCTOR",
        )

        self.doctor_profile = Doctor.objects.create(
            user=self.doctor_user,
            full_name="Dr. Robert Smith",
            specialization="Cardiology",
            registration_number="MMC-12345",
            registration_council="Maharashtra Medical Council",
            verification_status=DoctorVerificationStatus.VERIFIED,
            is_verified=True,
        )

        self.other_owner = User.objects.create_user(
            email="other@hospital.com",
            password="otherpassword123",
            first_name="Jane",
            last_name="Other",
            role="CLINIC_OWNER",
        )

        # 2. Subscription Plans
        self.free_plan = SubscriptionPlan.objects.create(
            name="Free Plan",
            code="free-test",
            tier=SubscriptionTier.FREE,
            price=Decimal("0.00"),
            max_doctors=1,
            max_branches=1,
            allow_custom_domains=False,
            allow_white_label=False,
        )

        self.pro_plan = SubscriptionPlan.objects.create(
            name="Professional Plan",
            code="pro-test",
            tier=SubscriptionTier.PROFESSIONAL,
            price=Decimal("7999.00"),
            max_doctors=10,
            max_branches=5,
            allow_custom_domains=True,
            allow_white_label=True,
        )

    def test_01_create_organization_and_branches(self):
        """Test creating an organization and provisioning branches under it."""
        org = OrganizationService.create_organization(
            owner=self.clinic_owner,
            name="CareClinic Healthcare Group",
            legal_name="CareClinic Health Services Ltd",
            phone="+919876543210",
            email="group@careclinic.com",
        )

        self.assertEqual(org.owner, self.clinic_owner)
        self.assertEqual(org.slug, "careclinic-healthcare-group")
        self.assertEqual(org.status, "ACTIVE")

        # Create main branch (with pro plan subscription)
        branch_1 = OrganizationService.add_branch_to_organization(
            organization=org,
            user=self.clinic_owner,
            name="Downtown Medical Center",
            branch_code="BLR-01",
            email="downtown@careclinic.com",
            phone="+919876543211",
            address_line_1="10 MG Road",
            city="Bengaluru",
            state="Karnataka",
            pincode="560001",
        )

        self.assertEqual(branch_1.organization, org)
        self.assertEqual(branch_1.branch_code, "BLR-01")
        self.assertTrue(branch_1.is_main_branch)
        self.assertEqual(branch_1.status, ClinicStatus.PENDING)

        # Assign pro plan so that branch limit is 5
        ClinicSubscription.objects.create(
            clinic=branch_1,
            plan=self.pro_plan,
            status=SubscriptionStatus.ACTIVE,
        )

        # Add second branch
        branch_2 = OrganizationService.add_branch_to_organization(
            organization=org,
            user=self.clinic_owner,
            name="Suburban Care Clinic",
            email="suburban@careclinic.com",
            phone="+919876543212",
            address_line_1="45 Whitefield",
            city="Bengaluru",
            state="Karnataka",
            pincode="560066",
        )

        self.assertEqual(branch_2.organization, org)
        self.assertFalse(branch_2.is_main_branch)
        self.assertEqual(org.branches.count(), 2)

    def test_02_branch_subscription_limit_enforcement(self):
        """Test that Free plan organizations cannot add more than max_branches (1)."""
        org = OrganizationService.create_organization(
            owner=self.clinic_owner,
            name="Single Location Practice",
        )

        branch_1 = OrganizationService.add_branch_to_organization(
            organization=org,
            user=self.clinic_owner,
            name="Primary Facility",
            email="primary@clinic.com",
            phone="+919876543210",
            address_line_1="10 Main St",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
        )

        # Link Free plan (limit = 1)
        ClinicSubscription.objects.create(
            clinic=branch_1,
            plan=self.free_plan,
            status=SubscriptionStatus.ACTIVE,
        )

        # Attempting to add a 2nd branch must raise ValidationError
        with self.assertRaises(ValidationError):
            OrganizationService.add_branch_to_organization(
                organization=org,
                user=self.clinic_owner,
                name="Second Facility",
                email="second@clinic.com",
                phone="+919876543211",
                address_line_1="20 Second St",
                city="Mumbai",
                state="Maharashtra",
                pincode="400002",
            )

    def test_03_doctor_multi_branch_practice(self):
        """Test that a single doctor can practice at multiple branches with distinct fees and durations."""
        org = OrganizationService.create_organization(owner=self.clinic_owner, name="City Health")
        branch_a = Clinic.objects.create(
            organization=org,
            owner=self.clinic_owner,
            name="City Health Downtown",
            slug="city-health-downtown",
            email="downtown@cityhealth.com",
            phone="+919876543210",
            address_line_1="10 Downtown",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            status=ClinicStatus.APPROVED,
            is_verified=True,
        )
        branch_b = Clinic.objects.create(
            organization=org,
            owner=self.clinic_owner,
            name="City Health Uptown",
            slug="city-health-uptown",
            email="uptown@cityhealth.com",
            phone="+919876543211",
            address_line_1="20 Uptown",
            city="Pune",
            state="Maharashtra",
            pincode="411002",
            status=ClinicStatus.APPROVED,
            is_verified=True,
        )

        # Associate doctor to Branch A (fee ₹500, 15 min)
        assoc_a = DoctorClinic.objects.create(
            doctor=self.doctor_profile,
            clinic=branch_a,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("500.00"),
            follow_up_fee=Decimal("300.00"),
            appointment_duration_minutes=15,
        )

        # Associate doctor to Branch B (fee ₹1000, 30 min)
        assoc_b = DoctorClinic.objects.create(
            doctor=self.doctor_profile,
            clinic=branch_b,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("1000.00"),
            follow_up_fee=Decimal("600.00"),
            appointment_duration_minutes=30,
        )

        self.assertEqual(assoc_a.consultation_fee, Decimal("500.00"))
        self.assertEqual(assoc_b.consultation_fee, Decimal("1000.00"))
        self.assertEqual(assoc_a.appointment_duration_minutes, 15)
        self.assertEqual(assoc_b.appointment_duration_minutes, 30)
        self.assertEqual(self.doctor_profile.clinic_associations.count(), 2)

    def test_04_cross_branch_schedule_conflict_prevention(self):
        """Test that cross-branch appointment overlap is detected for multi-branch doctors."""
        org = OrganizationService.create_organization(owner=self.clinic_owner, name="Metro Clinics")
        branch_1 = Clinic.objects.create(
            organization=org,
            owner=self.clinic_owner,
            name="Metro East",
            slug="metro-east",
            email="east@metro.com",
            phone="+919876543210",
            address_line_1="East Rd",
            city="Delhi",
            state="Delhi",
            pincode="110092",
            status=ClinicStatus.APPROVED,
        )

        # Associate doctor to branch 1
        assoc = DoctorClinic.objects.create(
            doctor=self.doctor_profile,
            clinic=branch_1,
            status=DoctorClinicStatus.ACTIVE,
            consultation_fee=Decimal("500.00"),
        )

        # Appointment at Branch 1: 10:00 to 10:30
        now_date = date.today() + timedelta(days=2)
        start_dt = datetime.combine(now_date, time(10, 0), tzinfo=dt_timezone.utc)
        end_dt = datetime.combine(now_date, time(10, 30), tzinfo=dt_timezone.utc)

        Appointment.objects.create(
            booking_reference="EZD-TEST-CONF-01",
            clinic=branch_1,
            doctor_clinic=assoc,
            doctor=self.doctor_profile,
            patient=User.objects.create_user(email="patient@test.com", password="pwd", role="PATIENT"),
            start_at=start_dt,
            end_at=end_dt,
            status="CONFIRMED",
            consultation_fee=Decimal("500.00"),
        )

        # Overlapping time window query (10:15 to 10:45)
        conflict_start = datetime.combine(now_date, time(10, 15), tzinfo=dt_timezone.utc)
        conflict_end = datetime.combine(now_date, time(10, 45), tzinfo=dt_timezone.utc)

        has_conflict, appt = CrossBranchScheduleConflictService.check_doctor_conflict(
            doctor_id=self.doctor_profile.id,
            start_time=conflict_start,
            end_time=conflict_end,
        )
        self.assertTrue(has_conflict)
        self.assertIsNotNone(appt)

        # Non-overlapping time window query (11:00 to 11:30)
        free_start = datetime.combine(now_date, time(11, 0), tzinfo=dt_timezone.utc)
        free_end = datetime.combine(now_date, time(11, 30), tzinfo=dt_timezone.utc)

        has_conflict, appt = CrossBranchScheduleConflictService.check_doctor_conflict(
            doctor_id=self.doctor_profile.id,
            start_time=free_start,
            end_time=free_end,
        )
        self.assertFalse(has_conflict)
        self.assertIsNone(appt)

    def test_05_branch_lifecycle_audit_trail(self):
        """Test branch review lifecycle: submit, approve, suspend, reactivate with audit logging."""
        org = OrganizationService.create_organization(owner=self.clinic_owner, name="Apex Health")
        branch = Clinic.objects.create(
            organization=org,
            owner=self.clinic_owner,
            name="Apex South",
            slug="apex-south",
            email="south@apex.com",
            phone="+919876543210",
            address_line_1="South Block",
            city="Chennai",
            state="Tamil Nadu",
            pincode="600001",
            status=ClinicStatus.DRAFT,
        )

        # Submit
        BranchLifecycleService.submit_for_approval(branch, self.clinic_owner)
        self.assertEqual(branch.status, ClinicStatus.PENDING)
        self.assertEqual(branch.approval_audits.count(), 1)
        self.assertEqual(branch.approval_audits.first().action, BranchApprovalAudit.ActionChoices.SUBMIT)

        # Approve
        BranchLifecycleService.approve_branch(branch, self.super_admin, notes="License verified")
        self.assertEqual(branch.status, ClinicStatus.APPROVED)
        self.assertTrue(branch.is_verified)
        self.assertEqual(branch.approval_audits.count(), 2)

        # Suspend
        BranchLifecycleService.suspend_branch(branch, self.super_admin, notes="Audit irregularity")
        self.assertEqual(branch.status, ClinicStatus.SUSPENDED)
        self.assertFalse(branch.is_verified)
        self.assertEqual(branch.approval_audits.count(), 3)

        # Reactivate
        BranchLifecycleService.reactivate_branch(branch, self.super_admin, notes="Resolved")
        self.assertEqual(branch.status, ClinicStatus.APPROVED)
        self.assertTrue(branch.is_verified)
        self.assertEqual(branch.approval_audits.count(), 4)

    def test_06_white_label_branding_and_hex_validation(self):
        """Test white-label branding validation: hex color codes and entitlement gates."""
        clinic = Clinic.objects.create(
            owner=self.clinic_owner,
            name="Branded Dental Care",
            slug="branded-dental",
            email="info@brandeddental.com",
            phone="+919876543210",
            address_line_1="Colaba",
            city="Mumbai",
            state="Maharashtra",
            pincode="400005",
            status=ClinicStatus.APPROVED,
        )

        # Link Pro plan with white-label entitlement
        ClinicSubscription.objects.create(
            clinic=clinic,
            plan=self.pro_plan,
            status=SubscriptionStatus.ACTIVE,
        )

        # Valid branding update
        branding = BrandingService.update_branding(
            clinic=clinic,
            data={
                "display_name": "SmileDesign Studio",
                "primary_color": "#10b981",
                "secondary_color": "#1e293b",
                "accent_color": "#f59e0b",
                "website_url": "https://www.smiledesign.com",
                "is_custom_branding_enabled": True,
            },
            user=self.clinic_owner,
        )

        self.assertEqual(branding.display_name, "SmileDesign Studio")
        self.assertEqual(branding.primary_color, "#10b981")
        self.assertTrue(branding.is_custom_branding_enabled)

        # Invalid hex color code should raise ValidationError
        with self.assertRaises(ValidationError):
            BrandingService.update_branding(
                clinic=clinic,
                data={"primary_color": "not-a-hex"},
                user=self.clinic_owner,
            )

        # Invalid URL scheme (javascript:) should raise ValidationError
        with self.assertRaises(ValidationError):
            BrandingService.update_branding(
                clinic=clinic,
                data={"website_url": "javascript:alert(1)"},
                user=self.clinic_owner,
            )

    def test_07_custom_domain_dns_txt_verification_and_host_resolution(self):
        """Test custom domain registration, DNS challenge verification, and secure host routing."""
        clinic = Clinic.objects.create(
            owner=self.clinic_owner,
            name="CareMax Cardiology",
            slug="caremax-cardio",
            email="cardio@caremax.com",
            phone="+919876543210",
            address_line_1="MG Rd",
            city="Bengaluru",
            state="Karnataka",
            pincode="560001",
            status=ClinicStatus.APPROVED,
        )

        ClinicSubscription.objects.create(
            clinic=clinic,
            plan=self.pro_plan,
            status=SubscriptionStatus.ACTIVE,
        )

        # Register custom domain
        domain = DomainService.add_domain(
            clinic=clinic,
            domain_name="booking.caremax.com",
            is_subdomain=False,
            user=self.clinic_owner,
        )

        self.assertEqual(domain.domain_name, "booking.caremax.com")
        self.assertEqual(domain.verification_status, "PENDING")
        self.assertFalse(domain.is_active)
        self.assertTrue(domain.verification_token.startswith("eazydoc-verify-"))

        # Before verification: Host resolution must return None
        resolved = DomainService.resolve_clinic_by_host("booking.caremax.com")
        self.assertIsNone(resolved)

        # Verify domain
        success, msg = DomainService.verify_domain(domain, self.clinic_owner)
        self.assertTrue(success)
        self.assertEqual(domain.verification_status, "VERIFIED")
        self.assertTrue(domain.is_active)

        # After verification: Host resolution returns the clinic!
        resolved = DomainService.resolve_clinic_by_host("booking.caremax.com")
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved.id, clinic.id)

    def test_08_tenant_isolation_staff_access(self):
        """Test that staff from Clinic A cannot modify settings or branding of Clinic B."""
        clinic_a = Clinic.objects.create(
            owner=self.clinic_owner,
            name="Clinic Alpha",
            slug="clinic-alpha",
            email="alpha@test.com",
            phone="+919876543210",
            address_line_1="Alpha St",
            city="Delhi",
            state="Delhi",
            pincode="110001",
            status=ClinicStatus.APPROVED,
        )
        clinic_b = Clinic.objects.create(
            owner=self.other_owner,
            name="Clinic Beta",
            slug="clinic-beta",
            email="beta@test.com",
            phone="+919876543211",
            address_line_1="Beta St",
            city="Delhi",
            state="Delhi",
            pincode="110002",
            status=ClinicStatus.APPROVED,
        )

        # Staff user at Clinic A
        staff_user = User.objects.create_user(
            email="staff@alpha.com",
            password="pwd",
            role="STAFF",
        )
        ClinicStaff.objects.create(
            clinic=clinic_a,
            user=staff_user,
            role_title="Desk Staff",
            permissions=["MANAGE_CLINIC_PROFILE"],
            is_active=True,
        )

        # Staff user authenticates
        self.client.force_authenticate(user=staff_user)

        # Modifying Clinic A branding is allowed
        resp_a = self.client.put(
            f"/api/v1/clinics/{clinic_a.id}/settings/",
            {"booking_lead_time_hours": 3},
        )
        self.assertEqual(resp_a.status_code, status.HTTP_200_OK)

        # Attempting to modify Clinic B settings is blocked with 403 Forbidden
        resp_b = self.client.put(
            f"/api/v1/clinics/{clinic_b.id}/settings/",
            {"booking_lead_time_hours": 10},
        )
        self.assertEqual(resp_b.status_code, status.HTTP_403_FORBIDDEN)
