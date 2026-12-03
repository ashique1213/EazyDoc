from django.contrib import admin
from .models import AccountDeletionRequest, PatientFavoriteDoctor, PatientProfile


@admin.register(PatientProfile)
class PatientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "city", "state", "phone_verified", "review_display_preference", "updated_at")
    search_fields = ("user__email", "user__first_name", "user__last_name", "city")
    readonly_fields = ("created_at", "updated_at", "phone_verified_at")


@admin.register(PatientFavoriteDoctor)
class PatientFavoriteDoctorAdmin(admin.ModelAdmin):
    list_display = ("patient", "doctor", "created_at")
    search_fields = ("patient__email", "doctor__full_name")
    readonly_fields = ("created_at",)


@admin.register(AccountDeletionRequest)
class AccountDeletionRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "status", "identity_confirmed", "retention_acknowledged", "requested_at", "reviewed_at")
    list_filter = ("status", "requested_at")
    search_fields = ("user__email", "reason")
    readonly_fields = ("requested_at",)
