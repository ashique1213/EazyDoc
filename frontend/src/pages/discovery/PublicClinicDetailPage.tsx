import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Building2,
  MapPin,
  Phone,
  Mail,
  Clock,
  CheckCircle2,
  ArrowLeft,
  ArrowRight,
  Users,
  Briefcase,
  ShieldAlert,
  CalendarCheck,
  Star,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { useClinicDetail } from "@/features/discovery";
import { useAuthStore } from "@/features/auth";
import {
  RatingSummaryCard,
  ReportReviewModal,
  ReviewCard,
  useBranchReviews,
  useClinicRating,
  useClinicReviews,
  type ReviewItem,
} from "@/features/reviews";

export function PublicClinicDetailPage() {
  const { clinicId } = useParams<{ clinicId: string }>();
  const { data: clinic, isLoading, isError, error } = useClinicDetail(clinicId);
  const { isAuthenticated } = useAuthStore();

  const [reviewScope, setReviewScope] = useState<"branch" | "organization">("branch");
  const [reviewStar, setReviewStar] = useState<number | null>(null);
  const [reviewSort, setReviewSort] = useState<string>("newest");
  const [reviewPage, setReviewPage] = useState<number>(1);
  const [reportingReview, setReportingReview] = useState<ReviewItem | null>(null);

  const { data: clinicRatingPayload, isLoading: loadingRating } = useClinicRating(clinic?.id);
  const orgId = clinic?.organization_id || clinicRatingPayload?.organization?.id || undefined;
  const activeScopeId = reviewScope === "organization" && orgId ? orgId : clinic?.id;

  const { data: branchReviewsData, isLoading: loadingBranchReviews } = useBranchReviews(
    reviewScope === "branch" ? clinic?.id : undefined,
    { rating: reviewStar ?? undefined, ordering: reviewSort, page: reviewPage }
  );
  const { data: orgReviewsData, isLoading: loadingOrgReviews } = useClinicReviews(
    reviewScope === "organization" ? activeScopeId : undefined,
    { rating: reviewStar ?? undefined, ordering: reviewSort, page: reviewPage }
  );

  const activeReviewsData = reviewScope === "organization" && orgId ? orgReviewsData : branchReviewsData;
  const loadingReviews = reviewScope === "organization" && orgId ? loadingOrgReviews : loadingBranchReviews;
  const activeSummary =
    reviewScope === "organization" && clinicRatingPayload?.organization
      ? clinicRatingPayload.organization
      : clinicRatingPayload;

  if (isLoading) {
    return (
      <div className="container mx-auto px-4 py-12 sm:px-6">
        <div className="animate-pulse space-y-6">
          <div className="h-6 w-32 rounded bg-muted" />
          <div className="h-44 rounded-2xl bg-muted" />
          <div className="h-64 rounded-2xl bg-muted" />
        </div>
      </div>
    );
  }

  if (isError || !clinic) {
    return (
      <div className="container mx-auto px-4 py-16 sm:px-6">
        <div className="mx-auto max-w-lg rounded-2xl border border-destructive/20 bg-destructive/5 p-8 text-center">
          <ShieldAlert className="mx-auto h-12 w-12 text-destructive" />
          <h2 className="mt-4 text-xl font-bold text-foreground">Clinic Not Found</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            {error instanceof Error
              ? error.message
              : "This clinic profile is unavailable or currently not approved for public discovery."}
          </p>
          <Link to="/clinics">
            <Button variant="outline" className="mt-6 gap-2">
              <ArrowLeft className="h-4 w-4" />
              <span>Back to Clinics</span>
            </Button>
          </Link>
        </div>
      </div>
    );
  }

  const doctors = clinic.doctors || [];
  const branding = clinic.branding;
  const isCustomTheme = branding?.is_custom_branding_enabled;
  const primaryColor = isCustomTheme && branding?.primary_color ? branding.primary_color : undefined;
  const bannerUrl = branding?.header_banner_url;
  const logoUrl = branding?.logo_url || clinic.logo;
  const displayName = branding?.display_name || clinic.name;
  const tagline = branding?.tagline;
  const isBookingEnabled = clinic.settings?.public_booking_enabled ?? true;

  return (
    <div className="min-h-screen bg-slate-50/50 py-8 text-foreground dark:bg-background">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        {/* Navigation Breadcrumb */}
        <div className="mb-6 flex items-center justify-between">
          <Link
            to="/clinics"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground transition hover:text-foreground"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to all clinics</span>
          </Link>
          {clinic.organization_name && (
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-accent text-foreground">
              Part of {clinic.organization_name}
            </span>
          )}
        </div>

        {/* Clinic Header Banner Card */}
        <div className="overflow-hidden rounded-3xl border border-border/80 bg-card shadow-sm">
          {bannerUrl && (
            <div
              className="h-48 w-full bg-cover bg-center"
              style={{ backgroundImage: `url(${bannerUrl})` }}
            />
          )}

          <div className="p-6 sm:p-8">
            <div className="flex flex-col gap-6 sm:flex-row sm:items-start">
              {/* Logo */}
              <div className="relative flex-shrink-0">
                {logoUrl ? (
                  <img
                    src={logoUrl}
                    alt={displayName}
                    className="h-24 w-24 rounded-2xl object-cover shadow-sm ring-1 ring-border sm:h-28 sm:w-28 bg-white p-1"
                  />
                ) : (
                  <div
                    className="flex h-24 w-24 items-center justify-center rounded-2xl bg-gradient-to-br from-teal-500/20 to-blue-500/20 text-teal-700 dark:text-teal-400 ring-1 ring-teal-500/30 sm:h-28 sm:w-28 font-bold text-2xl"
                    style={primaryColor ? { color: primaryColor } : undefined}
                  >
                    <Building2 className="h-12 w-12" />
                  </div>
                )}
              </div>

              {/* Info */}
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h1
                    className="text-2xl font-extrabold tracking-tight sm:text-3xl text-foreground"
                    style={primaryColor ? { color: primaryColor } : undefined}
                  >
                    {displayName}
                  </h1>
                  {clinic.branch_code && (
                    <Badge variant="outline" className="text-xs font-mono">
                      {clinic.branch_code}
                    </Badge>
                  )}
                  {clinic.is_main_branch && (
                    <Badge variant="secondary" className="text-xs font-bold bg-amber-500/10 text-amber-600">
                      Main Branch (HQ)
                    </Badge>
                  )}
                  <Badge variant="success" className="gap-1 px-2.5 py-0.5 text-xs font-semibold">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Approved Facility
                  </Badge>
                  {clinicRatingPayload && clinicRatingPayload.total_reviews > 0 && (
                    <Badge variant="outline" className="gap-1 border-amber-400/40 bg-amber-500/10 text-amber-700 dark:text-amber-300 text-xs font-bold">
                      <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
                      {clinicRatingPayload.average_rating.toFixed(1)} ({clinicRatingPayload.total_reviews} branch review{clinicRatingPayload.total_reviews === 1 ? "" : "s"})
                    </Badge>
                  )}
                </div>

                {tagline && (
                  <p className="mt-1 text-sm font-medium text-muted-foreground">{tagline}</p>
                )}

                {/* Address */}
                <div className="mt-2 flex items-start gap-1.5 text-sm text-muted-foreground">
                  <MapPin className="mt-0.5 h-4 w-4 flex-shrink-0 text-primary" style={primaryColor ? { color: primaryColor } : undefined} />
                  <span>
                    {clinic.address_line_1}
                    {clinic.address_line_2 ? `, ${clinic.address_line_2}` : ""}, {clinic.city},{" "}
                    {clinic.state} - {clinic.pincode}, {clinic.country}
                  </span>
                </div>

                {/* Public Contact & Socials */}
                <div className="mt-3 flex flex-wrap items-center gap-4 text-xs text-muted-foreground">
                  {clinic.phone && (
                    <div className="flex items-center gap-1.5">
                      <Phone className="h-3.5 w-3.5 text-primary" style={primaryColor ? { color: primaryColor } : undefined} />
                      <span>{clinic.phone}</span>
                    </div>
                  )}
                  {clinic.email && (
                    <div className="flex items-center gap-1.5">
                      <Mail className="h-3.5 w-3.5 text-primary" style={primaryColor ? { color: primaryColor } : undefined} />
                      <span>{clinic.email}</span>
                    </div>
                  )}
                  {branding?.website_url && (
                    <div className="flex items-center gap-1.5">
                      <a
                        href={branding.website_url}
                        target="_blank"
                        rel="noreferrer"
                        className="underline hover:text-foreground"
                      >
                        Official Website
                      </a>
                    </div>
                  )}
                  <div className="flex items-center gap-1.5">
                    <Clock className="h-3.5 w-3.5 text-primary" style={primaryColor ? { color: primaryColor } : undefined} />
                    <span>Timezone: {clinic.timezone}</span>
                  </div>
                </div>

                {/* Description */}
                {(branding?.description || clinic.description) && (
                  <div className="mt-4 rounded-2xl bg-muted/30 p-4 text-sm leading-relaxed text-muted-foreground">
                    <h2 className="text-xs font-bold uppercase tracking-wider text-foreground">Facility Overview</h2>
                    <p className="mt-1">{branding?.description || clinic.description}</p>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Public Booking Notice if Disabled */}
        {!isBookingEnabled && (
          <div className="mt-6 p-4 rounded-2xl bg-amber-500/10 border border-amber-500/20 text-amber-700 dark:text-amber-300 text-sm">
            <strong>Online booking temporarily paused:</strong> This branch is currently not accepting new online appointment bookings. Please call the clinic directly.
          </div>
        )}

        {/* Associated Doctors Section */}
        <div className="mt-10">
          <div className="mb-6 flex items-center justify-between">
            <div>
              <h2 className="text-xl font-bold tracking-tight text-foreground">
                Practicing Specialists ({doctors.length})
              </h2>
              <p className="text-sm text-muted-foreground">
                Verified doctors actively providing consultations at {displayName}.
              </p>
            </div>
          </div>

          {doctors.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-border bg-card p-12 text-center">
              <Users className="mx-auto h-12 w-12 text-muted-foreground/50" />
              <h4 className="mt-3 text-base font-bold text-foreground">No doctors currently listed</h4>
              <p className="mt-1 text-xs text-muted-foreground">
                This clinic has not yet onboarded active practitioners for public appointment booking.
              </p>
            </div>
          ) : (
            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {doctors.map((doc) => (
                <Card
                  key={doc.doctor_clinic_id}
                  className="group flex flex-col justify-between overflow-hidden rounded-2xl transition duration-200 hover:border-primary/50 hover:shadow-md"
                >
                  <CardContent className="flex flex-1 flex-col p-6">
                    {/* Doctor Info */}
                    <div className="flex items-start space-x-3.5">
                      {doc.profile_photo ? (
                        <img
                          src={doc.profile_photo}
                          alt={doc.full_name}
                          className="h-14 w-14 rounded-2xl object-cover ring-1 ring-border"
                        />
                      ) : (
                        <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-teal-500/20 to-blue-500/20 text-lg font-bold text-teal-700 dark:text-teal-400 ring-1 ring-teal-500/30">
                          {doc.full_name
                            .replace(/^Dr\.\s*/i, "")
                            .split(" ")
                            .map((n) => n[0])
                            .slice(0, 2)
                            .join("")}
                        </div>
                      )}

                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-1.5">
                          <h3 className="font-bold text-foreground transition group-hover:text-primary">
                            {doc.full_name}
                          </h3>
                        </div>
                        <p className="text-xs font-semibold text-primary">{doc.specialization}</p>
                        <p className="truncate text-xs text-muted-foreground">{doc.qualifications}</p>
                      </div>
                    </div>

                    {/* Experience & Languages */}
                    <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                      <span className="inline-flex items-center gap-1">
                        <Briefcase className="h-3.5 w-3.5" />
                        {doc.years_of_experience} yrs exp
                      </span>
                      {doc.languages && (
                        <>
                          <span>•</span>
                          <span>{doc.languages}</span>
                        </>
                      )}
                    </div>

                    {/* Fees & Slot Duration */}
                    <div className="mt-4 rounded-xl bg-muted/30 p-3 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="text-muted-foreground">Consultation Fee:</span>
                        <span className="font-bold text-emerald-600 dark:text-emerald-400">
                          ₹{doc.consultation_fee}
                        </span>
                      </div>
                      <div className="mt-1 flex items-center justify-between text-muted-foreground">
                        <span>Duration:</span>
                        <span>{doc.appointment_duration_minutes} mins</span>
                      </div>
                    </div>

                    {/* Action Button */}
                    <div className="mt-5 border-t border-border/70 pt-4">
                      <Link
                        to={`/doctors/${doc.doctor_id}?clinicId=${clinic.id}`}
                        className="block w-full"
                      >
                        <Button
                          className="w-full gap-2 text-xs shadow-sm"
                          style={primaryColor ? { backgroundColor: primaryColor, borderColor: primaryColor } : undefined}
                        >
                          <CalendarCheck className="h-3.5 w-3.5" />
                          <span>Check Available Slots</span>
                          <ArrowRight className="h-3.5 w-3.5" />
                        </Button>
                      </Link>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>

        {/* Branch & Organization Reviews Section */}
        <section id="clinic-reviews" className="mt-12 space-y-6">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-xl font-bold tracking-tight text-foreground">
                {reviewScope === "organization" && clinic.organization_name
                  ? `${clinic.organization_name} — Organization Reviews`
                  : `${displayName} — Branch Reviews`}
              </h2>
              <p className="text-sm text-muted-foreground">
                {reviewScope === "organization" && clinic.organization_name
                  ? `Aggregated patient reviews across all branches of ${clinic.organization_name}.`
                  : `Verified patient reviews specifically for this clinic branch.`}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs">
              {orgId && (
                <div className="flex items-center rounded-lg border bg-muted/40 p-0.5">
                  <button
                    type="button"
                    onClick={() => {
                      setReviewScope("branch");
                      setReviewPage(1);
                    }}
                    className={`rounded-md px-3 py-1 font-semibold transition ${
                      reviewScope === "branch"
                        ? "bg-background text-foreground shadow-xs"
                        : "text-muted-foreground"
                    }`}
                  >
                    This Branch ({clinicRatingPayload?.total_reviews ?? 0})
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setReviewScope("organization");
                      setReviewPage(1);
                    }}
                    className={`rounded-md px-3 py-1 font-semibold transition ${
                      reviewScope === "organization"
                        ? "bg-background text-foreground shadow-xs"
                        : "text-muted-foreground"
                    }`}
                  >
                    All Org Branches ({clinicRatingPayload?.organization?.total_reviews ?? 0})
                  </button>
                </div>
              )}

              <select
                aria-label="Sort clinic reviews"
                value={reviewSort}
                onChange={(e) => {
                  setReviewSort(e.target.value);
                  setReviewPage(1);
                }}
                className="h-8 rounded-lg border border-input bg-background px-2.5 text-xs font-medium"
              >
                <option value="newest">Newest First</option>
                <option value="oldest">Oldest First</option>
                <option value="highest">Highest Rated</option>
                <option value="lowest">Lowest Rated</option>
              </select>
            </div>
          </div>

          <RatingSummaryCard
            summary={activeSummary}
            title={
              reviewScope === "organization" && clinic.organization_name
                ? `${clinic.organization_name} Overall Rating`
                : `${displayName} Branch Rating`
            }
            subtitle={
              reviewScope === "organization"
                ? "Includes verified reviews across all organization branches (each visit counted once)"
                : "Calculated strictly from consultations completed at this physical branch"
            }
            selectedStar={reviewStar}
            onSelectStar={(s) => {
              setReviewStar(s);
              setReviewPage(1);
            }}
            isLoading={loadingRating}
          />

          {loadingReviews ? (
            <div className="space-y-4">
              {[1, 2].map((i) => (
                <div key={i} className="h-32 animate-pulse rounded-2xl border bg-card" />
              ))}
            </div>
          ) : !activeReviewsData || activeReviewsData.results.length === 0 ? (
            <div className="rounded-2xl border border-dashed bg-card p-10 text-center text-xs text-muted-foreground">
              No verified patient reviews published yet for this {reviewScope === "organization" ? "organization" : "branch"}.
            </div>
          ) : (
            <div className="space-y-4">
              {activeReviewsData.results.map((rev) => (
                <ReviewCard
                  key={rev.id}
                  review={rev}
                  showContext
                  canReport={isAuthenticated}
                  onReport={(r) => setReportingReview(r)}
                />
              ))}

              {activeReviewsData.total_pages > 1 && (
                <div className="flex items-center justify-center gap-2 pt-2">
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={reviewPage <= 1}
                    onClick={() => setReviewPage((p) => p - 1)}
                  >
                    Previous
                  </Button>
                  <span className="text-xs text-muted-foreground">
                    Page {reviewPage} of {activeReviewsData.total_pages}
                  </span>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={reviewPage >= activeReviewsData.total_pages}
                    onClick={() => setReviewPage((p) => p + 1)}
                  >
                    Next
                  </Button>
                </div>
              )}
            </div>
          )}
        </section>

        <ReportReviewModal
          isOpen={Boolean(reportingReview)}
          onClose={() => setReportingReview(null)}
          review={reportingReview}
        />

        {/* Custom Branding Footer */}
        {branding?.footer_text && (
          <div className="mt-16 pt-8 border-t text-center text-xs text-muted-foreground">
            {branding.footer_text}
          </div>
        )}
      </div>
    </div>
  );
}

export default PublicClinicDetailPage;
