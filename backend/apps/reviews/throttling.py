from rest_framework.throttling import UserRateThrottle


class ReviewCreateRateThrottle(UserRateThrottle):
    """Limits review creation frequency per user to prevent spam."""
    scope = "review_create"


class ReviewReportRateThrottle(UserRateThrottle):
    """Limits abuse report submissions per user."""
    scope = "review_report"


class ReviewResponseRateThrottle(UserRateThrottle):
    """Limits response creation/editing frequency."""
    scope = "review_response"
