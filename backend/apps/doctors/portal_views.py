import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from config.validators import parse_date_param, validate_date_range

logger = logging.getLogger(__name__)

from apps.accounts.permissions import IsAuthenticatedUser, IsClinicStaffOrOwner, IsDoctor
from apps.appointments.models import Appointment, AppointmentStatus
from apps.appointments.services import (
    complete_appointment,
    confirm_appointment,
    mark_no_show,
)
from apps.audit_logs.services import log_audit_event
from apps.clinics.models import Clinic, ClinicStaffPermission
from apps.clinics.permissions import check_clinic_access
from apps.clinics.serializers import DoctorClinicSerializer
from apps.doctors.models import Doctor
from apps.doctors.portal_serializers import (
    ClinicTimeOffReviewSerializer,
    DoctorAppointmentActionSerializer,
    DoctorLeaveClinicSerializer,
    DoctorTimeOffCreateSerializer,
    DoctorTimeOffRequestSerializer,
)
from apps.doctors.portal_services import (
    _validate_doctor_clinic_scope,
    cancel_doctor_time_off_request,
    doctor_leave_clinic_association,
    format_doctor_appointment,
    get_doctor_availability_calendar,
    get_doctor_dashboard_payload,
    get_doctor_earnings_breakdown,
    get_doctor_earnings_overview,
    get_doctor_schedules_overview,
    review_doctor_time_off_request,
    submit_doctor_time_off_request,
)
from apps.doctors.serializers import DoctorProfileSerializer, DoctorProfileUpdateSerializer
from apps.doctors.throttling import DoctorSensitiveRateThrottle
from apps.public.pagination import StandardResultsSetPagination
from apps.reviews.models import PatientReview, ReviewStatus
from apps.reviews.serializers import PatientReviewDetailSerializer, ReviewResponseInputSerializer
from apps.reviews.services import (
    create_review_response,
    edit_review_response,
    get_doctor_rating_summary,
)
from apps.schedules.models import DoctorTimeOffRequest, TimeOffRequestStatus


def _get_authenticated_doctor(request) -> Doctor:
    doctor = Doctor.objects.filter(user=request.user).select_related("user").first()
    if not doctor:
        raise NotFound(_("Doctor profile not found for authenticated user."))
    return doctor


def _get_doctor_owned_appointment(doctor: Doctor, appointment_id) -> Appointment:
    appointment = (
        Appointment.objects.select_related("clinic", "clinic__organization", "doctor", "patient", "doctor_clinic")
        .filter(id=appointment_id)
        .first()
    )
    if not appointment:
        raise NotFound(_("Appointment not found."))
    if appointment.doctor_id != doctor.id:
        raise PermissionDenied(_("You can only access appointments assigned to your doctor profile."))
    return appointment


class DoctorDashboardView(APIView):
    """
    GET /api/v1/doctors/me/dashboard/?clinic_id=<optional>
    Modern multi-clinic practitioner dashboard overview.
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    @extend_schema(summary="Doctor Dashboard Overview", responses={200: dict})
    def get(self, request):
        doctor = _get_authenticated_doctor(request)
        clinic_id = request.query_params.get("clinic_id") or request.query_params.get("branch_id")
        payload = get_doctor_dashboard_payload(doctor, clinic_id=clinic_id)
        return Response({"success": True, **payload}, status=status.HTTP_200_OK)


class DoctorLeaveClinicView(APIView):
    """
    POST /api/v1/doctors/me/clinics/{association_id}/leave/
    Allows a doctor to end one active clinic affiliation cleanly without affecting other clinics.
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]
    throttle_classes = [DoctorSensitiveRateThrottle]

    @extend_schema(
        summary="Leave Clinic Association",
        request=DoctorLeaveClinicSerializer,
        responses={200: DoctorClinicSerializer},
    )
    def post(self, request, association_id):
        doctor = _get_authenticated_doctor(request)
        serializer = DoctorLeaveClinicSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        assoc = doctor_leave_clinic_association(
            doctor=doctor,
            association_id=association_id,
            reason=serializer.validated_data.get("reason", ""),
            actor=request.user,
            request=request,
        )
        return Response(
            {
                "success": True,
                "message": _("You have left the clinic association."),
                "data": DoctorClinicSerializer(assoc, context={"request": request}).data,
            },
            status=status.HTTP_200_OK,
        )


