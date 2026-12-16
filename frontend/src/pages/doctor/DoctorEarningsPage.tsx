import React, { useState } from "react";
import { AlertCircle, CheckCircle2, CreditCard, IndianRupee, Landmark } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useDoctorClinics } from "@/features/doctorClinics";
import {
  ClinicSelector,
  DoctorDashboardStats,
  EarningsBreakdownSection,
  PortalErrorState,
  PortalLoadingState,
  useDoctorEarningsBreakdown,
  useDoctorEarningsOverview,
  type DoctorPortalClinicAssociation,
} from "@/features/doctorPortal";

export const DoctorEarningsPage: React.FC = () => {
  const [clinicId, setClinicId] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const { data: associationsRaw } = useDoctorClinics();
  const associations: DoctorPortalClinicAssociation[] = (associationsRaw ?? []).map((a) => ({
    id: a.id,
    status: a.status,
    consultation_fee: a.consultation_fee,
    follow_up_fee: a.follow_up_fee,
    appointment_duration_minutes: a.appointment_duration_minutes,
    invitation_message: a.invitation_message,
    invited_by_name: null,
    accepted_at: a.accepted_at,
    rejected_at: a.rejected_at,
    removed_at: a.removed_at,
    created_at: a.created_at,
    active_shifts_count: a.active_shifts_count ?? 0,
    schedule_status: a.schedule_status ?? "UNCONFIGURED",
    clinic: {
      id: a.clinic.id,
      name: a.clinic.name,
      slug: a.clinic.slug,
      branch_code: a.clinic.branch_code,
      organization_name: a.clinic.organization_name,
      address_line_1: a.clinic.address_line_1,
      city: a.clinic.city,
      state: a.clinic.state,
      pincode: a.clinic.pincode,
      phone: a.clinic.phone,
      status: a.clinic.status,
      timezone: a.clinic.timezone || "Asia/Kolkata",
    },
  }));

  const overviewQuery = useDoctorEarningsOverview(clinicId || undefined, dateFrom || undefined, dateTo || undefined);
  const breakdownQuery = useDoctorEarningsBreakdown(clinicId || undefined, dateFrom || undefined, dateTo || undefined);

  const summary = overviewQuery.data?.summary;
  const counts = overviewQuery.data?.payment_status_counts;

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">Earnings & Financial Overview</h1>
            <Badge variant="outline" className="border-amber-500/40 bg-amber-500/10 text-amber-700 dark:text-amber-300 text-[11px]">
              Estimated • Pending Settlement
            </Badge>
          </div>
          <p className="text-sm text-muted-foreground">
            Transparent summary of completed consultations, verified collections, commission deductions, and clinic breakdown.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <ClinicSelector
            associations={associations}
            value={clinicId}
            onChange={setClinicId}
          />
          <input
            type="date"
            aria-label="From date"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
            className="h-9 rounded-xl border border-input bg-background px-2.5 text-xs"
          />
          <input
            type="date"
            aria-label="To date"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
            className="h-9 rounded-xl border border-input bg-background px-2.5 text-xs"
          />
        </div>
      </div>

      {summary?.disclaimer ? (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-800 dark:text-amber-200 flex items-start gap-2.5">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
          <p>{summary.disclaimer}</p>
        </div>
      ) : null}

      {overviewQuery.isLoading || breakdownQuery.isLoading ? (
        <PortalLoadingState message="Calculating financial ledger aggregates..." />
      ) : overviewQuery.isError || breakdownQuery.isError || !summary ? (
        <PortalErrorState
          onRetry={() => {
            void overviewQuery.refetch();
            void breakdownQuery.refetch();
          }}
        />
      ) : (
        <>
          <DoctorDashboardStats
            items={[
              {
                title: "Completed Visits",
                value: summary.completed_consultations,
                subtitle: "Eligible consultations",
                icon: <CheckCircle2 className="h-4 w-4" />,
              },
              {
                title: "Gross Consultation Value",
                value: `₹${summary.gross_consultation_value}`,
                subtitle: "Booked fee snapshot total",
                icon: <IndianRupee className="h-4 w-4" />,
              },
              {
                title: "Verified Collected",
                value: `₹${summary.collected_payment_amount}`,
                subtitle: "Paid via payment gateway",
                icon: <CreditCard className="h-4 w-4" />,
              },
              {
                title: "Platform Commission",
                value: `₹${summary.platform_commission_amount}`,
                subtitle: "Internal platform deduction",
                icon: <Landmark className="h-4 w-4" />,
              },
              {
                title: "Est. Net Share",
                value: `₹${summary.estimated_doctor_earnings}`,
                subtitle: "Estimate • Pending clinic payout",
                icon: <IndianRupee className="h-4 w-4" />,
                accentClass: "text-emerald-600 dark:text-emerald-400",
              },
            ]}
          />

          {counts ? (
            <Card className="rounded-2xl border shadow-xs">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-bold">Payment Status Distribution</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-3 text-xs">
                <Badge className="bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30">
                  Paid: {counts.paid}
                </Badge>
                <Badge className="bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30">
                  Pending: {counts.pending}
                </Badge>
                <Badge variant="outline">Not Required: {counts.not_required}</Badge>
                <Badge className="bg-purple-500/15 text-purple-700 dark:text-purple-300 border-purple-500/30">
                  Refunded: {counts.refunded}
                </Badge>
                <span className="text-muted-foreground ml-auto">
                  Paid Out Ledger: <strong className="text-foreground">₹{summary.paid_out_amount}</strong>
                </span>
              </CardContent>
            </Card>
          ) : null}

          {breakdownQuery.data ? <EarningsBreakdownSection breakdown={breakdownQuery.data} /> : null}
        </>
      )}
    </div>
  );
};

export default DoctorEarningsPage;
