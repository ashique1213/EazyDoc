import logging
import uuid
from datetime import datetime, time
from zoneinfo import ZoneInfo
from django.db.models import Avg, Count, Prefetch, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from config.validators import parse_date_param, parse_int_param, parse_uuid_param, validate_date_range

logger = logging.getLogger(__name__)

from apps.accounts.permissions import IsAuthenticatedUser, IsPatient
from apps.appointments.models import Appointment, AppointmentStatus
from apps.audit_logs.services import log_audit_event
from apps.clinics.models import DoctorClinic, DoctorClinicStatus, ClinicStatus
from apps.notifications.models import NotificationPreference
from apps.notifications.serializers import NotificationPreferenceSerializer
from apps.public.pagination import StandardResultsSetPagination
from .models import AccountDeletionRequest, PatientFavoriteDoctor, PatientProfile
from .serializers import (
    AccountDeletionCreateSerializer,
    AccountDeletionRequestSerializer,
    ChangePasswordSerializer,
    PatientAppointmentSerializer,
    PatientFavoriteDoctorSerializer,
    PatientProfileImageSerializer,
    PatientProfileSerializer,
    PatientProfileUpdateSerializer,
    PatientSettingsUpdateSerializer,
)
from .services import (
    add_favorite_doctor,
    build_appointment_receipt_payload,
    change_patient_password,
    export_patient_account_data,
    get_patient_activity_items,
    get_patient_dashboard_summary,
    remove_favorite_doctor,
    render_receipt_html,
    render_receipt_pdf,
    submit_account_deletion_request,
    update_patient_profile,
)
from .throttling import PatientSensitiveRateThrottle