class DoctorPortalAppointmentsListView(APIView):
    """
    GET /api/v1/doctors/me/appointments/
    Paginated, clinic-scoped appointment management feed for the authenticated doctor.
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]
    pagination_class = StandardResultsSetPagination

    @extend_schema(
        summary="List Doctor Appointments",
        parameters=[
            OpenApiParameter(name="category", type=str, description="today | upcoming | completed | cancelled | no_show | all"),
            OpenApiParameter(name="clinic_id", type=str),
            OpenApiParameter(name="status", type=str),
            OpenApiParameter(name="payment_status", type=str),
            OpenApiParameter(name="date", type=str),
            OpenApiParameter(name="date_from", type=str),
            OpenApiParameter(name="date_to", type=str),
            OpenApiParameter(name="search", type=str),
        ],
        responses={200: dict},
    )
    def get(self, request):
        doctor = _get_authenticated_doctor(request)
        clinic_id = request.query_params.get("clinic_id") or request.query_params.get("branch_id")
        selected_assoc = _validate_doctor_clinic_scope(doctor, clinic_id)

        qs = (
            Appointment.objects.filter(doctor=doctor)
            .select_related("clinic", "clinic__organization", "doctor", "patient", "doctor_clinic")
        )
        if selected_assoc:
            qs = qs.filter(clinic=selected_assoc.clinic)

        now = timezone.now()
        category = (request.query_params.get("category") or request.query_params.get("filter") or "").strip().lower()
        if category == "upcoming":
            qs = qs.filter(
                start_at__gte=now,
                status__in=[
                    AppointmentStatus.CONFIRMED,
                    AppointmentStatus.PENDING_CONFIRMATION,
                    AppointmentStatus.RESCHEDULE_REQUIRED,
                ],
            ).order_by("start_at")
        elif category == "past":
            qs = qs.filter(start_at__lt=now).order_by("-start_at")
        elif category == "completed":
            qs = qs.filter(status=AppointmentStatus.COMPLETED).order_by("-start_at")
        elif category == "cancelled":
            qs = qs.filter(status=AppointmentStatus.CANCELLED).order_by("-start_at")
        elif category == "no_show":
            qs = qs.filter(status=AppointmentStatus.NO_SHOW).order_by("-start_at")
        elif category == "today":
            # Bounded coarse UTC window then filtered precisely by each clinic timezone
            today_candidates = qs.filter(
                start_at__gte=now - timedelta(hours=36),
                start_at__lte=now + timedelta(hours=36),
            ).order_by("start_at")
            matching_ids = []
            for appt in today_candidates:
                try:
                    ctz = ZoneInfo(appt.clinic.timezone or "Asia/Kolkata")
                except Exception:
                    ctz = ZoneInfo("Asia/Kolkata")
                if appt.start_at.astimezone(ctz).date() == now.astimezone(ctz).date():
                    matching_ids.append(appt.id)
            qs = qs.filter(id__in=matching_ids).order_by("start_at")
        else:
            qs = qs.order_by("-start_at")

        status_param = (request.query_params.get("status") or "").strip().upper()
        if status_param and status_param != "ALL" and status_param in AppointmentStatus.values:
            qs = qs.filter(status=status_param)

        payment_status = (request.query_params.get("payment_status") or "").strip().upper()
        if payment_status and payment_status != "ALL":
            qs = qs.filter(payment_status=payment_status)

        single_date = parse_date_param(request.query_params.get("date"), "date")
        if single_date:
            qs = qs.filter(start_at__date=single_date)

        date_from = parse_date_param(request.query_params.get("date_from"), "date_from")
        date_to = parse_date_param(request.query_params.get("date_to"), "date_to")
        validate_date_range(date_from, date_to)
        if date_from:
            qs = qs.filter(start_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(start_at__date__lte=date_to)

        search_val = (request.query_params.get("search") or "").strip()[:100]
        if search_val:
            qs = qs.filter(
                Q(booking_reference__icontains=search_val)
                | Q(patient__first_name__icontains=search_val)
                | Q(patient__last_name__icontains=search_val)
                | Q(clinic__name__icontains=search_val)
            )

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(qs, request)
        serialized = [format_doctor_appointment(appt, include_history=False) for appt in page]
        return paginator.get_paginated_response(serialized)


class DoctorAppointmentDetailView(APIView):
    """
    GET /api/v1/doctors/me/appointments/{appointment_id}/
    Detailed view of an appointment strictly scoped to the assigned doctor.
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    @extend_schema(summary="Get Doctor Appointment Detail", responses={200: dict})
    def get(self, request, appointment_id):
        doctor = _get_authenticated_doctor(request)
        appointment = _get_doctor_owned_appointment(doctor, appointment_id)
        return Response(
            {"success": True, "data": format_doctor_appointment(appointment, include_history=True)},
            status=status.HTTP_200_OK,
        )


