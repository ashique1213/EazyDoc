import { useState } from "react";
import { Link } from "react-router-dom";
import { CalendarDays, List, Search } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { AppointmentCancelDialog, AppointmentRescheduleModal } from "@/features/appointments";
import {
  AppointmentCalendar,
  AppointmentCard,
  AppointmentFilters,
  PortalEmptyState,
  PortalInlineAlert,
  PortalSectionSkeleton,
  usePatientAppointments,
  type PatientAppointmentItem,
  type PatientAppointmentsFilterParams,
} from "@/features/patients";
import { ReviewFormModal } from "@/features/reviews";
import { cn } from "@/lib/utils";

export function PatientAppointmentsPage() {
  const [viewMode, setViewMode] = useState<"list" | "calendar">("list");
  const [filters, setFilters] = useState<PatientAppointmentsFilterParams>({
    category: "upcoming",
    page: 1,
    page_size: 10,
    ordering: "start_at",
  });

  const [cancellingAppt, setCancellingAppt] = useState<PatientAppointmentItem | null>(null);
  const [reschedulingAppt, setReschedulingAppt] = useState<PatientAppointmentItem | null>(null);
  const [reviewingAppt, setReviewingAppt] = useState<PatientAppointmentItem | null>(null);

  const { data, isLoading, isError, refetch } = usePatientAppointments(filters);
  const appointments = data?.results ?? [];
  const totalCount = data?.count ?? 0;
  const currentPage = filters.page ?? 1;
  const pageSize = filters.page_size ?? 10;
  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));

  return (
    <div className="container mx-auto max-w-5xl px-4 py-8 sm:px-6 space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Badge variant="outline" className="text-primary border-primary/30 mb-1">
            Patient Portal
          </Badge>
          <h1 className="text-2xl font-black tracking-tight text-foreground sm:text-3xl">
            My Appointments
          </h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Search, filter, reschedule, cancel within clinic cutoffs, or download payment receipts.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex rounded-xl border border-border bg-muted/40 p-1">
            <button
              type="button"
              onClick={() => setViewMode("list")}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors",
                viewMode === "list"
                  ? "bg-background text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              <List className="h-3.5 w-3.5" />
              List
            </button>
            <button
              type="button"
              onClick={() => setViewMode("calendar")}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors",
                viewMode === "calendar"
                  ? "bg-background text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              <CalendarDays className="h-3.5 w-3.5" />
              Calendar
            </button>
          </div>

          <Link to="/doctors">
            <Button type="button" size="sm" className="gap-2 font-bold shadow-sm">
              <Search className="h-4 w-4" />
              Book New Appointment
            </Button>
          </Link>
        </div>
      </div>

      {viewMode === "calendar" ? (
        <AppointmentCalendar initialView="month" />
      ) : (
        <>
          <AppointmentFilters
            filters={filters}
            onChange={setFilters}
            onReset={() =>
              setFilters({
                category: "upcoming",
                page: 1,
                page_size: 10,
                ordering: "start_at",
              })
            }
          />

          {isLoading ? (
            <PortalSectionSkeleton rows={4} />
          ) : isError ? (
            <PortalInlineAlert
              variant="error"
              title="Unable to load appointments"
              message="There was a problem retrieving your appointments. Please try again."
              actionLabel="Retry"
              onAction={() => void refetch()}
            />
          ) : appointments.length === 0 ? (
            <PortalEmptyState
              icon={CalendarDays}
              title="No matching appointments"
              description="Try clearing your filters or book a new consultation with a verified doctor."
              actionLabel="Find Doctors"
              actionTo="/doctors"
            />
          ) : (
            <div className="space-y-4">
              {appointments.map((appointment) => (
                <AppointmentCard
                  key={appointment.id}
                  appointment={appointment}
                  onCancel={setCancellingAppt}
                  onReschedule={setReschedulingAppt}
                  onWriteReview={setReviewingAppt}
                />
              ))}

              {totalPages > 1 ? (
                <div className="flex items-center justify-between rounded-2xl border border-border bg-card px-4 py-3 text-xs">
                  <span className="text-muted-foreground">
                    Showing page {currentPage} of {totalPages} ({totalCount} total)
                  </span>
                  <div className="flex items-center gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={currentPage <= 1}
                      onClick={() => setFilters({ ...filters, page: currentPage - 1 })}
                    >
                      Previous
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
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
        </>
      )}

      {cancellingAppt ? (
        <AppointmentCancelDialog
          isOpen={Boolean(cancellingAppt)}
          onClose={() => setCancellingAppt(null)}
          appointment={cancellingAppt}
          onSuccess={() => void refetch()}
        />
      ) : null}

      {reschedulingAppt ? (
        <AppointmentRescheduleModal
          isOpen={Boolean(reschedulingAppt)}
          onClose={() => setReschedulingAppt(null)}
          appointment={reschedulingAppt}
          onSuccess={() => void refetch()}
        />
      ) : null}

      <ReviewFormModal
        isOpen={Boolean(reviewingAppt)}
        onClose={() => setReviewingAppt(null)}
        appointmentId={reviewingAppt?.id}
        doctorName={reviewingAppt?.doctor.full_name}
        clinicName={reviewingAppt?.clinic.name}
        onSuccess={() => void refetch()}
      />
    </div>
  );
}

export default PatientAppointmentsPage;
