from django.urls import path
from .organization_views import (
    OrganizationListCreateView,
    OrganizationDetailView,
    OrganizationBranchListCreateView,
)

app_name = "organizations"

urlpatterns = [
    path("", OrganizationListCreateView.as_view(), name="organization-list-create"),
    path("<uuid:pk>/", OrganizationDetailView.as_view(), name="organization-detail"),
    path("<uuid:pk>/branches/", OrganizationBranchListCreateView.as_view(), name="organization-branches"),
]