class DoctorAppointmentConfirmView(APIView):
    """
    POST /api/v1/doctors/me/appointments/{appointment_id}/confirm/
    Allows the assigned doctor to confirm a pending consultation.
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    @extend_schema(summary="Doctor Confirm Appointment", request=DoctorAppointmentActionSerializer, responses={200: dict})
    def post(self, request, appointment_id):
        doctor = _get_authenticated_doctor(request)
        appointment = _get_doctor_owned_appointment(doctor, appointment_id)
        serializer = DoctorAppointmentActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated = confirm_appointment(
            appointment,
            request.user,
            reason=serializer.validated_data.get("reason", ""),
        )
        log_audit_event(
            action="DOCTOR_APPOINTMENT_CONFIRMED",
            resource_type="Appointment",
            resource_id=str(updated.id),
            clinic_id=str(updated.clinic_id),
            actor=request.user,
            request=request,
            details={"booking_reference": updated.booking_reference},
        )
        return Response(
            {"success": True, "message": _("Appointment confirmed."), "data": format_doctor_appointment(updated, include_history=True)},
            status=status.HTTP_200_OK,
        )


class DoctorAppointmentCompleteView(APIView):
    """
    POST /api/v1/doctors/me/appointments/{appointment_id}/complete/
    Marks an assigned consultation as COMPLETED cleanly (prevents duplicates and invalid transitions).
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    @extend_schema(summary="Doctor Complete Appointment", responses={200: dict})
    def post(self, request, appointment_id):
        doctor = _get_authenticated_doctor(request)
        appointment = _get_doctor_owned_appointment(doctor, appointment_id)
        updated = complete_appointment(appointment, request.user)

        log_audit_event(
            action="DOCTOR_APPOINTMENT_COMPLETED",
            resource_type="Appointment",
            resource_id=str(updated.id),
            clinic_id=str(updated.clinic_id),
            actor=request.user,
            request=request,
            details={"booking_reference": updated.booking_reference},
        )
        return Response(
            {"success": True, "message": _("Appointment marked as completed."), "data": format_doctor_appointment(updated, include_history=True)},
            status=status.HTTP_200_OK,
        )


class DoctorAppointmentNoShowView(APIView):
    """
    POST /api/v1/doctors/me/appointments/{appointment_id}/no-show/
    Marks an assigned appointment where patient did not attend as NO_SHOW.
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    @extend_schema(summary="Doctor Mark Appointment No-Show", responses={200: dict})
    def post(self, request, appointment_id):
        doctor = _get_authenticated_doctor(request)
        appointment = _get_doctor_owned_appointment(doctor, appointment_id)
        updated = mark_no_show(appointment, request.user)

        log_audit_event(
            action="DOCTOR_APPOINTMENT_NO_SHOW",
            resource_type="Appointment",
            resource_id=str(updated.id),
            clinic_id=str(updated.clinic_id),
            actor=request.user,
            request=request,
            details={"booking_reference": updated.booking_reference},
        )
        return Response(
            {"success": True, "message": _("Appointment marked as No-Show."), "data": format_doctor_appointment(updated, include_history=True)},
            status=status.HTTP_200_OK,
        )


class DoctorSchedulesOverviewView(APIView):
    """
    GET /api/v1/doctors/me/schedules/?clinic_id=<optional>
    Clinic-scoped recurring schedules, buffer intervals, blocked slots, and approved leaves.
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    @extend_schema(summary="Doctor Schedules Overview", responses={200: dict})
    def get(self, request):
        doctor = _get_authenticated_doctor(request)
        clinic_id = request.query_params.get("clinic_id")
        data = get_doctor_schedules_overview(doctor, clinic_id=clinic_id)
        return Response({"success": True, **data}, status=status.HTTP_200_OK)


