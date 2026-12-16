from rest_framework.throttling import UserRateThrottle


class DoctorSensitiveRateThrottle(UserRateThrottle):
    """Rate limits sensitive doctor portal mutations (e.g. time-off requests, profile edits, leave actions)."""
    scope = "doctor_sensitive"