class PatientDashboardView(APIView):
    """
    GET /api/v1/patients/dashboard/
    Returns KPI stats, upcoming appointments (with cutoff/payment/review metadata),
    and recent activity feed for the authenticated patient.
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]

    @extend_schema(summary="Patient Portal Dashboard", responses={200: dict})
    def get(self, request):
        summary = get_patient_dashboard_summary(request.user)
        upcoming_serialized = PatientAppointmentSerializer(
            summary["upcoming_appointments"],
            many=True,
            context={"request": request},
        ).data

        return Response(
            {
                "success": True,
                "kpis": summary["kpis"],
                "upcoming_appointments": upcoming_serialized,
                "recent_activity": summary["recent_activity"],
            },
            status=status.HTTP_200_OK,
        )


class PatientActivityListView(APIView):
    """
    GET /api/v1/patients/activity/
    Returns paginated chronological activity timeline strictly belonging to the patient.
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]

    @extend_schema(summary="Patient Activity Timeline", responses={200: dict})
    def get(self, request):
        page = parse_int_param(request.query_params.get("page"), "page", default=1, min_value=1)
        page_size = parse_int_param(
            request.query_params.get("page_size"), "page_size", default=20, min_value=1, max_value=50
        )

        all_items = get_patient_activity_items(request.user, limit=200)
        total = len(all_items)
        start = (page - 1) * page_size
        end = start + page_size
        total_pages = max(1, (total + page_size - 1) // page_size)

        return Response(
            {
                "count": total,
                "total_pages": total_pages,
                "current_page": page,
                "page_size": page_size,
                "results": all_items[start:end],
            },
            status=status.HTTP_200_OK,
        )


class PatientAppointmentsListView(APIView):
    """
    GET /api/v1/patients/appointments/
    Comprehensive filtered & paginated appointment history for the patient.
    Supports category (upcoming|completed|cancelled|no_show|all), status, payment_status,
    doctor_id, clinic_id, branch_id, date_from, date_to, search (booking_reference/doctor/clinic), ordering.
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]
    pagination_class = StandardResultsSetPagination

    @extend_schema(
        summary="Patient Self-Service Appointments List",
        parameters=[
            OpenApiParameter(name="category", type=str, description="upcoming|completed|cancelled|no_show|all"),
            OpenApiParameter(name="status", type=str),
            OpenApiParameter(name="payment_status", type=str),
            OpenApiParameter(name="doctor_id", type=str),
            OpenApiParameter(name="clinic_id", type=str),
            OpenApiParameter(name="date_from", type=str, description="YYYY-MM-DD"),
            OpenApiParameter(name="date_to", type=str, description="YYYY-MM-DD"),
            OpenApiParameter(name="search", type=str, description="Booking reference, doctor, or clinic"),
            OpenApiParameter(name="ordering", type=str, description="start_at | -start_at | -created_at"),
        ],
        responses={200: PatientAppointmentSerializer(many=True)},
    )
    def get(self, request):
        now = timezone.now()
        qs = (
            Appointment.objects.filter(patient=request.user)
            .select_related("doctor", "clinic", "clinic__organization", "review")
            .prefetch_related("payments")
        )

        category = (request.query_params.get("category") or "").strip().lower()
        if category == "upcoming":
            qs = qs.filter(
                start_at__gte=now,
                status__in=[
                    AppointmentStatus.CONFIRMED,
                    AppointmentStatus.PENDING_CONFIRMATION,
                    AppointmentStatus.RESCHEDULE_REQUIRED,
                ],
            )
        elif category == "completed":
            qs = qs.filter(status=AppointmentStatus.COMPLETED)
        elif category == "cancelled":
            qs = qs.filter(status=AppointmentStatus.CANCELLED)
        elif category == "no_show":
            qs = qs.filter(status=AppointmentStatus.NO_SHOW)

        status_param = (request.query_params.get("status") or "").strip().upper()
        if status_param and status_param != "ALL":
            qs = qs.filter(status=status_param)

        pay_status = (request.query_params.get("payment_status") or "").strip().upper()
        if pay_status and pay_status != "ALL":
            qs = qs.filter(payment_status=pay_status)

        doctor_id = parse_uuid_param(request.query_params.get("doctor_id"), "doctor_id")
        if doctor_id:
            qs = qs.filter(doctor_id=doctor_id)

        clinic_id = parse_uuid_param(
            request.query_params.get("clinic_id") or request.query_params.get("branch_id"),
            "clinic_id",
        )
        if clinic_id:
            qs = qs.filter(clinic_id=clinic_id)

        df = parse_date_param(request.query_params.get("date_from"), "date_from")
        dt = parse_date_param(request.query_params.get("date_to"), "date_to")
        validate_date_range(df, dt)
        if df:
            qs = qs.filter(start_at__date__gte=df)
        if dt:
            qs = qs.filter(start_at__date__lte=dt)

        search = (request.query_params.get("search") or "").strip()[:100]
        if search:
            qs = qs.filter(
                Q(booking_reference__icontains=search)
                | Q(doctor__full_name__icontains=search)
                | Q(clinic__name__icontains=search)
                | Q(clinic__city__icontains=search)
            )

        ordering = (request.query_params.get("ordering") or "").strip()
        if ordering == "start_at":
            qs = qs.order_by("start_at")
        elif ordering == "-created_at":
            qs = qs.order_by("-created_at")
        elif category == "upcoming" and not ordering:
            qs = qs.order_by("start_at")
        else:
            qs = qs.order_by("-start_at")

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = PatientAppointmentSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)


class PatientAppointmentDetailView(APIView):
    """
    GET /api/v1/patients/appointments/{appointment_id}/
    Patient-owned appointment detail view with strict IDOR protection.
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]

    @extend_schema(summary="Patient Appointment Detail", responses={200: PatientAppointmentSerializer})
    def get(self, request, appointment_id):
        appt = get_object_or_404(
            Appointment.objects.select_related("doctor", "clinic", "clinic__organization", "review").prefetch_related(
                "payments"
            ),
            id=appointment_id,
        )
        if appt.patient_id != request.user.id:
            raise PermissionDenied(_("You do not have permission to view this appointment."))

        return Response(
            PatientAppointmentSerializer(appt, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )


class PatientAppointmentCalendarView(APIView):
    """
    GET /api/v1/patients/appointments/calendar/?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD
    Bounded date-range endpoint returning appointments localized to each clinic's timezone
    so multi-clinic / multi-timezone appointments render on the exact local clinic date.
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]

    @extend_schema(summary="Patient Appointment Calendar Feed", responses={200: dict})
    def get(self, request):
        now_date = timezone.now().date()
        start_param = request.query_params.get("start_date")
        end_param = request.query_params.get("end_date")

        start_date = parse_date(start_param) if start_param else now_date.replace(day=1)
        if not start_date:
            raise ValidationError({"start_date": _("Invalid start_date. Expected YYYY-MM-DD.")})

        if end_param:
            end_date = parse_date(end_param)
            if not end_date:
                raise ValidationError({"end_date": _("Invalid end_date. Expected YYYY-MM-DD.")})
        else:
            # Default 42-day window covering full monthly grid
            end_date = start_date.replace(day=1)
            from datetime import timedelta
            end_date = start_date + timedelta(days=42)

        if (end_date - start_date).days > 93 or end_date < start_date:
            raise ValidationError({"detail": _("Calendar range must be between 0 and 93 days.")})

        from datetime import timedelta
        # Query +/- 1 UTC day buffer to ensure timezone shifts across midnight are never dropped
        utc_start = datetime.combine(start_date - timedelta(days=1), time.min, tzinfo=ZoneInfo("UTC"))
        utc_end = datetime.combine(end_date + timedelta(days=1), time.max, tzinfo=ZoneInfo("UTC"))

        appointments = (
            Appointment.objects.filter(
                patient=request.user,
                start_at__gte=utc_start,
                start_at__lte=utc_end,
            )
            .select_related("doctor", "clinic", "clinic__organization")
            .order_by("start_at")[:200]
        )

        events = []
        for appt in appointments:
            tz_name = appt.clinic.timezone or "Asia/Kolkata"
            try:
                clinic_tz = ZoneInfo(tz_name)
            except Exception:
                clinic_tz = ZoneInfo("Asia/Kolkata")

            local_start = appt.start_at.astimezone(clinic_tz)
            local_end = appt.end_at.astimezone(clinic_tz)
            local_date_val = local_start.date()

            if start_date <= local_date_val <= end_date:
                events.append({
                    "id": str(appt.id),
                    "booking_reference": appt.booking_reference,
                    "status": appt.status,
                    "payment_status": appt.payment_status,
                    "doctor_id": str(appt.doctor_id),
                    "doctor_name": appt.doctor.full_name,
                    "specialization": appt.doctor.specialization,
                    "clinic_id": str(appt.clinic_id),
                    "clinic_name": appt.clinic.name,
                    "branch_code": appt.clinic.branch_code,
                    "clinic_timezone": tz_name,
                    "start_at": appt.start_at.isoformat(),
                    "end_at": appt.end_at.isoformat(),
                    "local_date": local_date_val.isoformat(),
                    "local_start_time": local_start.strftime("%I:%M %p"),
                    "local_end_time": local_end.strftime("%I:%M %p"),
                })

        return Response(
            {
                "success": True,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "count": len(events),
                "events": events,
            },
            status=status.HTTP_200_OK,
        )


class PatientAppointmentReceiptView(APIView):
    """
    GET /api/v1/patients/appointments/{appointment_id}/receipt/
    Returns booking confirmation & verified payment receipt (JSON by default,
    or downloadable PDF/HTML via ?download=pdf|html when a verified payment exists).
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]

    @extend_schema(summary="Get Booking Confirmation & Payment Receipt", responses={200: dict})
    def get(self, request, appointment_id):
        appt = get_object_or_404(
            Appointment.objects.select_related("doctor", "clinic", "clinic__organization"),
            id=appointment_id,
        )
        payload = build_appointment_receipt_payload(request.user, appt)

        download_fmt = (request.query_params.get("download") or "").strip().lower()
        if download_fmt == "pdf":
            pdf_bytes = render_receipt_pdf(payload)
            filename = f"eazydoc-receipt-{appt.booking_reference}.pdf"
            resp = HttpResponse(pdf_bytes, content_type="application/pdf")
            resp["Content-Disposition"] = f'attachment; filename="{filename}"'
            return resp

        if download_fmt == "html":
            html_doc = render_receipt_html(payload)
            return HttpResponse(html_doc, content_type="text/html; charset=utf-8")

        return Response({"success": True, "data": payload}, status=status.HTTP_200_OK)