class DoctorAvailabilityCalendarView(APIView):
    """
    GET /api/v1/doctors/me/availability/?clinic_id=<opt>&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD
    Uses the authoritative schedule availability engine across affiliated clinics.
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    @extend_schema(summary="Doctor Multi-Clinic Availability Calendar", responses={200: dict})
    def get(self, request):
        doctor = _get_authenticated_doctor(request)
        clinic_id = request.query_params.get("clinic_id")
        today = timezone.now().date()

        start_param = request.query_params.get("start_date") or request.query_params.get("date")
        start_date = parse_date(start_param) if start_param else today
        if not start_date:
            raise ValidationError({"start_date": _("Invalid start_date. Expected YYYY-MM-DD.")})

        end_param = request.query_params.get("end_date")
        if end_param:
            end_date = parse_date(end_param)
            if not end_date:
                raise ValidationError({"end_date": _("Invalid end_date. Expected YYYY-MM-DD.")})
        else:
            view_mode = (request.query_params.get("view") or "week").lower()
            if view_mode == "day":
                end_date = start_date
            elif view_mode == "month":
                end_date = start_date + timedelta(days=29)
            else:
                end_date = start_date + timedelta(days=6)

        calendar_data = get_doctor_availability_calendar(
            doctor=doctor,
            start_date=start_date,
            end_date=end_date,
            clinic_id=clinic_id,
        )
        return Response({"success": True, **calendar_data}, status=status.HTTP_200_OK)


class DoctorTimeOffListCreateView(APIView):
    """
    GET /api/v1/doctors/me/time-off/
    POST /api/v1/doctors/me/time-off/
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]
    throttle_classes = [DoctorSensitiveRateThrottle]

    @extend_schema(summary="List Doctor Time-Off Requests", responses={200: DoctorTimeOffRequestSerializer(many=True)})
    def get(self, request):
        doctor = _get_authenticated_doctor(request)
        qs = DoctorTimeOffRequest.objects.filter(doctor=doctor).select_related(
            "doctor", "clinic", "reviewed_by"
        )
        clinic_id = request.query_params.get("clinic_id")
        if clinic_id:
            _validate_doctor_clinic_scope(doctor, clinic_id)
            qs = qs.filter(clinic_id=clinic_id)

        status_param = (request.query_params.get("status") or "").strip().upper()
        if status_param and status_param in TimeOffRequestStatus.values:
            qs = qs.filter(status=status_param)

        serializer = DoctorTimeOffRequestSerializer(qs.order_by("-created_at"), many=True)
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_200_OK)

    @extend_schema(summary="Submit Doctor Time-Off Request", request=DoctorTimeOffCreateSerializer, responses={201: dict})
    def post(self, request):
        doctor = _get_authenticated_doctor(request)
        serializer = DoctorTimeOffCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        result = submit_doctor_time_off_request(
            doctor=doctor,
            clinic_id=data["clinic_id"],
            leave_type=data["leave_type"],
            start_datetime=data["start_datetime"],
            end_datetime=data["end_datetime"],
            reason=data["reason"],
            notes=data.get("notes", ""),
            actor=request.user,
            request=request,
        )
        return Response(
            {
                "success": True,
                "message": _("Time-off request submitted for clinic review."),
                "affected_appointments_count": result["affected_appointments_count"],
                "data": DoctorTimeOffRequestSerializer(result["request"]).data,
            },
            status=status.HTTP_201_CREATED,
        )


