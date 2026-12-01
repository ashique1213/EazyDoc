from django.urls import path
from .views import PublicBranchRatingSummaryView, PublicBranchReviewsListView

app_name = "branches"

urlpatterns = [
    path("<uuid:branch_id>/reviews/", PublicBranchReviewsListView.as_view(), name="branch-reviews"),
    path("<uuid:branch_id>/rating/", PublicBranchRatingSummaryView.as_view(), name="branch-rating"),
]
