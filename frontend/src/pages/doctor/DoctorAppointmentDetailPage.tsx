import React, { useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  Building2,
  Calendar,
  CheckCircle2,
  Clock,
  CreditCard,
  History,
  Phone,
  User,
  UserCheck,
  UserX,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ReportUnavailabilityModal } from "@/features/appointments";
import { AppointmentStatusBadge, PaymentStatusBadge } from "@/features/patients";
import {
  PortalConfirmationDialog,
  PortalErrorState,
  PortalInlineAlert,
  PortalLoadingState,
  useCompleteDoctorAppointment,
  useConfirmDoctorAppointment,
  useDoctorAppointmentDetail,
  useMarkNoShowDoctorAppointment,
} from "@/features/doctorPortal";

export const DoctorAppointmentDetailPage: React.FC = () => {
  const { appointmentId } = useParams<{ appointmentId: string }>();
  const { data: appointment, isLoading, isError, refetch } = useDoctorAppointmentDetail(appointmentId);

  const confirmMut = useConfirmDoctorAppointment();
  const completeMut = useCompleteDoctorAppointment();
  const noShowMut = useMarkNoShowDoctorAppointment();

  const [confirmAction, setConfirmAction] = useState<"confirm" | "complete" | "no_show" | null>(null);
  const [unavailOpen, setUnavailOpen] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (isLoading) return <PortalLoadingState message="Loading appointment details..." />;
  if (isError || !appointment) return <PortalErrorState onRetry={() => void refetch()} />;

  const isBusy = confirmMut.isPending || completeMut.isPending || noShowMut.isPending;

  const runAction = () => {
    if (!confirmAction) return;
    setFeedback(null);
    setErrorMsg(null);
    const onErr = (err: unknown) => {
      const anyErr = err as { response?: { data?: { detail?: string; message?: string } }; message?: string };
      setConfirmAction(null);
      setErrorMsg(
        anyErr.response?.data?.detail || anyErr.response?.data?.message || anyErr.message || "Update failed."
      );
    };
    if (confirmAction === "confirm") {
      confirmMut.mutate(
        { appointmentId: appointment.id },
        {
          onSuccess: () => {
            setConfirmAction(null);
            setFeedback("Appointment confirmed.");
            void refetch();
          },
          onError: onErr,
        }
      );
    } else if (confirmAction === "complete") {
      completeMut.mutate(appointment.id, {
        onSuccess: () => {
          setConfirmAction(null);
          setFeedback("Appointment marked as completed.");
          void refetch();
        },
        onError: onErr,
      });
    } else {
      noShowMut.mutate(appointment.id, {
        onSuccess: () => {
          setConfirmAction(null);
          setFeedback("Appointment marked as No-Show.");
          void refetch();
        },
        onError: onErr,
      });
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link to="/doctor/appointments">
            <Button type="button" variant="ghost" size="icon" className="h-8 w-8">
              <ArrowLeft className="h-4 w-4" />
            </Button>
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold tracking-tight">Consultation Details</h1>
              <Badge variant="outline" className="font-mono text-xs">
                {appointment.booking_reference}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground">
              Booked on {new Date(appointment.created_at).toLocaleString("en-IN")}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <AppointmentStatusBadge status={appointment.status} />
          <PaymentStatusBadge status={appointment.payment_status} />
        </div>
      </div>

      {feedback ? <PortalInlineAlert variant="success" message={feedback} /> : null}
      {errorMsg ? <PortalInlineAlert variant="error" message={errorMsg} /> : null}

      {/* Core Metadata */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground flex items-center gap-2">
              <User className="h-4 w-4 text-primary" />
              Patient & Visit Info
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <p className="font-bold text-foreground text-base">{appointment.patient.display_name}</p>
            {appointment.patient.phone ? (
              <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                <Phone className="h-3.5 w-3.5 text-primary" />
                {appointment.patient.phone}
              </p>
            ) : null}
            <p className="text-xs text-muted-foreground">
              Type: <strong className="text-foreground">{appointment.consultation_type}</strong>
            </p>
            {appointment.patient_note ? (
              <div className="rounded-xl bg-muted/30 p-3 text-xs text-muted-foreground mt-2">
                <strong className="text-foreground block mb-0.5">Patient Booking Note:</strong>
                {appointment.patient_note}
              </div>
            ) : null}
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground flex items-center gap-2">
              <Building2 className="h-4 w-4 text-primary" />
              Clinic, Schedule & Fee
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            <p className="font-bold text-foreground text-sm">
              {appointment.clinic.name}{" "}
              {appointment.clinic.branch_code ? `(${appointment.clinic.branch_code})` : ""}
            </p>
            <p className="text-muted-foreground">
              {appointment.clinic.address_line_1}, {appointment.clinic.city}, {appointment.clinic.state}{" "}
              {appointment.clinic.pincode}
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-1 font-medium text-foreground">
              <span className="inline-flex items-center gap-1">
                <Calendar className="h-3.5 w-3.5 text-primary" />
                {appointment.local_date}
              </span>
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3.5 w-3.5 text-primary" />
                {appointment.local_start_time} – {appointment.local_end_time} ({appointment.clinic.timezone})
              </span>
            </div>
            <div className="flex items-center justify-between pt-2 border-t border-border/60">
              <span className="flex items-center gap-1 text-muted-foreground">
                <CreditCard className="h-3.5 w-3.5 text-emerald-600" />
                Consultation Fee Snapshot
              </span>
              <span className="text-base font-black text-emerald-600 dark:text-emerald-400">
                ₹{appointment.consultation_fee}
              </span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Visit Workflow Controls */}
      <Card className="rounded-2xl border shadow-xs">
        <CardHeader className="pb-3">
          <CardTitle className="text-sm font-bold">Visit Workflow Actions</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap items-center gap-3">
          {appointment.can_confirm ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={isBusy}
              onClick={() => setConfirmAction("confirm")}
              className="gap-1.5"
            >
              <UserCheck className="h-4 w-4 text-primary" />
              Confirm Visit
            </Button>
          ) : null}

          {appointment.can_complete ? (
            <Button
              type="button"
              size="sm"
              disabled={isBusy}
              onClick={() => setConfirmAction("complete")}
              className="gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white"
            >
              <CheckCircle2 className="h-4 w-4" />
              Mark Completed
            </Button>
          ) : null}

          {appointment.can_mark_no_show ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={isBusy}
              onClick={() => setConfirmAction("no_show")}
              className="gap-1.5 text-amber-700 dark:text-amber-300 border-amber-500/40 hover:bg-amber-500/10"
            >
              <UserX className="h-4 w-4" />
              Mark No-Show
            </Button>
          ) : null}

          {appointment.can_report_unavailability ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={isBusy}
              onClick={() => setUnavailOpen(true)}
              className="gap-1.5 text-destructive border-destructive/30 hover:bg-destructive/10"
            >
              <AlertTriangle className="h-4 w-4" />
              Report Unavailability
            </Button>
          ) : null}

          {!appointment.can_confirm &&
          !appointment.can_complete &&
          !appointment.can_mark_no_show &&
          !appointment.can_report_unavailability ? (
            <p className="text-xs text-muted-foreground">
              No further workflow transitions are available for status <strong>{appointment.status}</strong>.
            </p>
          ) : null}
        </CardContent>
      </Card>

      {/* Audit History */}
      <Card className="rounded-2xl border shadow-xs">
        <CardHeader className="pb-3">
          <CardTitle className="text-sm font-bold flex items-center gap-2">
            <History className="h-4 w-4 text-primary" />
            Appointment Audit Trail
          </CardTitle>
        </CardHeader>
        <CardContent>
          {(appointment.history ?? []).length === 0 ? (
            <p className="text-xs text-muted-foreground">No status transitions logged yet.</p>
          ) : (
            <ol className="space-y-2.5 text-xs">
              {(appointment.history ?? []).map((entry) => (
                <li key={entry.id} className="rounded-xl border border-border/70 bg-muted/20 p-3 space-y-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold text-foreground">
                      {entry.event_type} ({entry.previous_status || "NEW"} → {entry.new_status})
                    </span>
                    <span className="text-muted-foreground font-mono">
                      {new Date(entry.created_at).toLocaleString("en-IN")}
                    </span>
                  </div>
                  <p className="text-muted-foreground">
                    Actor: <strong className="text-foreground">{entry.actor_name}</strong> ({entry.actor_role || "SYSTEM"})
                    {entry.reason ? ` — "${entry.reason}"` : ""}
                  </p>
                </li>
              ))}
            </ol>
          )}
        </CardContent>
      </Card>

      <PortalConfirmationDialog
        isOpen={Boolean(confirmAction)}
        title={
          confirmAction === "complete"
            ? "Mark Consultation Completed"
            : confirmAction === "no_show"
            ? "Mark Patient No-Show"
            : "Confirm Appointment"
        }
        description={`Proceed with updating appointment ${appointment.booking_reference}? This transition is logged in the audit trail.`}
        confirmVariant={confirmAction === "no_show" ? "destructive" : "default"}
        isLoading={isBusy}
        onConfirm={runAction}
        onCancel={() => setConfirmAction(null)}
      />

      <ReportUnavailabilityModal
        isOpen={unavailOpen}
        onClose={() => setUnavailOpen(false)}
        appointment={appointment}
        clinicScope={false}
        onSuccess={() => {
          setFeedback("Unavailability reported; patient notified for rescheduling.");
          void refetch();
        }}
      />
    </div>
  );
};

export default DoctorAppointmentDetailPage;