class DoctorTimeOffDetailView(APIView):
    """
    GET / PATCH / DELETE /api/v1/doctors/me/time-off/{request_id}/
    Allows inspecting or cancelling a doctor's own pending time-off request.
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    def _get_obj(self, doctor: Doctor, request_id):
        obj = (
            DoctorTimeOffRequest.objects.select_related("doctor", "clinic", "reviewed_by")
            .filter(id=request_id)
            .first()
        )
        if not obj:
            raise NotFound(_("Time-off request not found."))
        if obj.doctor_id != doctor.id:
            raise PermissionDenied(_("You cannot access another doctor's time-off request."))
        return obj

    def get(self, request, request_id):
        doctor = _get_authenticated_doctor(request)
        obj = self._get_obj(doctor, request_id)
        return Response({"success": True, "data": DoctorTimeOffRequestSerializer(obj).data})

    def patch(self, request, request_id):
        doctor = _get_authenticated_doctor(request)
        action = (request.data.get("action") or request.data.get("status") or "").strip().upper()
        if action not in ("CANCEL", "CANCELLED"):
            raise ValidationError({"status": _("Doctors can only cancel pending requests via PATCH.")})
        obj = cancel_doctor_time_off_request(doctor, request_id, actor=request.user, request=request)
        return Response({"success": True, "data": DoctorTimeOffRequestSerializer(obj).data})

    def delete(self, request, request_id):
        doctor = _get_authenticated_doctor(request)
        obj = cancel_doctor_time_off_request(doctor, request_id, actor=request.user, request=request)
        return Response({"success": True, "data": DoctorTimeOffRequestSerializer(obj).data})


class ClinicTimeOffRequestsListView(APIView):
    """
    GET /api/v1/clinics/{clinic_id}/time-off-requests/
    Lists doctor time-off requests scoped strictly to one clinic for owner/authorized staff review.
    """
    permission_classes = [IsAuthenticatedUser, IsClinicStaffOrOwner]

    def get(self, request, clinic_id):
        clinic = Clinic.objects.filter(id=clinic_id).first()
        if not clinic:
            raise NotFound(_("Clinic not found."))
        if not check_clinic_access(request.user, clinic, required_permission=ClinicStaffPermission.MANAGE_SCHEDULES):
            raise PermissionDenied(_("You do not have permission to view doctor time-off requests for this clinic."))

        qs = DoctorTimeOffRequest.objects.filter(clinic=clinic).select_related(
            "doctor", "clinic", "reviewed_by"
        )
        status_param = (request.query_params.get("status") or "").strip().upper()
        if status_param and status_param in TimeOffRequestStatus.values:
            qs = qs.filter(status=status_param)

        return Response(
            {"success": True, "data": DoctorTimeOffRequestSerializer(qs.order_by("-created_at"), many=True).data}
        )


class ClinicTimeOffReviewView(APIView):
    """
    POST /api/v1/clinics/{clinic_id}/time-off-requests/{request_id}/approve/
    POST /api/v1/clinics/{clinic_id}/time-off-requests/{request_id}/reject/
    """
    permission_classes = [IsAuthenticatedUser, IsClinicStaffOrOwner]
    decision = "APPROVE"

    def post(self, request, clinic_id, request_id):
        clinic = Clinic.objects.filter(id=clinic_id).first()
        if not clinic:
            raise NotFound(_("Clinic not found."))
        if not check_clinic_access(request.user, clinic, required_permission=ClinicStaffPermission.MANAGE_SCHEDULES):
            raise PermissionDenied(_("You do not have permission to view doctor time-off requests for this clinic."))

        serializer = ClinicTimeOffReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = review_doctor_time_off_request(
            time_off_id=request_id,
            clinic=clinic,
            reviewer=request.user,
            decision=self.decision,
            review_notes=serializer.validated_data.get("review_notes", ""),
            request=request,
        )
        return Response(
            {
                "success": True,
                "flagged_appointments_count": result["flagged_appointments_count"],
                "data": DoctorTimeOffRequestSerializer(result["request"]).data,
            },
            status=status.HTTP_200_OK,
        )


class DoctorEarningsOverviewView(APIView):
    """
    GET /api/v1/doctors/me/earnings/?clinic_id=<opt>&date_from=&date_to=
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    def get(self, request):
        doctor = _get_authenticated_doctor(request)
        clinic_id = request.query_params.get("clinic_id")
        date_from = parse_date_param(request.query_params.get("date_from"), "date_from")
        date_to = parse_date_param(request.query_params.get("date_to"), "date_to")
        validate_date_range(date_from, date_to)
        payload = get_doctor_earnings_overview(
            doctor=doctor, clinic_id=clinic_id, date_from=date_from, date_to=date_to
        )
        return Response({"success": True, **payload}, status=status.HTTP_200_OK)


