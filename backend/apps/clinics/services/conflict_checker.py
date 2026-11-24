import logging
from typing import Any, Optional, Tuple
from django.db.models import Q
from apps.appointments.models import Appointment

logger = logging.getLogger("apps.clinics")


class CrossBranchScheduleConflictService:
    """
    Prevents cross-branch scheduling conflicts for doctors practicing at multiple locations.
    Verifies that a doctor is never booked at two different clinics simultaneously.
    """

    @classmethod
    def check_doctor_conflict(
        cls,
        doctor_id: Any,
        start_time: Any,
        end_time: Any,
        exclude_appointment_id: Optional[Any] = None,
    ) -> Tuple[bool, Optional[Appointment]]:
        """
        Queries all appointments for this doctor across all clinics to detect time overlap.
        An overlap exists when:
            existing.start_time < proposed.end_time AND existing.end_time > proposed.start_time
        Returns (has_conflict, conflicting_appointment).
        """
        active_statuses = ["CONFIRMED", "PENDING_CONFIRMATION"]

        qs = Appointment.objects.filter(
            doctor_id=doctor_id,
            status__in=active_statuses,
        ).select_related("clinic")

        if exclude_appointment_id:
            qs = qs.exclude(id=exclude_appointment_id)

        for appt in qs:
            appt_start = appt.start_at
            appt_end = appt.end_at

            if appt_start and appt_end:
                if appt_start < end_time and appt_end > start_time:
                    logger.warning(
                        f"Cross-branch schedule conflict for doctor {doctor_id}: "
                        f"Proposed [{start_time} - {end_time}] overlaps with appointment {appt.id} at clinic '{appt.clinic.name}'."
                    )
                    return True, appt

        return False, None