class PatientFavoriteDoctorListView(APIView):
    """
    GET /api/v1/patients/favorites/
    Lists saved doctors belonging to the authenticated patient, enriched with
    rating summaries, active clinic locations, and current availability flags.
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]

    @extend_schema(summary="List Saved Favorite Doctors", responses={200: PatientFavoriteDoctorSerializer(many=True)})
    def get(self, request):
        favs = list(
            PatientFavoriteDoctor.objects.filter(patient=request.user)
            .select_related("doctor", "doctor__user")
            .prefetch_related(
                Prefetch(
                    "doctor__clinic_associations",
                    queryset=DoctorClinic.objects.filter(
                        status=DoctorClinicStatus.ACTIVE,
                        clinic__status=ClinicStatus.APPROVED,
                    ).select_related("clinic"),
                )
            )
            .order_by("-created_at")
        )

        # Batch attach published ratings without N+1
        from apps.reviews.models import PatientReview, ReviewStatus
        doc_ids = [f.doctor_id for f in favs]
        rating_map = {}
        if doc_ids:
            for row in (
                PatientReview.objects.filter(doctor_id__in=doc_ids, status=ReviewStatus.PUBLISHED)
                .values("doctor_id")
                .annotate(avg=Avg("overall_rating"), cnt=Count("id"))
            ):
                rating_map[row["doctor_id"]] = (row["avg"], row["cnt"])

        for fav in favs:
            avg, cnt = rating_map.get(fav.doctor_id, (None, 0))
            fav.doctor.average_rating = avg
            fav.doctor.review_count = cnt

        serializer = PatientFavoriteDoctorSerializer(favs, many=True, context={"request": request})
        return Response({"success": True, "count": len(favs), "results": serializer.data}, status=status.HTTP_200_OK)


class PatientFavoriteDoctorModifyView(APIView):
    """
    POST /api/v1/patients/favorites/{doctor_id}/ — Save doctor to favorites
    DELETE /api/v1/patients/favorites/{doctor_id}/ — Remove doctor from favorites
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]

    @extend_schema(summary="Add Doctor to Favorites", responses={201: PatientFavoriteDoctorSerializer})
    def post(self, request, doctor_id):
        fav = add_favorite_doctor(request.user, doctor_id, request=request)
        fav = (
            PatientFavoriteDoctor.objects.select_related("doctor", "doctor__user")
            .prefetch_related(
                Prefetch(
                    "doctor__clinic_associations",
                    queryset=DoctorClinic.objects.filter(
                        status=DoctorClinicStatus.ACTIVE,
                        clinic__status=ClinicStatus.APPROVED,
                    ).select_related("clinic"),
                )
            )
            .get(id=fav.id)
        )
        serializer = PatientFavoriteDoctorSerializer(fav, context={"request": request})
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_201_CREATED)

    @extend_schema(summary="Remove Doctor from Favorites", responses={200: dict})
    def delete(self, request, doctor_id):
        remove_favorite_doctor(request.user, doctor_id, request=request)
        return Response({"success": True, "message": _("Doctor removed from saved favorites.")}, status=status.HTTP_200_OK)


