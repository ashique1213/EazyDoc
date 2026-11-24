import logging
import re
from urllib.parse import urlparse
from typing import Any, Dict
from django.core.exceptions import ValidationError

from apps.clinics.models import Clinic, ClinicBranding
from apps.subscriptions.services.entitlements import EntitlementService

logger = logging.getLogger("apps.clinics")

HEX_COLOR_REGEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


class BrandingService:
    """
    Manages white-label visual customization, color palettes, and public styling.
    """

    @classmethod
    def get_or_create_branding(cls, clinic: Clinic) -> ClinicBranding:
        """Retrieves or auto-creates default branding for a clinic branch."""
        branding, created = ClinicBranding.objects.get_or_create(
            clinic=clinic,
            defaults={
                "display_name": clinic.name,
                "description": clinic.description,
            },
        )
        return branding

    @classmethod
    def sanitize_url(cls, url: str) -> str:
        """
        Validates and sanitizes URLs against dangerous schemes (javascript:, data:).
        Allows only http and https.
        """
        if not url:
            return ""
        parsed = urlparse(url.strip())
        if parsed.scheme.lower() not in ["http", "https"]:
            raise ValidationError(f"Invalid URL scheme '{parsed.scheme}'. Only http and https are permitted.")
        return url.strip()

    @classmethod
    def validate_hex_color(cls, color: str, field_name: str) -> str:
        """Validates that a string is a 6-character hex color code."""
        if not color:
            return ""
        cleaned = color.strip()
        if not cleaned.startswith("#"):
            cleaned = f"#{cleaned}"
        if not HEX_COLOR_REGEX.match(cleaned):
            raise ValidationError({field_name: f"'{color}' is not a valid 6-character hex code (e.g. #0284c7)."})
        return cleaned.lower()

    @classmethod
    def update_branding(cls, clinic: Clinic, data: Dict[str, Any], user: Any) -> ClinicBranding:
        """
        Updates white-label branding assets and colors.
        Enforces plan entitlement checks.
        """
        can_use_wl, reason = EntitlementService.can_use_white_label(clinic)
        is_requesting_custom = data.get("is_custom_branding_enabled", True)

        if is_requesting_custom and not can_use_wl:
            raise ValidationError({"white_label": reason})

        branding = cls.get_or_create_branding(clinic)

        if "display_name" in data:
            branding.display_name = str(data["display_name"]).strip()
        if "tagline" in data:
            branding.tagline = str(data["tagline"]).strip()
        if "description" in data:
            branding.description = str(data["description"]).strip()
        if "footer_text" in data:
            branding.footer_text = str(data["footer_text"]).strip()
        if "is_custom_branding_enabled" in data:
            branding.is_custom_branding_enabled = bool(data["is_custom_branding_enabled"])

        # Validate colors
        if "primary_color" in data and data["primary_color"]:
            branding.primary_color = cls.validate_hex_color(data["primary_color"], "primary_color")
        if "secondary_color" in data and data["secondary_color"]:
            branding.secondary_color = cls.validate_hex_color(data["secondary_color"], "secondary_color")
        if "accent_color" in data and data["accent_color"]:
            branding.accent_color = cls.validate_hex_color(data["accent_color"], "accent_color")

        # Sanitize URLs
        if "logo_url" in data:
            branding.logo_url = cls.sanitize_url(data["logo_url"])
        if "header_banner_url" in data:
            branding.header_banner_url = cls.sanitize_url(data["header_banner_url"])
        if "website_url" in data:
            branding.website_url = cls.sanitize_url(data["website_url"])

        # Sanitize social links
        if "social_links" in data and isinstance(data["social_links"], dict):
            sanitized_social = {}
            for network, link in data["social_links"].items():
                if link:
                    sanitized_social[network] = cls.sanitize_url(str(link))
            branding.social_links = sanitized_social

        branding.save()
        logger.info(f"Updated branding for clinic {clinic.name} by user {user.email}")
        return branding
