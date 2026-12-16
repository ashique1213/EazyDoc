import os
from datetime import timedelta
from pathlib import Path
import environ

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
# Look for .env in project root (two levels above BASE_DIR) or BASE_DIR
env_file = BASE_DIR.parent / ".env"
if not env_file.exists():
    env_file = BASE_DIR / ".env"
if env_file.exists():
    environ.Env.read_env(env_file)

# Security & Core
SECRET_KEY = env("SECRET_KEY", default="django-insecure-eazydoc-foundation-key-dev-only")
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

# Custom User Model
AUTH_USER_MODEL = "accounts.User"

# Application definition
DJANGO_APPS = [
    "daphne",  # Must be loaded before staticfiles for Channels ASGI
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "django_celery_beat",
    "channels",
]

LOCAL_APPS = [
    "apps.accounts.apps.AccountsConfig",
    "apps.clinics.apps.ClinicsConfig",
    "apps.doctors.apps.DoctorsConfig",
    "apps.patients.apps.PatientsConfig",
    "apps.appointments.apps.AppointmentsConfig",
    "apps.schedules.apps.SchedulesConfig",
    "apps.consultations.apps.ConsultationsConfig",
    "apps.prescriptions.apps.PrescriptionsConfig",
    "apps.payments.apps.PaymentsConfig",
    "apps.notifications.apps.NotificationsConfig",
    "apps.documents.apps.DocumentsConfig",
    "apps.reviews.apps.ReviewsConfig",
    "apps.analytics.apps.AnalyticsConfig",
    "apps.audit_logs.apps.AuditLogsConfig",
    "apps.public.apps.PublicConfig",
    "apps.subscriptions.apps.SubscriptionsConfig",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "config.middleware.RequestIDMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Database - configured via DATABASE_URL or individual env vars
DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default=f"postgresql://{env('DATABASE_USER', default='eazydoc_user')}:{env('DATABASE_PASSWORD', default='eazydoc_password')}@{env('DATABASE_HOST', default='localhost')}:{env('DATABASE_PORT', default='5432')}/{env('DATABASE_NAME', default='eazydoc_db')}",
    )
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# CORS & CSRF Configuration
CORS_ALLOWED_ORIGINS = env.list(
    "CORS_ALLOWED_ORIGINS",
    default=["http://localhost:5173", "http://127.0.0.1:5173"],
)
CORS_ALLOW_CREDENTIALS = True
CORS_EXPOSE_HEADERS = ["X-Request-ID"]

CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS",
    default=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost", "http://127.0.0.1"],
)

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "apps.accounts.authentication.CookieJWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "EXCEPTION_HANDLER": "apps.accounts.exceptions.custom_exception_handler",
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/minute",
        "user": "1000/minute",
        "auth_login": "10/minute",
        "auth_register": "10/minute",
        "auth_password_reset": "5/minute",
        "auth_verification": "10/minute",
        "review_create": "10/hour",
        "review_report": "15/hour",
        "review_response": "30/hour",
        "patient_sensitive": "20/hour",
        "doctor_sensitive": "30/hour",
    },
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}

# Simple JWT Configuration
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_LIFETIME_MINUTES", default=15)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_LIFETIME_DAYS", default=7)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# JWT Cookie Configuration
JWT_AUTH_COOKIE = "access_token"
JWT_AUTH_REFRESH_COOKIE = "refresh_token"
JWT_AUTH_COOKIE_SECURE = env.bool("JWT_AUTH_COOKIE_SECURE", default=not DEBUG)
JWT_AUTH_COOKIE_SAME_SITE = "Lax"
JWT_AUTH_REFRESH_COOKIE_PATH = "/api/v1/auth/"

# drf-spectacular OpenAPI Documentation
SPECTACULAR_SETTINGS = {
    "TITLE": "EazyDoc SaaS API",
    "DESCRIPTION": "Multi-Clinic Doctor Appointment & Healthcare Practice Management Platform",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
}

# Redis & Celery
REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default=REDIS_URL)
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", default="redis://localhost:6379/1")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TIME_LIMIT = 300  # 5 minutes maximum hard execution time
CELERY_TASK_SOFT_TIME_LIMIT = 240  # 4 minutes soft execution time
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1

# Django Channels Layer (Redis)
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [REDIS_URL],
        },
    },
}

# Structured Logging Configuration
LOG_FORMAT = env("LOG_FORMAT", default="verbose")
LOG_LEVEL = env("LOG_LEVEL", default="INFO")
LOG_TO_FILE = env.bool("LOG_TO_FILE", default=False)
LOG_FILE_PATH = env("LOG_FILE_PATH", default=str(BASE_DIR / "logs" / "eazydoc.log"))

