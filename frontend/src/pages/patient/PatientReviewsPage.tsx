import { useState } from "react";
import { Link } from "react-router-dom";
import { MessageSquareHeart, Calendar, ArrowRight, Filter } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  ReviewCard,
  ReviewFormModal,
  useMyReviews,
  type ReviewItem,
} from "@/features/reviews";

export function PatientReviewsPage() {
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [ordering, setOrdering] = useState<string>("newest");
  const [page, setPage] = useState<number>(1);
  const [editingReview, setEditingReview] = useState<ReviewItem | null>(null);

  const { data, isLoading, isError, refetch } = useMyReviews({
    status: statusFilter || undefined,
    ordering,
    page,
  });

  const reviews = data?.results || [];
  const totalPages = data?.total_pages || 1;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Badge variant="outline" className="text-primary border-primary/30 mb-1">
            Patient Feedback
          </Badge>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            My Reviews & Ratings
          </h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Track your verified consultation reviews, edit eligible feedback within 7 days, and view provider responses.
          </p>
        </div>

        <Link to="/my-appointments">
          <Button size="sm" variant="outline" className="gap-1.5 text-xs">
            <Calendar className="h-3.5 w-3.5" />
            <span>My Appointments</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Button>
        </Link>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-card p-3.5">
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <Filter className="h-3.5 w-3.5 text-primary" />
          <span>Showing {data?.count ?? 0} review(s)</span>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select
            aria-label="Filter by moderation status"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-input bg-background px-2.5 py-1.5 text-xs"
          >
            <option value="">All Statuses</option>
            <option value="PUBLISHED">Published</option>
            <option value="FLAGGED">Flagged</option>
            <option value="HIDDEN">Hidden</option>
            <option value="REMOVED">Removed</option>
          </select>

          <select
            aria-label="Sort reviews"
            value={ordering}
            onChange={(e) => {
              setOrdering(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-input bg-background px-2.5 py-1.5 text-xs"
          >
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="highest">Highest Rating</option>
            <option value="lowest">Lowest Rating</option>
          </select>
        </div>
      </div>

      {/* Content */}
      {isLoading ? (
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-36 animate-pulse rounded-2xl border bg-card" />
          ))}
        </div>
      ) : isError ? (
        <div className="rounded-2xl border border-destructive/20 bg-destructive/5 p-8 text-center text-xs text-destructive">
          Failed to load your reviews. Please refresh and try again.
        </div>
      ) : reviews.length === 0 ? (
        <div className="rounded-2xl border border-dashed bg-card p-12 text-center space-y-3">
          <MessageSquareHeart className="mx-auto h-10 w-10 text-muted-foreground/50" />
          <h3 className="text-base font-bold text-foreground">No reviews submitted yet</h3>
          <p className="mx-auto max-w-md text-xs text-muted-foreground">
            Once you complete an appointment, you can submit a verified star rating and written review directly from your appointment history.
          </p>
          <Link to="/my-appointments">
            <Button size="sm" className="mt-2 gap-1.5">
              <span>View Completed Appointments</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Button>
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {reviews.map((review) => (
            <ReviewCard
              key={review.id}
              review={review}
              showContext
              showStatusBadge
              canEdit={Boolean(review.is_editable)}
              onEdit={(rev) => setEditingReview(rev)}
            />
          ))}

          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-2 pt-2">
              <Button
                size="sm"
                variant="outline"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
              >
                Previous
              </Button>
              <span className="text-xs text-muted-foreground">
                Page {page} of {totalPages}
              </span>
              <Button
                size="sm"
                variant="outline"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </div>
      )}

      <ReviewFormModal
        isOpen={Boolean(editingReview)}
        onClose={() => setEditingReview(null)}
        existingReview={editingReview}
        onSuccess={() => refetch()}
      />
    </div>
  );
}

export default PatientReviewsPage;
