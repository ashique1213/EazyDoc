import { useState } from "react";
import {
  ShieldAlert,
  Star,
  CheckCircle2,
  EyeOff,
  Trash2,
  Flag,
  Search,
  History,
  X,
  Loader2,
  AlertTriangle,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Alert, AlertDescription } from "@/components/ui/alert";
import {
  useAdminReports,
  useAdminReviews,
  useModerateReview,
  useResolveReport,
  useReviewAuditLogs,
  type AdminReviewItem,
  type ReviewReportItem,
  type ReviewStatus,
} from "@/features/reviews";

function statusBadge(status?: ReviewStatus) {
  switch (status) {
    case "PUBLISHED":
      return <Badge className="bg-emerald-500/15 text-emerald-700 text-[10px]">Published</Badge>;
    case "FLAGGED":
      return <Badge className="bg-amber-500/15 text-amber-700 text-[10px]">Flagged</Badge>;
    case "HIDDEN":
      return <Badge className="bg-slate-500/15 text-slate-700 text-[10px]">Hidden</Badge>;
    case "REMOVED":
      return <Badge className="bg-destructive/15 text-destructive text-[10px]">Removed</Badge>;
    default:
      return null;
  }
}

export function AdminReviewsPage() {
  const [activeTab, setActiveTab] = useState<"reviews" | "reports">("reviews");
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [reportedOnly, setReportedOnly] = useState<boolean>(false);
  const [search, setSearch] = useState<string>("");
  const [page, setPage] = useState<number>(1);
  const [reportStatusFilter, setReportStatusFilter] = useState<string>("PENDING");

  // Moderation confirmation modal state
  const [modTarget, setModTarget] = useState<{
    review: AdminReviewItem;
    targetStatus: ReviewStatus;
  } | null>(null);
  const [modReason, setModReason] = useState<string>("");
  const [modError, setModError] = useState<string | null>(null);

  // Detail & audit history modal state
  const [auditReview, setAuditReview] = useState<AdminReviewItem | null>(null);

  // Report resolution state
  const [resolvingReport, setResolvingReport] = useState<ReviewReportItem | null>(null);
  const [resolveNote, setResolveNote] = useState<string>("");
  const [resolveStatus, setResolveStatus] = useState<"REVIEWED" | "DISMISSED" | "ACTION_TAKEN">("ACTION_TAKEN");
  const [resolveReviewAction, setResolveReviewAction] = useState<ReviewStatus | "">("HIDDEN");

  const { data: reviewsData, isLoading: loadingReviews, refetch: refetchReviews } = useAdminReviews({
    status: statusFilter || undefined,
    reported_only: reportedOnly || undefined,
    search: search || undefined,
    page,
  });

  const { data: reportsData, isLoading: loadingReports, refetch: refetchReports } = useAdminReports({
    status: reportStatusFilter || undefined,
    search: search || undefined,
  });

  const { data: auditLogs, isLoading: loadingAudits } = useReviewAuditLogs(auditReview?.id);

  const moderateMutation = useModerateReview();
  const resolveMutation = useResolveReport();

  const kpis = reviewsData?.kpis;
  const reviews = reviewsData?.results || [];
  const totalPages = reviewsData?.total_pages || 1;
  const reports = reportsData?.results || [];

  const handleConfirmModeration = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!modTarget) return;
    setModError(null);
    if (modReason.trim().length < 3) {
      setModError("Please document a clear moderation reason (at least 3 characters).");
      return;
    }
    try {
      await moderateMutation.mutateAsync({
        reviewId: modTarget.review.id,
        payload: {
          status: modTarget.targetStatus,
          moderation_reason: modReason.trim(),
        },
      });
      setModTarget(null);
      setModReason("");
      refetchReviews();
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { message?: string } } };
      setModError(axiosErr?.response?.data?.message || "Failed to apply moderation action.");
    }
  };

  const handleConfirmResolve = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resolvingReport) return;
    try {
      await resolveMutation.mutateAsync({
        reportId: resolvingReport.id,
        payload: {
          status: resolveStatus,
          moderation_note: resolveNote.trim(),
          review_action: resolveStatus === "ACTION_TAKEN" && resolveReviewAction ? resolveReviewAction : null,
        },
      });
      setResolvingReport(null);
      setResolveNote("");
      refetchReports();
      refetchReviews();
    } catch {
      // handled cleanly by state
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b pb-4">
        <div>
          <Badge variant="outline" className="text-primary border-primary/30 mb-1">
            Trust & Safety Moderation
          </Badge>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Patient Reviews & Reports Management
          </h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Inspect reviews across all clinics, triage abuse reports, preserve immutable audit trails, and moderate fairly.
          </p>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-3 grid-cols-2 sm:grid-cols-4 lg:grid-cols-7">
        <Card className="rounded-xl border shadow-xs">
          <CardHeader className="pb-1 pt-3 px-3">
            <CardTitle className="text-[11px] uppercase text-muted-foreground">Total</CardTitle>
          </CardHeader>
          <CardContent className="px-3 pb-3 text-xl font-black">{kpis?.total_reviews ?? 0}</CardContent>
        </Card>
        <Card className="rounded-xl border shadow-xs">
          <CardHeader className="pb-1 pt-3 px-3">
            <CardTitle className="text-[11px] uppercase text-emerald-600">Published</CardTitle>
          </CardHeader>
          <CardContent className="px-3 pb-3 text-xl font-black text-emerald-700">{kpis?.published_reviews ?? 0}</CardContent>
        </Card>
        <Card className="rounded-xl border shadow-xs">
          <CardHeader className="pb-1 pt-3 px-3">
            <CardTitle className="text-[11px] uppercase text-amber-600">Flagged</CardTitle>
          </CardHeader>
          <CardContent className="px-3 pb-3 text-xl font-black text-amber-700">{kpis?.flagged_reviews ?? 0}</CardContent>
        </Card>
        <Card className="rounded-xl border shadow-xs">
          <CardHeader className="pb-1 pt-3 px-3">
            <CardTitle className="text-[11px] uppercase text-slate-600">Hidden</CardTitle>
          </CardHeader>
          <CardContent className="px-3 pb-3 text-xl font-black">{kpis?.hidden_reviews ?? 0}</CardContent>
        </Card>
        <Card className="rounded-xl border shadow-xs">
          <CardHeader className="pb-1 pt-3 px-3">
            <CardTitle className="text-[11px] uppercase text-destructive">Removed</CardTitle>
          </CardHeader>
          <CardContent className="px-3 pb-3 text-xl font-black text-destructive">{kpis?.removed_reviews ?? 0}</CardContent>
        </Card>
        <Card className="rounded-xl border shadow-xs">
          <CardHeader className="pb-1 pt-3 px-3">
            <CardTitle className="text-[11px] uppercase text-amber-600">Pending Reports</CardTitle>
          </CardHeader>
          <CardContent className="px-3 pb-3 text-xl font-black text-amber-700">{kpis?.pending_reports ?? 0}</CardContent>
        </Card>
        <Card className="rounded-xl border shadow-xs">
          <CardHeader className="pb-1 pt-3 px-3">
            <CardTitle className="text-[11px] uppercase text-muted-foreground flex items-center gap-1">
              <Star className="h-3 w-3 fill-amber-400 text-amber-400" /> Avg Rating
            </CardTitle>
          </CardHeader>
          <CardContent className="px-3 pb-3 text-xl font-black">
            {(kpis?.average_platform_rating ?? 0).toFixed(2)}
          </CardContent>
        </Card>
      </div>

      {/* Tabs + Search */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b pb-2">
        <div className="flex items-center gap-2 text-sm font-medium">
          <button
            type="button"
            onClick={() => setActiveTab("reviews")}
            className={`px-3 py-1.5 border-b-2 transition ${
              activeTab === "reviews"
                ? "border-primary text-primary font-bold"
                : "border-transparent text-muted-foreground"
            }`}
          >
            All Reviews
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("reports")}
            className={`px-3 py-1.5 border-b-2 transition ${
              activeTab === "reports"
                ? "border-primary text-primary font-bold"
                : "border-transparent text-muted-foreground"
            }`}
          >
            Moderation Reports ({kpis?.pending_reports ?? 0} pending)
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative w-full sm:w-56">
            <Search className="h-3.5 w-3.5 absolute left-2.5 top-2.5 text-muted-foreground" />
            <Input
              placeholder="Search review, doctor, clinic..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              className="h-8 pl-8 text-xs"
            />
          </div>

          {activeTab === "reviews" ? (
            <>
              <select
                aria-label="Filter review status"
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value);
                  setPage(1);
                }}
                className="h-8 rounded-lg border border-input bg-background px-2.5 text-xs"
              >
                <option value="">All Statuses</option>
                <option value="PUBLISHED">Published</option>
                <option value="FLAGGED">Flagged</option>
                <option value="HIDDEN">Hidden</option>
                <option value="REMOVED">Removed</option>
              </select>
              <Button
                type="button"
                size="sm"
                variant={reportedOnly ? "default" : "outline"}
                onClick={() => {
                  setReportedOnly(!reportedOnly);
                  setPage(1);
                }}
                className="h-8 text-xs gap-1"
              >
                <Flag className="h-3 w-3" /> Reported Only
              </Button>
            </>
          ) : (
            <select
              aria-label="Filter report status"
              value={reportStatusFilter}
              onChange={(e) => setReportStatusFilter(e.target.value)}
              className="h-8 rounded-lg border border-input bg-background px-2.5 text-xs"
            >
              <option value="">All Reports</option>
              <option value="PENDING">Pending</option>
              <option value="ACTION_TAKEN">Action Taken</option>
              <option value="REVIEWED">Reviewed</option>
              <option value="DISMISSED">Dismissed</option>
            </select>
          )}
        </div>
      </div>

      {/* Reviews Table */}
      {activeTab === "reviews" ? (
        <Card className="rounded-2xl border shadow-xs overflow-hidden">
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-muted/50 border-b text-muted-foreground uppercase text-[10px]">
                  <tr>
                    <th className="py-3 px-4">Patient & Date</th>
                    <th className="py-3 px-3">Doctor & Branch</th>
                    <th className="py-3 px-3">Rating & Content</th>
                    <th className="py-3 px-3">Status & Reports</th>
                    <th className="py-3 px-4 text-right">Moderation Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {loadingReviews ? (
                    <tr>
                      <td colSpan={5} className="py-8 text-center text-muted-foreground">
                        Loading platform reviews...
                      </td>
                    </tr>
                  ) : reviews.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-8 text-center text-muted-foreground">
                        No reviews match your current filters.
                      </td>
                    </tr>
                  ) : (
                    reviews.map((rev) => (
                      <tr key={rev.id} className="hover:bg-muted/30 align-top">
                        <td className="py-3 px-4">
                          <div className="font-semibold text-foreground">{rev.author_display_name}</div>
                          <div className="text-[11px] text-muted-foreground">{rev.patient_email}</div>
                          <div className="text-[10px] text-muted-foreground mt-0.5">
                            {new Date(rev.created_at).toLocaleDateString("en-IN")}
                          </div>
                        </td>
                        <td className="py-3 px-3">
                          <div className="font-semibold text-foreground">Dr. {rev.doctor_name}</div>
                          <div className="text-[11px] text-muted-foreground">{rev.branch_name}</div>
                        </td>
                        <td className="py-3 px-3 max-w-sm">
                          <div className="font-bold text-amber-600">{rev.overall_rating}★</div>
                          {rev.review_title && (
                            <div className="font-semibold text-foreground mt-0.5">{rev.review_title}</div>
                          )}
                          <p className="text-muted-foreground line-clamp-2 mt-0.5">{rev.review_text}</p>
                        </td>
                        <td className="py-3 px-3 space-y-1">
                          <div>{statusBadge(rev.status)}</div>
                          {rev.total_reports_count > 0 && (
                            <div className="text-[11px] font-semibold text-amber-700">
                              {rev.pending_reports_count} pending / {rev.total_reports_count} total reports
                            </div>
                          )}
                          {rev.moderation_reason && (
                            <div className="text-[10px] text-muted-foreground italic">
                              Note: {rev.moderation_reason}
                            </div>
                          )}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <div className="flex flex-wrap justify-end gap-1.5">
                            {rev.status !== "PUBLISHED" && (
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => {
                                  setModTarget({ review: rev, targetStatus: "PUBLISHED" });
                                  setModReason("");
                                  setModError(null);
                                }}
                                className="h-7 px-2 text-[11px] text-emerald-700 border-emerald-300"
                              >
                                <CheckCircle2 className="h-3 w-3 mr-1" /> Restore
                              </Button>
                            )}
                            {rev.status !== "HIDDEN" && (
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => {
                                  setModTarget({ review: rev, targetStatus: "HIDDEN" });
                                  setModReason("");
                                  setModError(null);
                                }}
                                className="h-7 px-2 text-[11px]"
                              >
                                <EyeOff className="h-3 w-3 mr-1" /> Hide
                              </Button>
                            )}
                            {rev.status !== "REMOVED" && (
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => {
                                  setModTarget({ review: rev, targetStatus: "REMOVED" });
                                  setModReason("");
                                  setModError(null);
                                }}
                                className="h-7 px-2 text-[11px] text-destructive border-destructive/30"
                              >
                                <Trash2 className="h-3 w-3 mr-1" /> Remove
                              </Button>
                            )}
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => setAuditReview(rev)}
                              className="h-7 px-2 text-[11px]"
                            >
                              <History className="h-3 w-3 mr-1" /> Audit
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {totalPages > 1 && (
              <div className="flex items-center justify-center gap-2 border-t p-3">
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
          </CardContent>
        </Card>
      ) : (
        /* Reports Table */
        <Card className="rounded-2xl border shadow-xs">
          <CardContent className="p-4 space-y-3">
            {loadingReports ? (
              <p className="py-8 text-center text-xs text-muted-foreground">Loading moderation reports...</p>
            ) : reports.length === 0 ? (
              <p className="py-8 text-center text-xs text-muted-foreground">No reports match your filter.</p>
            ) : (
              reports.map((rep) => (
                <div key={rep.id} className="rounded-xl border p-4 text-xs space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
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
                      <span className="text-muted-foreground">Reported by {rep.reporter_display}</span>
                    </div>
                    {rep.status === "PENDING" && (
                      <Button
                        size="sm"
                        onClick={() => {
                          setResolvingReport(rep);
                          setResolveNote("");
                          setResolveStatus("ACTION_TAKEN");
                          setResolveReviewAction("HIDDEN");
                        }}
                        className="h-7 text-xs"
                      >
                        Resolve Report
                      </Button>
                    )}
                  </div>
                  <p className="font-medium text-foreground">
                    Dr. {rep.doctor_name} @ {rep.clinic_name} ({rep.review_overall_rating}★ · {rep.review_status}):{" "}
                    &ldquo;{rep.review_snippet}&rdquo;
                  </p>
                  {rep.description && <p className="text-muted-foreground">Details: {rep.description}</p>}
                  {rep.moderation_note && (
                    <p className="text-primary font-medium">Resolution Note: {rep.moderation_note}</p>
                  )}
                </div>
              ))
            )}
          </CardContent>
        </Card>
      )}

      {/* Moderation Confirmation Dialog */}
      {modTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs">
          <div className="relative w-full max-w-md rounded-2xl border bg-card p-6 shadow-xl space-y-4">
            <button
              type="button"
              onClick={() => setModTarget(null)}
              className="absolute right-4 top-4 rounded-lg p-1 text-muted-foreground hover:bg-accent"
            >
              <X className="h-4 w-4" />
            </button>

            <div className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-amber-500" />
              <h3 className="text-base font-bold text-foreground">
                Confirm Moderation: {modTarget.targetStatus}
              </h3>
            </div>

            <p className="text-xs text-muted-foreground">
              You are transitioning review for <strong>Dr. {modTarget.review.doctor_name}</strong> to{" "}
              <strong>{modTarget.targetStatus}</strong>. Audit history is permanently preserved and appointment/payment records remain unchanged.
            </p>

            {modError && (
              <Alert variant="destructive">
                <AlertDescription className="text-xs">{modError}</AlertDescription>
              </Alert>
            )}

            <form onSubmit={handleConfirmModeration} className="space-y-3">
              <div className="space-y-1.5">
                <Label htmlFor="mod-reason" className="text-xs font-semibold">
                  Moderation Reason <span className="text-destructive">*</span>
                </Label>
                <Textarea
                  id="mod-reason"
                  rows={3}
                  required
                  placeholder="Document policy basis for this decision..."
                  value={modReason}
                  onChange={(e) => setModReason(e.target.value)}
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <Button type="button" variant="outline" size="sm" onClick={() => setModTarget(null)}>
                  Cancel
                </Button>
                <Button type="submit" size="sm" disabled={moderateMutation.isPending} className="gap-1.5">
                  {moderateMutation.isPending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  Confirm {modTarget.targetStatus}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Report Resolution Dialog */}
      {resolvingReport && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs">
          <div className="relative w-full max-w-md rounded-2xl border bg-card p-6 shadow-xl space-y-4">
            <button
              type="button"
              onClick={() => setResolvingReport(null)}
              className="absolute right-4 top-4 rounded-lg p-1 text-muted-foreground hover:bg-accent"
            >
              <X className="h-4 w-4" />
            </button>
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-primary" />
              <h3 className="text-base font-bold">Resolve Review Report</h3>
            </div>

            <form onSubmit={handleConfirmResolve} className="space-y-3">
              <div className="space-y-1">
                <Label className="text-xs font-semibold">Resolution Status</Label>
                <select
                  value={resolveStatus}
                  onChange={(e) =>
                    setResolveStatus(e.target.value as "REVIEWED" | "DISMISSED" | "ACTION_TAKEN")
                  }
                  className="w-full rounded-lg border border-input bg-background px-3 py-2 text-xs"
                >
                  <option value="ACTION_TAKEN">Action Taken</option>
                  <option value="DISMISSED">Dismiss Report</option>
                  <option value="REVIEWED">Mark Reviewed Only</option>
                </select>
              </div>

              {resolveStatus === "ACTION_TAKEN" && (
                <div className="space-y-1">
                  <Label className="text-xs font-semibold">Update Target Review Status</Label>
                  <select
                    value={resolveReviewAction}
                    onChange={(e) => setResolveReviewAction(e.target.value as ReviewStatus | "")}
                    className="w-full rounded-lg border border-input bg-background px-3 py-2 text-xs"
                  >
                    <option value="HIDDEN">Hide Review</option>
                    <option value="FLAGGED">Flag Review</option>
                    <option value="REMOVED">Remove Review</option>
                    <option value="PUBLISHED">Keep Published</option>
                  </select>
                </div>
              )}

              <div className="space-y-1">
                <Label className="text-xs font-semibold">Moderation Note</Label>
                <Textarea
                  rows={3}
                  value={resolveNote}
                  onChange={(e) => setResolveNote(e.target.value)}
                  placeholder="Resolution summary..."
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <Button type="button" variant="outline" size="sm" onClick={() => setResolvingReport(null)}>
                  Cancel
                </Button>
                <Button type="submit" size="sm" disabled={resolveMutation.isPending}>
                  {resolveMutation.isPending && <Loader2 className="h-3.5 w-3.5 mr-1 animate-spin" />}
                  Save Resolution
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Audit Log Drawer Modal */}
      {auditReview && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs">
          <div className="relative max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-2xl border bg-card p-6 shadow-xl space-y-4">
            <button
              type="button"
              onClick={() => setAuditReview(null)}
              className="absolute right-4 top-4 rounded-lg p-1 text-muted-foreground hover:bg-accent"
            >
              <X className="h-4 w-4" />
            </button>
            <div>
              <h3 className="text-base font-bold">Review Audit & Moderation History</h3>
              <p className="text-xs text-muted-foreground">
                Dr. {auditReview.doctor_name} · {auditReview.branch_name}
              </p>
            </div>

            {loadingAudits ? (
              <p className="py-6 text-center text-xs text-muted-foreground">Loading audit history...</p>
            ) : !auditLogs || auditLogs.length === 0 ? (
              <p className="py-6 text-center text-xs text-muted-foreground">No audit entries recorded.</p>
            ) : (
              <div className="space-y-2.5">
                {auditLogs.map((entry) => (
                  <div key={entry.id} className="rounded-xl border bg-muted/20 p-3 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <Badge variant="outline" className="text-[10px] font-mono">
                        {entry.action}
                      </Badge>
                      <span className="text-[11px] text-muted-foreground">
                        {new Date(entry.created_at).toLocaleString("en-IN")}
                      </span>
                    </div>
                    <p className="text-foreground">
                      Actor: <strong>{entry.actor_name}</strong> ({entry.actor_role || "SYSTEM"})
                    </p>
                    {(entry.previous_status || entry.new_status) && (
                      <p className="text-muted-foreground">
                        Status: {entry.previous_status || "NEW"} → <strong>{entry.new_status}</strong>
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default AdminReviewsPage;