ACTIVE_LOG_HANDLERS = ["console"]
LOGGING_HANDLERS = {
    "console": {
        "class": "logging.StreamHandler",
        "formatter": LOG_FORMAT,
        "filters": ["request_id", "sensitive_data"],
    },
}
if LOG_TO_FILE:
    Path(LOG_FILE_PATH).parent.mkdir(parents=True, exist_ok=True)
    LOGGING_HANDLERS["file"] = {
        "class": "logging.handlers.RotatingFileHandler",
        "filename": LOG_FILE_PATH,
        "maxBytes": 10 * 1024 * 1024,
        "backupCount": 5,
        "encoding": "utf-8",
        "formatter": LOG_FORMAT,
        "filters": ["request_id", "sensitive_data"],
    }
    ACTIVE_LOG_HANDLERS.append("file")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {
            "()": "config.logging.RequestIDFilter",
        },
        "sensitive_data": {
            "()": "config.logging.SensitiveDataFilter",
        },
    },
    "formatters": {
        "json": {
            "()": "config.logging.StructuredJSONFormatter",
        },
        "verbose": {
            "format": "[{asctime}] [{levelname}] [{request_id}] [{name}:{lineno}] {message}",
            "style": "{",
        },
        "simple": {
            "format": "[{levelname}] [{request_id}] {message}",
            "style": "{",
        },
    },
    "handlers": LOGGING_HANDLERS,
    "loggers": {
        "django": {
            "handlers": ACTIVE_LOG_HANDLERS,
            "level": "INFO",
            "propagate": False,
        },
        "django.request": {
            "handlers": ACTIVE_LOG_HANDLERS,
            "level": "INFO",
            "propagate": False,
        },
        "django.security": {
            "handlers": ACTIVE_LOG_HANDLERS,
            "level": "WARNING",
            "propagate": False,
        },
        "apps": {
            "handlers": ACTIVE_LOG_HANDLERS,
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "celery": {
            "handlers": ACTIVE_LOG_HANDLERS,
            "level": "INFO",
            "propagate": False,
        },
        "security": {
            "handlers": ACTIVE_LOG_HANDLERS,
            "level": "INFO",
            "propagate": False,
        },
    },
}

# Razorpay & Payments Configuration
from decimal import Decimal

RAZORPAY_KEY_ID = env("RAZORPAY_KEY_ID", default="rzp_test_placeholder_key_id")
RAZORPAY_KEY_SECRET = env("RAZORPAY_KEY_SECRET", default="placeholder_secret_key_not_used_in_day2")
RAZORPAY_WEBHOOK_SECRET = env("RAZORPAY_WEBHOOK_SECRET", default="")
RAZORPAY_CURRENCY = env("RAZORPAY_CURRENCY", default="INR")

# Platform Commission & Reservation Settings
PLATFORM_DEFAULT_COMMISSION_RATE = Decimal(str(env("PLATFORM_DEFAULT_COMMISSION_RATE", default="5.00")))
PAYMENT_RESERVATION_TIMEOUT_MINUTES = env.int("PAYMENT_RESERVATION_TIMEOUT_MINUTES", default=15)

# Patient Reviews Settings
REVIEW_EDIT_WINDOW_DAYS = env.int("REVIEW_EDIT_WINDOW_DAYS", default=7)

# Email Settings
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", default="smtp.gmail.com")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="EazyDoc Healthcare <noreply@eazydoc.com>")

# Appointment Reminder Windows Configuration
# Offsets in hours before appointment start time in the clinic's local timezone
NOTIFICATION_REMINDER_WINDOWS = [
    {"type": "REMINDER_24H", "offset_hours": 24, "label": "24 hours before"},
    {"type": "REMINDER_2H", "offset_hours": 2, "label": "2 hours before"},
]

# Celery Beat Periodic Task Schedules
CELERY_BEAT_SCHEDULE = {
    "process-appointment-reminders": {
        "task": "apps.notifications.tasks.process_due_appointment_reminders",
        "schedule": 60.0,  # Run every 60 seconds
    },
    "check-expiring-trials": {
        "task": "apps.subscriptions.tasks.check_expiring_trials_task",
        "schedule": 86400.0,  # Run daily
    },
    "check-subscription-renewals-and-expiry": {
        "task": "apps.subscriptions.tasks.check_subscription_renewals_and_expiry_task",
        "schedule": 86400.0,  # Run daily
    },
}
