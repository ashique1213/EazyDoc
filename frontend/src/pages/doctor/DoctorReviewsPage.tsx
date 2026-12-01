import { useState } from "react";
import {
  Star,
  MessageSquareReply,
  Clock,
  Building2,
  Search,
  CheckCircle2,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  RatingSummaryCard,
  ReportReviewModal,
  ReviewCard,
  ReviewResponseModal,
  useDoctorReviewDashboard,
  type ReviewItem,
} from "@/features/reviews";

export function DoctorReviewsPage() {
  const [awaitingOnly, setAwaitingOnly] = useState<boolean>(false);
  const [selectedStar, setSelectedStar] = useState<number | null>(null);
  const [ordering, setOrdering] = useState<string>("newest");
  const [search, setSearch] = useState<string>("");
  const [page, setPage] = useState<number>(1);

  const [respondingTo, setRespondingTo] = useState<ReviewItem | null>(null);
  const [reportingReview, setReportingReview] = useState<ReviewItem | null>(null);

  const { data, isLoading, refetch } = useDoctorReviewDashboard({
    awaiting_response: awaitingOnly ? "true" : undefined,
    rating: selectedStar ?? undefined,
    ordering,
    search: search || undefined,
    page,
  });

  const summary = data?.summary;
  const reviews = data?.reviews?.results || [];
  const totalPages = data?.reviews?.total_pages || 1;

  return (
    <div className="space-y-6 pb-10">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Badge variant="outline" className="text-primary border-primary/30 mb-1">
            Practitioner Reputation
          </Badge>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Patient Reviews & Feedback
          </h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Monitor patient ratings across all your affiliated clinics and publish official responses.
          </p>
        </div>
      </div>

      {/* Top KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Average Rating
            </CardTitle>
            <Star className="h-4 w-4 fill-amber-400 text-amber-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {summary && summary.total_reviews > 0 ? summary.average_rating.toFixed(2) : "—"}
            </div>
            <p className="text-xs text-muted-foreground">Across all clinics</p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Total Reviews
            </CardTitle>
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">{summary?.total_reviews ?? 0}</div>
            <p className="text-xs text-muted-foreground">Verified published bookings</p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Response Rate
            </CardTitle>
            <MessageSquareReply className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {(summary?.response_rate_pct ?? 0).toFixed(1)}%
            </div>
            <p className="text-xs text-muted-foreground">
              {summary?.responded_count ?? 0} of {summary?.total_reviews ?? 0} answered
            </p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Awaiting Response
            </CardTitle>
            <Clock className="h-4 w-4 text-amber-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {summary?.awaiting_response_count ?? 0}
            </div>
            <button
              type="button"
              onClick={() => {
                setAwaitingOnly(!awaitingOnly);
                setPage(1);
              }}
              className="text-xs font-semibold text-primary hover:underline"
            >
              {awaitingOnly ? "Show all reviews" : "Filter awaiting queue →"}
            </button>
          </CardContent>
        </Card>
      </div>

      {/* Summary & Clinic Breakdown */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <RatingSummaryCard
            summary={summary}
            title="Overall Doctor Rating Distribution"
            subtitle="Click a star row to filter reviews by rating"
            selectedStar={selectedStar}
            onSelectStar={(s) => {
              setSelectedStar(s);
              setPage(1);
            }}
            isLoading={isLoading}
          />
        </div>

        <Card className="rounded-2xl border shadow-sm">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-bold flex items-center gap-2">
              <Building2 className="h-4 w-4 text-primary" />
              Ratings by Clinic Location
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {!summary?.clinic_breakdown || summary.clinic_breakdown.length === 0 ? (
              <p className="text-xs text-muted-foreground py-4 text-center">
                No clinic-specific review data yet.
              </p>
            ) : (
              summary.clinic_breakdown.map((c) => (
                <div
                  key={c.clinic_id}
                  className="flex items-center justify-between rounded-xl border border-border/60 bg-muted/20 p-3 text-xs"
                >
                  <div>
                    <div className="font-semibold text-foreground">{c.clinic_name}</div>
                    <div className="text-[11px] text-muted-foreground">
                      {c.city} · {c.total_reviews} review{c.total_reviews === 1 ? "" : "s"}
                    </div>
                  </div>
                  <Badge variant="outline" className="font-bold text-amber-600 border-amber-400/40">
                    {c.average_rating.toFixed(1)}★
                  </Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      {/* Filters Bar */}
      <div className="flex flex-col gap-3 rounded-xl border bg-card p-3.5 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            size="sm"
            variant={!awaitingOnly ? "default" : "outline"}
            onClick={() => {
              setAwaitingOnly(false);
              setPage(1);
            }}
            className="h-8 text-xs"
          >
            All Reviews
          </Button>
          <Button
            type="button"
            size="sm"
            variant={awaitingOnly ? "default" : "outline"}
            onClick={() => {
              setAwaitingOnly(true);
              setPage(1);
            }}
            className="h-8 text-xs"
          >
            Awaiting Response ({summary?.awaiting_response_count ?? 0})
          </Button>
          {selectedStar && (
            <Button
              type="button"
              size="sm"
              variant="ghost"
              onClick={() => setSelectedStar(null)}
              className="h-8 text-xs"
            >
              Clear {selectedStar}★ Filter
            </Button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative w-full sm:w-52">
            <Search className="h-3.5 w-3.5 absolute left-2.5 top-2.5 text-muted-foreground" />
            <Input
              placeholder="Search review text..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              className="h-8 pl-8 text-xs"
            />
          </div>
          <select
            aria-label="Sort reviews"
            value={ordering}
            onChange={(e) => {
              setOrdering(e.target.value);
              setPage(1);
            }}
            className="h-8 rounded-lg border border-input bg-background px-2.5 text-xs"
          >
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="highest">Highest Rating</option>
            <option value="lowest">Lowest Rating</option>
          </select>
        </div>
      </div>

      {/* Review Feed */}
      {isLoading ? (
        <div className="space-y-4">
          {[1, 2].map((i) => (
            <div key={i} className="h-36 animate-pulse rounded-2xl border bg-card" />
          ))}
        </div>
      ) : reviews.length === 0 ? (
        <div className="rounded-2xl border border-dashed bg-card p-10 text-center text-xs text-muted-foreground">
          No patient reviews match your current filters.
        </div>
      ) : (
        <div className="space-y-4">
          {reviews.map((review) => (
            <ReviewCard
              key={review.id}
              review={review}
              showContext
              showStatusBadge
              canRespond
              canReport
              onRespond={(r) => setRespondingTo(r)}
              onReport={(r) => setReportingReview(r)}
            />
          ))}

          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-2 pt-2">
              <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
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

      <ReviewResponseModal
        isOpen={Boolean(respondingTo)}
        onClose={() => setRespondingTo(null)}
        review={respondingTo}
        onSuccess={() => refetch()}
      />

      <ReportReviewModal
        isOpen={Boolean(reportingReview)}
        onClose={() => setReportingReview(null)}
        review={reportingReview}
      />
    </div>
  );
}

export default DoctorReviewsPage;