class DoctorEarningsBreakdownView(APIView):
    """
    GET /api/v1/doctors/me/earnings/breakdown/?clinic_id=<opt>&date_from=&date_to=
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    def get(self, request):
        doctor = _get_authenticated_doctor(request)
        clinic_id = request.query_params.get("clinic_id")
        date_from = parse_date_param(request.query_params.get("date_from"), "date_from")
        date_to = parse_date_param(request.query_params.get("date_to"), "date_to")
        validate_date_range(date_from, date_to)
        payload = get_doctor_earnings_breakdown(
            doctor=doctor, clinic_id=clinic_id, date_from=date_from, date_to=date_to
        )
        return Response({"success": True, **payload}, status=status.HTTP_200_OK)


class DoctorPortalReviewsListView(APIView):
    """
    GET /api/v1/doctors/me/reviews/?clinic_id=<opt>&rating=<opt>&awaiting_response=<opt>
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]
    pagination_class = StandardResultsSetPagination

    def get(self, request):
        doctor = _get_authenticated_doctor(request)
        clinic_id = request.query_params.get("clinic_id")
        selected_assoc = _validate_doctor_clinic_scope(doctor, clinic_id)

        qs = PatientReview.objects.filter(
            doctor=doctor,
            status=ReviewStatus.PUBLISHED,
        ).select_related("patient", "doctor", "clinic", "organization", "appointment", "response")

        if selected_assoc:
            qs = qs.filter(clinic=selected_assoc.clinic)

        rating = request.query_params.get("rating")
        if rating and str(rating).isdigit() and 1 <= int(rating) <= 5:
            qs = qs.filter(overall_rating=int(rating))

        awaiting = request.query_params.get("awaiting_response")
        if awaiting in ("true", "1", "True"):
            qs = qs.filter(response__isnull=True)

        qs = qs.order_by("-created_at", "-id")
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(qs, request)
        serializer = PatientReviewDetailSerializer(page, many=True, context={"request": request})
        res = paginator.get_paginated_response(serializer.data)
        res.data["rating_summary"] = get_doctor_rating_summary(doctor)
        return res


class DoctorPortalReviewResponseView(APIView):
    """
    POST / PATCH /api/v1/doctors/me/reviews/{review_id}/response/
    Delegates to review service layer (doctor can only respond to own published reviews).
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    def post(self, request, review_id):
        doctor = _get_authenticated_doctor(request)
        review = PatientReview.objects.select_related("doctor").filter(id=review_id).first()
        if not review:
            raise NotFound(_("Review not found."))
        if review.doctor_id != doctor.id:
            raise PermissionDenied(_("You can only respond to reviews for your own consultations."))

        serializer = ReviewResponseInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resp_obj = create_review_response(
            review_id=review.id,
            responder=request.user,
            response_text=serializer.validated_data["response_text"],
            request=request,
        )
        return Response(
            {"success": True, "response_text": resp_obj.response_text, "id": str(resp_obj.id)},
            status=status.HTTP_201_CREATED,
        )

    def patch(self, request, review_id):
        doctor = _get_authenticated_doctor(request)
        review = PatientReview.objects.select_related("doctor").filter(id=review_id).first()
        if not review:
            raise NotFound(_("Review not found."))
        if review.doctor_id != doctor.id:
            raise PermissionDenied(_("You can only respond to reviews for your own consultations."))

        serializer = ReviewResponseInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resp_obj = edit_review_response(
            review_id=review.id,
            responder=request.user,
            response_text=serializer.validated_data["response_text"],
            request=request,
        )
        return Response(
            {"success": True, "response_text": resp_obj.response_text, "id": str(resp_obj.id)},
            status=status.HTTP_200_OK,
        )


class DoctorPortalProfileView(APIView):
    """
    GET / PATCH /api/v1/doctors/me/profile/
    Provides explicit doctor portal profile management while reusing DoctorProfileUpdateSerializer
    (prevents verification tampering, preserves re-verification on registration updates,
    and rejects role tampering).
    """
    permission_classes = [IsAuthenticatedUser, IsDoctor]

    def get(self, request):
        doctor = _get_authenticated_doctor(request)
        return Response(
            {"success": True, "data": DoctorProfileSerializer(doctor, context={"request": request}).data},
            status=status.HTTP_200_OK,
        )

    def patch(self, request):
        doctor = _get_authenticated_doctor(request)
        protected_keys = {"role", "is_verified", "verification_status", "verified_by", "verified_at", "is_staff", "is_superuser"}
        tampered = protected_keys.intersection(set(request.data.keys()))
        if tampered:
            raise ValidationError(
                {k: _("This field cannot be modified by the doctor.") for k in sorted(tampered)}
            )

        serializer = DoctorProfileUpdateSerializer(
            doctor, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()

        log_audit_event(
            action="DOCTOR_PROFILE_UPDATED",
            resource_type="Doctor",
            resource_id=str(updated.id),
            actor=request.user,
            request=request,
            details={"updated_fields": list(request.data.keys()), "status": updated.verification_status},
        )
        return Response(
            {
                "success": True,
                "message": _("Professional profile updated successfully."),
                "data": DoctorProfileSerializer(updated, context={"request": request}).data,
            },
            status=status.HTTP_200_OK,
        )
