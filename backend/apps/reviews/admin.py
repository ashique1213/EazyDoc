from django.contrib import admin
from .models import PatientReview, ReviewAuditLog, ReviewReport, ReviewResponse


class ReviewResponseInline(admin.StackedInline):
    model = ReviewResponse
    extra = 0
    readonly_fields = ("created_at", "updated_at")


class ReviewAuditLogInline(admin.TabularInline):
    model = ReviewAuditLog
    extra = 0
    readonly_fields = ("actor", "actor_role", "action", "previous_status", "new_status", "metadata", "created_at")
    can_delete = False


@admin.register(PatientReview)
class PatientReviewAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "overall_rating",
        "doctor",
        "clinic",
        "status",
        "is_verified_booking",
        "created_at",
    )
    list_filter = ("status", "overall_rating", "is_verified_booking", "created_at")
    search_fields = ("review_title", "review_text", "doctor__full_name", "clinic__name", "patient__email")
    readonly_fields = ("created_at", "updated_at", "moderated_at")
    inlines = [ReviewResponseInline, ReviewAuditLogInline]


@admin.register(ReviewResponse)
class ReviewResponseAdmin(admin.ModelAdmin):
    list_display = ("id", "review", "responder", "responder_role", "created_at", "updated_at")
    search_fields = ("response_text", "responder__email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(ReviewReport)
class ReviewReportAdmin(admin.ModelAdmin):
    list_display = ("id", "review", "reported_by", "reason", "status", "created_at", "resolved_at")
    list_filter = ("status", "reason", "created_at")
    search_fields = ("description", "moderation_note", "reported_by__email")
    readonly_fields = ("created_at", "resolved_at")


@admin.register(ReviewAuditLog)
class ReviewAuditLogAdmin(admin.ModelAdmin):
    list_display = ("id", "review", "action", "actor", "actor_role", "previous_status", "new_status", "created_at")
    list_filter = ("action", "created_at")
    readonly_fields = [f.name for f in ReviewAuditLog._meta.fields]
