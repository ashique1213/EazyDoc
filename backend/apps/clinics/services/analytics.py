import logging
from decimal import Decimal
from typing import Any, Dict, Optional
from django.db.models import Count, Sum, Q
from django.utils import timezone

from apps.clinics.models import Clinic, DoctorClinic, DoctorClinicStatus
from apps.appointments.models import Appointment
from apps.payments.models import Payment, PaymentStatus

logger = logging.getLogger("apps.clinics")


class BranchAnalyticsService:
    """
    Computes branch-specific operational, financial, and doctor utilization KPIs.
    """

    @classmethod
    def get_branch_analytics(
        cls,
        clinic: Clinic,
        start_date: Optional[Any] = None,
        end_date: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Compiles performance metrics for a specific branch.
        """
        appts_qs = Appointment.objects.filter(clinic=clinic)
        payments_qs = Payment.objects.filter(clinic=clinic, status=PaymentStatus.SUCCESS)

        if start_date:
            appts_qs = appts_qs.filter(appointment_date__gte=start_date)
            payments_qs = payments_qs.filter(created_at__date__gte=start_date)
        if end_date:
            appts_qs = appts_qs.filter(appointment_date__lte=end_date)
            payments_qs = payments_qs.filter(created_at__date__lte=end_date)

        total_appts = appts_qs.count()
        completed_appts = appts_qs.filter(status="COMPLETED").count()
        cancelled_appts = appts_qs.filter(status__in=["CANCELLED_BY_PATIENT", "CANCELLED_BY_CLINIC"]).count()
        confirmed_appts = appts_qs.filter(status__in=["CONFIRMED", "BOOKED"]).count()

        completion_rate = round((completed_appts / total_appts * 100), 1) if total_appts > 0 else 0.0
        cancellation_rate = round((cancelled_appts / total_appts * 100), 1) if total_appts > 0 else 0.0

        total_revenue = payments_qs.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        total_commission = payments_qs.aggregate(total=Sum("platform_fee"))["total"] or Decimal("0.00")
        net_clinic_revenue = payments_qs.aggregate(total=Sum("clinic_payable"))["total"] or (total_revenue - total_commission)

        active_doctors = DoctorClinic.objects.filter(
            clinic=clinic,
            status=DoctorClinicStatus.ACTIVE,
        ).count()

        # Utilization calculation: completed appts / (active_doctors * 30 days * 8 slots avg)
        utilization_rate = min(100.0, round((completed_appts / max(1, active_doctors * 20)) * 100, 1))

        return {
            "clinic_id": str(clinic.id),
            "clinic_name": clinic.name,
            "branch_code": clinic.branch_code,
            "is_main_branch": clinic.is_main_branch,
            "organization_name": clinic.organization.name if clinic.organization else None,
            "appointments": {
                "total": total_appts,
                "completed": completed_appts,
                "cancelled": cancelled_appts,
                "confirmed": confirmed_appts,
                "completion_rate_pct": completion_rate,
                "cancellation_rate_pct": cancellation_rate,
            },
            "financials": {
                "total_gross_revenue": float(total_revenue),
                "platform_commission": float(total_commission),
                "net_clinic_revenue": float(net_clinic_revenue),
                "currency": "INR",
            },
            "capacity": {
                "active_doctors": active_doctors,
                "utilization_rate_pct": utilization_rate,
            },
        }