class PatientProfileView(APIView):
    """
    GET /api/v1/patients/profile/
    PATCH /api/v1/patients/profile/
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]

    @extend_schema(summary="Get Patient Profile", responses={200: PatientProfileSerializer})
    def get(self, request):
        profile = PatientProfile.get_for_user(request.user)
        return Response(
            {"success": True, "data": PatientProfileSerializer(profile, context={"request": request}).data},
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        summary="Update Patient Profile",
        request=PatientProfileUpdateSerializer,
        responses={200: PatientProfileSerializer},
    )
    def patch(self, request):
        serializer = PatientProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        profile = update_patient_profile(
            request.user,
            serializer.validated_data,
            request=request,
        )
        return Response(
            {"success": True, "data": PatientProfileSerializer(profile, context={"request": request}).data},
            status=status.HTTP_200_OK,
        )


class PatientProfileImageUploadView(APIView):
    """
    POST /api/v1/patients/profile/image/
    Validates and uploads patient avatar photo using configured storage backend.
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary="Upload Patient Profile Image",
        request=PatientProfileImageSerializer,
        responses={200: PatientProfileSerializer},
    )
    def post(self, request):
        serializer = PatientProfileImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        profile = PatientProfile.get_for_user(request.user)
        profile.profile_image = serializer.validated_data["profile_image"]
        profile.save(update_fields=["profile_image", "updated_at"])

        log_audit_event(
            action="PATIENT_PROFILE_IMAGE_UPDATED",
            resource_type="patient_profile",
            actor=request.user,
            resource_id=str(profile.id),
            request=request,
        )

        return Response(
            {"success": True, "data": PatientProfileSerializer(profile, context={"request": request}).data},
            status=status.HTTP_200_OK,
        )


