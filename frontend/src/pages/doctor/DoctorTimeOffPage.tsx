import React, { useState } from "react";
import { CalendarOff, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useDoctorClinics } from "@/features/doctorClinics";
import {
  ClinicSelector,
  PortalConfirmationDialog,
  PortalEmptyState,
  PortalErrorState,
  PortalInlineAlert,
  PortalLoadingState,
  TimeOffRequestForm,
  useCancelDoctorTimeOff,
  useDoctorTimeOffRequests,
  type DoctorPortalClinicAssociation,
  type DoctorTimeOffRequestItem,
} from "@/features/doctorPortal";

function statusBadgeClass(status: DoctorTimeOffRequestItem["status"]) {
  switch (status) {
    case "APPROVED":
      return "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30";
    case "REJECTED":
      return "bg-destructive/15 text-destructive border-destructive/30";
    case "CANCELLED":
      return "bg-muted text-muted-foreground border-border";
    default:
      return "bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30";
  }
}

export const DoctorTimeOffPage: React.FC = () => {
  const [clinicFilter, setClinicFilter] = useState("");
  const [cancellingItem, setCancellingItem] = useState<DoctorTimeOffRequestItem | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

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
  const activeAssociations = associations.filter((a) => a.status === "ACTIVE");

  const { data: requests, isLoading, isError, refetch } = useDoctorTimeOffRequests(clinicFilter || undefined);
  const cancelMut = useCancelDoctorTimeOff();

  const handleConfirmCancel = () => {
    if (!cancellingItem) return;
    cancelMut.mutate(cancellingItem.id, {
      onSuccess: () => {
        setCancellingItem(null);
        setFeedback("Pending time-off request cancelled.");
        void refetch();
      },
    });
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Time Off & Leave Requests</h1>
          <p className="text-sm text-muted-foreground">
            Submit full-day, partial-day, or multi-day leave requests per clinic branch for approval.
          </p>
        </div>

        <ClinicSelector
          associations={associations}
          value={clinicFilter}
          onChange={setClinicFilter}
        />
      </div>

      {feedback ? <PortalInlineAlert variant="success" message={feedback} /> : null}

      <TimeOffRequestForm
        activeAssociations={activeAssociations}
        onSubmitted={() => void refetch()}
      />

      <Card className="rounded-2xl border shadow-xs">
        <CardHeader>
          <CardTitle className="text-base">Submitted Requests</CardTitle>
          <CardDescription>Track clinic approval status and synced availability blocks.</CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <PortalLoadingState message="Loading leave history..." />
          ) : isError ? (
            <PortalErrorState onRetry={() => void refetch()} />
          ) : (requests ?? []).length === 0 ? (
            <PortalEmptyState
              icon={<CalendarOff className="h-5 w-5" />}
              title="No time-off requests found"
              description="Submitted leave requests for your affiliated clinics will appear here."
            />
          ) : (
            <div className="space-y-3">
              {(requests ?? []).map((item) => (
                <div
                  key={item.id}
                  className="rounded-xl border border-border/70 bg-background/60 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                >
                  <div className="space-y-1 text-xs">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-sm text-foreground">{item.clinic_name}</span>
                      <Badge className={statusBadgeClass(item.status)}>{item.status_display}</Badge>
                      <Badge variant="outline">{item.leave_type_display}</Badge>
                      <Badge variant="secondary">{item.reason_display}</Badge>
                    </div>
                    <p className="text-muted-foreground font-mono">
                      {new Date(item.start_datetime).toLocaleString("en-IN")} →{" "}
                      {new Date(item.end_datetime).toLocaleString("en-IN")}
                    </p>
                    {item.notes ? <p className="text-foreground/80">Note: {item.notes}</p> : null}
                    {item.review_notes ? (
                      <p className="text-muted-foreground">
                        Clinic review ({item.reviewed_by_name || "Reviewer"}): {item.review_notes}
                      </p>
                    ) : null}
                  </div>

                  {item.status === "PENDING" ? (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() => setCancellingItem(item)}
                      className="gap-1.5 text-xs text-destructive border-destructive/30 hover:bg-destructive/10 shrink-0"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Cancel Request
                    </Button>
                  ) : null}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <PortalConfirmationDialog
        isOpen={Boolean(cancellingItem)}
        title="Cancel Time-Off Request"
        description={`Are you sure you want to withdraw your pending leave request at ${cancellingItem?.clinic_name}?`}
        confirmLabel="Cancel Request"
        isLoading={cancelMut.isPending}
        onConfirm={handleConfirmCancel}
        onCancel={() => setCancellingItem(null)}
      />
    </div>
  );
};

export default DoctorTimeOffPage;
