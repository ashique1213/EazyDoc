from rest_framework.throttling import UserRateThrottle


class PatientSensitiveRateThrottle(UserRateThrottle):
    """Limits sensitive patient account actions (password changes, deletion requests, data exports)."""
    scope = "patient_sensitive"