class PatientSettingsView(APIView):
    """
    GET /api/v1/patients/settings/ — Returns account verification, NotificationPreference, and privacy settings
    PATCH /api/v1/patients/settings/ — Updates NotificationPreference + privacy settings atomically
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]

    def _build_payload(self, user, request):
        profile = PatientProfile.get_for_user(user)
        prefs = NotificationPreference.get_for_user(user)
        deletion_req = AccountDeletionRequest.objects.filter(user=user).order_by("-requested_at").first()
        return {
            "account": {
                "email": user.email,
                "is_email_verified": user.is_verified,
                "phone": user.phone,
                "phone_verified": profile.phone_verified,
            },
            "notifications": NotificationPreferenceSerializer(prefs).data,
            "privacy": {
                "review_display_preference": profile.review_display_preference,
                "default_anonymous_reviews": profile.default_anonymous_reviews,
            },
            "deletion_request": (
                AccountDeletionRequestSerializer(deletion_req).data if deletion_req else None
            ),
        }

    @extend_schema(summary="Get Patient Account, Notification & Privacy Settings", responses={200: dict})
    def get(self, request):
        return Response({"success": True, "data": self._build_payload(request.user, request)}, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Update Patient Notification & Privacy Settings",
        request=PatientSettingsUpdateSerializer,
        responses={200: dict},
    )
    def patch(self, request):
        serializer = PatientSettingsUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        prefs = NotificationPreference.get_for_user(request.user)
        pref_fields = [
            "email_enabled",
            "in_app_enabled",
            "appointment_reminders_enabled",
            "appointment_updates_enabled",
            "payment_updates_enabled",
            "clinic_announcements_enabled",
            "review_responses_enabled",
        ]
        updated_pref_fields = []
        for f in pref_fields:
            if f in data:
                setattr(prefs, f, data[f])
                updated_pref_fields.append(f)
        if updated_pref_fields:
            prefs.save(update_fields=[*updated_pref_fields, "updated_at"])

        profile = PatientProfile.get_for_user(request.user)
        updated_privacy_fields = []
        for f in ("review_display_preference", "default_anonymous_reviews"):
            if f in data:
                setattr(profile, f, data[f])
                updated_privacy_fields.append(f)
        if updated_privacy_fields:
            profile.save(update_fields=[*updated_privacy_fields, "updated_at"])

        return Response({"success": True, "data": self._build_payload(request.user, request)}, status=status.HTTP_200_OK)


class PatientChangePasswordView(APIView):
    """
    POST /api/v1/patients/settings/change-password/
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]
    throttle_classes = [PatientSensitiveRateThrottle]

    @extend_schema(
        summary="Change Patient Password",
        request=ChangePasswordSerializer,
        responses={200: dict},
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        change_patient_password(
            request.user,
            current_password=serializer.validated_data["current_password"],
            new_password=serializer.validated_data["new_password"],
            request=request,
        )
        return Response({"success": True, "message": _("Password updated successfully.")}, status=status.HTTP_200_OK)


class PatientAccountDataExportView(APIView):
    """
    GET /api/v1/patients/account/export/
    Returns sanitized JSON export of the authenticated patient's data.
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]
    throttle_classes = [PatientSensitiveRateThrottle]

    @extend_schema(summary="Export Patient Personal Data", responses={200: dict})
    def get(self, request):
        payload = export_patient_account_data(request.user, request=request)
        return Response({"success": True, "data": payload}, status=status.HTTP_200_OK)


class PatientAccountDeletionRequestView(APIView):
    """
    GET /api/v1/patients/account/deletion-request/
    POST /api/v1/patients/account/deletion-request/
    """
    permission_classes = [IsAuthenticatedUser, IsPatient]
    throttle_classes = [PatientSensitiveRateThrottle]

    @extend_schema(summary="Get Account Deletion Request Status", responses={200: dict})
    def get(self, request):
        req_obj = AccountDeletionRequest.objects.filter(user=request.user).order_by("-requested_at").first()
        return Response(
            {
                "success": True,
                "data": AccountDeletionRequestSerializer(req_obj).data if req_obj else None,
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        summary="Submit Account Deletion Request",
        request=AccountDeletionCreateSerializer,
        responses={201: AccountDeletionRequestSerializer},
    )
    def post(self, request):
        serializer = AccountDeletionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        req_obj = submit_account_deletion_request(
            user=request.user,
            password=data["password"],
            reason=data.get("reason", ""),
            deactivate_immediately=data.get("deactivate_immediately", False),
            request=request,
        )
        return Response(
            {
                "success": True,
                "message": _(
                    "Your account deletion request has been recorded. Financial, payment, "
                    "and appointment audit records are retained per regulatory requirements."
                ),
                "data": AccountDeletionRequestSerializer(req_obj).data,
            },
            status=status.HTTP_201_CREATED,
        )
