import { useState } from "react";
import {
  Building2,
  Star,
  MessageSquareReply,
  Flag,
  Layers,
  Stethoscope,
  BarChart3,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ClinicSwitcher, useActiveClinic } from "@/features/clinicOperations";
import { AnalyticsFilterBar, type AnalyticsFilterParams } from "@/features/analytics";
import {
  RatingSummaryCard,
  ReportReviewModal,
  ReviewAnalyticsSection,
  ReviewCard,
  ReviewResponseModal,
  useClinicReviewAnalytics,
  useClinicReviewDashboard,
  type ReviewItem,
} from "@/features/reviews";

export function ClinicReviewsPage() {
  const { activeClinic, activeClinicId, isLoading: isLoadingClinic } = useActiveClinic();
  const [scope, setScope] = useState<"branch" | "organization">("branch");
  const [activeTab, setActiveTab] = useState<"reviews" | "reports" | "analytics">("reviews");
  const [selectedStar, setSelectedStar] = useState<number | null>(null);
  const [awaitingOnly, setAwaitingOnly] = useState<boolean>(false);
  const [page, setPage] = useState<number>(1);
  const [analyticsFilters, setAnalyticsFilters] = useState<AnalyticsFilterParams>({
    period: "last_30_days",
  });

  const [respondingTo, setRespondingTo] = useState<ReviewItem | null>(null);
  const [reportingReview, setReportingReview] = useState<ReviewItem | null>(null);

  const { data, isLoading, refetch } = useClinicReviewDashboard(activeClinicId, {
    scope,
    rating: selectedStar ?? undefined,
    awaiting_response: awaitingOnly ? "true" : undefined,
    page,
  });

  const { data: analyticsData, isLoading: isAnalyticsLoading, refetch: refetchAnalytics } =
    useClinicReviewAnalytics(activeClinicId, {
      ...analyticsFilters,
      scope,
    });

  if (isLoadingClinic) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-b-2 border-primary" />
      </div>
    );
  }

  if (!activeClinic) {
    return (
      <Card className="mx-auto max-w-xl p-8 text-center">
        <Building2 className="mx-auto mb-3 h-10 w-10 text-muted-foreground/60" />
        <h2 className="text-lg font-bold">No Active Clinic Selected</h2>
        <p className="mt-1 text-xs text-muted-foreground">
          Select or register a clinic branch to inspect patient reviews and response metrics.
        </p>
      </Card>
    );
  }

  const branchRating = data?.branch_rating;
  const orgRating = data?.organization_rating;
  const reviews = data?.reviews?.results || [];
  const totalPages = data?.reviews?.total_pages || 1;
  const reports = data?.reports || [];

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col gap-4 rounded-2xl border bg-card p-5 shadow-xs sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              Clinic Reviews & Quality Intelligence
            </h1>
            {data?.clinic?.organization_name && (
              <Badge variant="outline" className="text-[11px]">
                {data.clinic.organization_name}
              </Badge>
            )}
          </div>
          <p className="text-xs text-muted-foreground mt-0.5">
            Active Branch: <strong className="text-foreground">{activeClinic.name}</strong> — Compare branch vs organization scores and respond to feedback.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <ClinicSwitcher />
          {data?.clinic?.organization_id && (
            <div className="flex items-center rounded-lg border bg-muted/40 p-0.5 text-xs">
              <button
                type="button"
                onClick={() => {
                  setScope("branch");
                  setPage(1);
                }}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  scope === "branch" ? "bg-background text-foreground shadow-xs" : "text-muted-foreground"
                }`}
              >
                This Branch
              </button>
              <button
                type="button"
                onClick={() => {
                  setScope("organization");
                  setPage(1);
                }}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  scope === "organization" ? "bg-background text-foreground shadow-xs" : "text-muted-foreground"
                }`}
              >
                All Org Branches
              </button>
            </div>
          )}
        </div>
      </div>

      {/* KPI Row: Branch vs Org vs Response Rate */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Branch Rating
            </CardTitle>
            <Star className="h-4 w-4 fill-amber-400 text-amber-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {branchRating && branchRating.total_reviews > 0
                ? branchRating.average_rating.toFixed(2)
                : "—"}
            </div>
            <p className="text-xs text-muted-foreground">
              {branchRating?.total_reviews ?? 0} published branch reviews
            </p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Organization Rating
            </CardTitle>
            <Layers className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {orgRating && orgRating.total_reviews > 0 ? orgRating.average_rating.toFixed(2) : "—"}
            </div>
            <p className="text-xs text-muted-foreground">
              {orgRating
                ? `${orgRating.total_reviews} reviews across org branches`
                : "Standalone clinic facility"}
            </p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Response Rate
            </CardTitle>
            <MessageSquareReply className="h-4 w-4 text-emerald-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {(data?.response_metrics?.response_rate_pct ?? 0).toFixed(1)}%
            </div>
            <p className="text-xs text-muted-foreground">
              {data?.response_metrics?.awaiting_response_count ?? 0} awaiting response
            </p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Clinic Reports
            </CardTitle>
            <Flag className="h-4 w-4 text-amber-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">{reports.length}</div>
            <p className="text-xs text-muted-foreground">Submitted moderation reports</p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b pb-1 text-sm font-medium">
        <button
          type="button"
          onClick={() => setActiveTab("reviews")}
          className={`flex items-center gap-1.5 px-4 py-2 border-b-2 transition ${
            activeTab === "reviews"
              ? "border-primary text-primary font-bold"
              : "border-transparent text-muted-foreground hover:text-foreground"
          }`}
        >
          <Star className="h-4 w-4" />
          <span>Reviews & Comparisons</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("reports")}
          className={`flex items-center gap-1.5 px-4 py-2 border-b-2 transition ${
            activeTab === "reports"
              ? "border-primary text-primary font-bold"
              : "border-transparent text-muted-foreground hover:text-foreground"
          }`}
        >
          <Flag className="h-4 w-4" />
          <span>Reports ({reports.length})</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("analytics")}
          className={`flex items-center gap-1.5 px-4 py-2 border-b-2 transition ${
            activeTab === "analytics"
              ? "border-primary text-primary font-bold"
              : "border-transparent text-muted-foreground hover:text-foreground"
          }`}
        >
          <BarChart3 className="h-4 w-4" />
          <span>Review Analytics</span>
        </button>
      </div>

      {activeTab === "reviews" && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="lg:col-span-2">
              <RatingSummaryCard
                summary={branchRating}
                title={`Rating Distribution — ${activeClinic.name}`}
                subtitle="Strictly calculated from published branch reviews"
                selectedStar={selectedStar}
                onSelectStar={(s) => {
                  setSelectedStar(s);
                  setPage(1);
                }}
                isLoading={isLoading}
              />
            </div>

            <div className="space-y-4">
              {/* Doctor Comparison */}
              <Card className="rounded-2xl border shadow-xs">
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-bold flex items-center gap-1.5">
                    <Stethoscope className="h-4 w-4 text-primary" />
                    Doctor Ratings
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {!data?.doctor_comparison || data.doctor_comparison.length === 0 ? (
                    <p className="text-xs text-muted-foreground py-3 text-center">No doctor reviews yet.</p>
                  ) : (
                    data.doctor_comparison.map((doc) => (
                      <div
                        key={doc.doctor_id}
                        className="flex items-center justify-between rounded-xl bg-muted/25 p-2.5 text-xs"
                      >
                        <div>
                          <div className="font-semibold text-foreground">Dr. {doc.doctor_name}</div>
                          <div className="text-[11px] text-muted-foreground">
                            {doc.total_reviews} reviews · {doc.response_rate_pct.toFixed(0)}% replied
                          </div>
                        </div>
                        <Badge variant="outline" className="font-bold text-amber-600">
                          {doc.average_rating.toFixed(1)}★
                        </Badge>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>

              {/* Branch Comparison */}
              {data?.branch_comparison && data.branch_comparison.length > 0 && (
                <Card className="rounded-2xl border shadow-xs">
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm font-bold flex items-center gap-1.5">
                      <Building2 className="h-4 w-4 text-primary" />
                      Branch-Wise Ratings
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    {data.branch_comparison.map((b) => (
                      <div
                        key={b.branch_id}
                        className="flex items-center justify-between rounded-xl bg-muted/25 p-2.5 text-xs"
                      >
                        <div>
                          <div className="font-semibold text-foreground">{b.branch_name}</div>
                          <div className="text-[11px] text-muted-foreground">
                            {b.branch_code || "Branch"} · {b.total_reviews} reviews
                          </div>
                        </div>
                        <Badge variant="outline" className="font-bold text-amber-600">
                          {b.average_rating.toFixed(1)}★
                        </Badge>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              )}
            </div>
          </div>

          {/* Filter Pills */}
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              variant={!awaitingOnly ? "default" : "outline"}
              onClick={() => {
                setAwaitingOnly(false);
                setPage(1);
              }}
              className="h-8 text-xs"
            >
              All Feedback
            </Button>
            <Button
              size="sm"
              variant={awaitingOnly ? "default" : "outline"}
              onClick={() => {
                setAwaitingOnly(true);
                setPage(1);
              }}
              className="h-8 text-xs"
            >
              Awaiting Response
            </Button>
            {selectedStar && (
              <Button
                size="sm"
                variant="ghost"
                onClick={() => setSelectedStar(null)}
                className="h-8 text-xs"
              >
                Clear {selectedStar}★ Filter
              </Button>
            )}
          </div>

          {/* Reviews List */}
          {isLoading ? (
            <div className="space-y-4">
              {[1, 2].map((i) => (
                <div key={i} className="h-36 animate-pulse rounded-2xl border bg-card" />
              ))}
            </div>
          ) : reviews.length === 0 ? (
            <div className="rounded-2xl border border-dashed bg-card p-10 text-center text-xs text-muted-foreground">
              No reviews found matching your filters.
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
        </div>
      )}

      {activeTab === "reports" && (
        <Card className="rounded-2xl border shadow-xs">
          <CardHeader>
            <CardTitle className="text-base font-bold">Clinic Review Reports</CardTitle>
            <CardDescription className="text-xs">
              Abuse and moderation reports filed for reviews at your clinic. Super Admins perform final moderation decisions.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {reports.length === 0 ? (
              <p className="py-8 text-center text-xs text-muted-foreground">
                No review reports have been submitted for this clinic.
              </p>
            ) : (
              reports.map((rep) => (
                <div key={rep.id} className="rounded-xl border p-4 text-xs space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Badge variant="outline">{rep.reason}</Badge>
                      <Badge
                        className={
                          rep.status === "PENDING"
                            ? "bg-amber-500/15 text-amber-700"
                            : "bg-emerald-500/15 text-emerald-700"
                        }
                      >
                        {rep.status}
                      </Badge>
                    </div>
                    <span className="text-muted-foreground">
                      {new Date(rep.created_at).toLocaleDateString("en-IN")}
                    </span>
                  </div>
                  <p className="text-foreground font-medium">
                    Dr. {rep.doctor_name} ({rep.review_overall_rating}★): &ldquo;{rep.review_snippet}&rdquo;
                  </p>
                  {rep.description && (
                    <p className="text-muted-foreground">Report note: {rep.description}</p>
                  )}
                  {rep.moderation_note && (
                    <p className="text-primary font-medium">Admin resolution: {rep.moderation_note}</p>
                  )}
                </div>
              ))
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "analytics" && (
        <div className="space-y-4">
          <AnalyticsFilterBar
            filters={analyticsFilters}
            onFilterChange={setAnalyticsFilters}
            onRefresh={() => refetchAnalytics()}
            isRefreshing={isAnalyticsLoading}
          />
          <ReviewAnalyticsSection
            data={analyticsData}
            isLoading={isAnalyticsLoading}
            title={
              scope === "organization"
                ? "Organization-Wide Review Analytics"
                : `Branch Review Analytics — ${activeClinic.name}`
            }
          />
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

export default ClinicReviewsPage;
