import React, { useState } from "react";
import { CalendarDays } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useDoctorClinics } from "@/features/doctorClinics";
import {
  DoctorAppointmentCard,
  DoctorAppointmentFilters,
  PortalConfirmationDialog,
  PortalEmptyState,
  PortalErrorState,
  PortalInlineAlert,
  PortalLoadingState,
  useCompleteDoctorAppointment,
  useConfirmDoctorAppointment,
  useDoctorAppointments,
  useMarkNoShowDoctorAppointment,
  type DoctorAppointmentItem,
  type DoctorAppointmentsFilterParams,
  type DoctorPortalClinicAssociation,
} from "@/features/doctorPortal";

type PendingWorkflowAction = {
  type: "confirm" | "complete" | "no_show";
  appointment: DoctorAppointmentItem;
} | null;

export const DoctorAppointmentsPage: React.FC = () => {
  const [filters, setFilters] = useState<DoctorAppointmentsFilterParams>({
    category: "today",
    page: 1,
    page_size: 10,
  });
  const [pendingAction, setPendingAction] = useState<PendingWorkflowAction>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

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

  const { data, isLoading, isError, refetch } = useDoctorAppointments(filters);
  const confirmMut = useConfirmDoctorAppointment();
  const completeMut = useCompleteDoctorAppointment();
  const noShowMut = useMarkNoShowDoctorAppointment();

  const appointments = data?.results ?? [];
  const totalCount = data?.count ?? 0;
  const currentPage = filters.page ?? 1;
  const pageSize = filters.page_size ?? 10;
  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));

  const isMutating = confirmMut.isPending || completeMut.isPending || noShowMut.isPending;

  const executePendingAction = () => {
    if (!pendingAction) return;
    setFeedback(null);
    setErrorMsg(null);
    const { type, appointment } = pendingAction;

    const handleSuccess = (msg: string) => {
      setPendingAction(null);
      setFeedback(msg);
      void refetch();
    };
    const handleError = (err: unknown) => {
      const anyErr = err as { response?: { data?: { detail?: string; message?: string } }; message?: string };
      setPendingAction(null);
      setErrorMsg(
        anyErr.response?.data?.detail ||
          anyErr.response?.data?.message ||
          anyErr.message ||
          "Could not update appointment status."
      );
    };

    if (type === "confirm") {
      confirmMut.mutate(
        { appointmentId: appointment.id },
        {
          onSuccess: () => handleSuccess(`Appointment ${appointment.booking_reference} confirmed.`),
          onError: handleError,
        }
      );
    } else if (type === "complete") {
      completeMut.mutate(appointment.id, {
        onSuccess: () => handleSuccess(`Appointment ${appointment.booking_reference} marked as completed.`),
        onError: handleError,
      });
    } else {
      noShowMut.mutate(appointment.id, {
        onSuccess: () => handleSuccess(`Appointment ${appointment.booking_reference} marked as No-Show.`),
        onError: handleError,
      });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Doctor Appointments</h1>
        <p className="text-sm text-muted-foreground">
          Manage your multi-clinic consultations, filter by branch or status, and record visit outcomes.
        </p>
      </div>

      {feedback ? <PortalInlineAlert variant="success" message={feedback} /> : null}
      {errorMsg ? <PortalInlineAlert variant="error" message={errorMsg} /> : null}

      <DoctorAppointmentFilters
        filters={filters}
        associations={associations}
        onChange={setFilters}
        onReset={() => setFilters({ category: "today", page: 1, page_size: 10 })}
      />

      {isLoading ? (
        <PortalLoadingState message="Loading assigned consultations..." />
      ) : isError ? (
        <PortalErrorState onRetry={() => void refetch()} />
      ) : appointments.length === 0 ? (
        <PortalEmptyState
          icon={<CalendarDays className="h-5 w-5" />}
          title="No appointments in this view"
          description="Try switching appointment category or clearing active clinic and date filters."
        />
      ) : (
        <div className="space-y-4">
          {appointments.map((appt) => (
            <DoctorAppointmentCard
              key={appt.id}
              appointment={appt}
              busyId={isMutating ? pendingAction?.appointment.id : null}
              onConfirm={(a) => setPendingAction({ type: "confirm", appointment: a })}
              onComplete={(a) => setPendingAction({ type: "complete", appointment: a })}
              onNoShow={(a) => setPendingAction({ type: "no_show", appointment: a })}
            />
          ))}

          {totalPages > 1 ? (
            <div className="flex items-center justify-between rounded-2xl border bg-card px-4 py-3 text-xs">
              <span className="text-muted-foreground">
                Page {currentPage} of {totalPages} ({totalCount} total)
              </span>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={currentPage <= 1}
                  onClick={() => setFilters({ ...filters, page: currentPage - 1 })}
                >
                  Previous
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={currentPage >= totalPages}
                  onClick={() => setFilters({ ...filters, page: currentPage + 1 })}
                >
                  Next
                </Button>
              </div>
            </div>
          ) : null}
        </div>
      )}

      <PortalConfirmationDialog
        isOpen={Boolean(pendingAction)}
        title={
          pendingAction?.type === "complete"
            ? "Mark Consultation Completed"
            : pendingAction?.type === "no_show"
            ? "Mark Patient No-Show"
            : "Confirm Appointment"
        }
        description={
          pendingAction?.type === "complete"
            ? `Confirm completion of consultation ${pendingAction.appointment.booking_reference} for ${pendingAction.appointment.patient.display_name}?`
            : pendingAction?.type === "no_show"
            ? `Mark patient ${pendingAction.appointment.patient.display_name} as No-Show for ${pendingAction.appointment.booking_reference}? Reminders will be cancelled.`
            : `Confirm appointment ${pendingAction?.appointment.booking_reference}?`
        }
        confirmVariant={pendingAction?.type === "no_show" ? "destructive" : "default"}
        confirmLabel={
          pendingAction?.type === "complete"
            ? "Mark Completed"
            : pendingAction?.type === "no_show"
            ? "Mark No-Show"
            : "Confirm"
        }
        isLoading={isMutating}
        onConfirm={executePendingAction}
        onCancel={() => setPendingAction(null)}
      />
    </div>
  );
};

export default DoctorAppointmentsPage;
