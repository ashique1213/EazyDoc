import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  Calendar,
  CalendarCheck2,
  CalendarDays,
  CalendarX2,
  CreditCard,
  Heart,
  Search,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { AppointmentCancelDialog, AppointmentRescheduleModal } from "@/features/appointments";
import { ReviewFormModal } from "@/features/reviews";
import {
  ActivityTimeline,
  AppointmentCard,
  PortalEmptyState,
  PortalInlineAlert,
  PortalSectionSkeleton,
  usePatientDashboard,
  type PatientAppointmentItem,
} from "@/features/patients";

export function PatientPage() {
  const { data, isLoading, isError, refetch } = usePatientDashboard();

  const [cancellingAppt, setCancellingAppt] = useState<PatientAppointmentItem | null>(null);
  const [reschedulingAppt, setReschedulingAppt] = useState<PatientAppointmentItem | null>(null);
  const [reviewingAppt, setReviewingAppt] = useState<PatientAppointmentItem | null>(null);

  const kpis = data?.kpis;
  const upcomingAppointments = data?.upcoming_appointments ?? [];
  const recentActivity = data?.recent_activity ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Patient Portal</h1>
          <p className="text-sm text-muted-foreground">
            Track your upcoming consultations, recent account activity, saved doctors, and receipts.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Link to="/doctors">
            <Button type="button" size="sm" className="gap-2 font-bold shadow-sm">
              <Search className="h-4 w-4" />
              <span>Book Appointment</span>
            </Button>
          </Link>
          <Link to="/patient/calendar">
            <Button type="button" size="sm" variant="outline" className="gap-2">
              <CalendarDays className="h-4 w-4" />
              <span>Calendar</span>
            </Button>
          </Link>
          <Link to="/my-appointments">
            <Button type="button" size="sm" variant="outline" className="gap-2">
              <Calendar className="h-4 w-4" />
              <span>All Appointments</span>
            </Button>
          </Link>
        </div>
      </div>

      {isError ? (
        <PortalInlineAlert
          variant="error"
          title="Unable to load patient dashboard"
          message="Please check your connection and try again."
          actionLabel="Retry"
          onAction={() => void refetch()}
        />
      ) : null}

      {/* Overview KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <Card className="rounded-2xl border border-border shadow-sm">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Total Visits
            </CardTitle>
            <Calendar className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {isLoading ? "--" : kpis?.total_appointments ?? 0}
            </div>
            <p className="text-xs text-muted-foreground">All booked consultations</p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border border-border shadow-sm">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Upcoming
            </CardTitle>
            <CalendarDays className="h-4 w-4 text-emerald-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {isLoading ? "--" : kpis?.upcoming_appointments ?? 0}
            </div>
            <p className="text-xs text-muted-foreground">Confirmed schedule</p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border border-border shadow-sm">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Completed
            </CardTitle>
            <CalendarCheck2 className="h-4 w-4 text-sky-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {isLoading ? "--" : kpis?.completed_appointments ?? 0}
            </div>
            <p className="text-xs text-muted-foreground">Finished visits</p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border border-border shadow-sm">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Cancelled
            </CardTitle>
            <CalendarX2 className="h-4 w-4 text-rose-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {isLoading ? "--" : kpis?.cancelled_appointments ?? 0}
            </div>
            <p className="text-xs text-muted-foreground">Cancelled bookings</p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border border-border shadow-sm">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Pending Pay
            </CardTitle>
            <CreditCard className="h-4 w-4 text-amber-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {isLoading ? "--" : kpis?.pending_payments ?? 0}
            </div>
            <p className="text-xs text-muted-foreground">Awaiting verification</p>
          </CardContent>
        </Card>

        <Link to="/patient/favorites" className="block group">
          <Card className="rounded-2xl border border-border shadow-sm h-full transition-colors group-hover:border-primary/40">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Saved Doctors
              </CardTitle>
              <Heart className="h-4 w-4 text-rose-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-black text-foreground">
                {isLoading ? "--" : kpis?.saved_doctors ?? 0}
              </div>
              <p className="text-xs text-primary group-hover:underline">View favorites</p>
            </CardContent>
          </Card>
        </Link>
      </div>

      {/* Main Content Split */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Upcoming Appointments */}
        <Card className="rounded-2xl border border-border shadow-sm lg:col-span-7">
          <CardHeader className="flex flex-row items-center justify-between gap-2">
            <div>
              <CardTitle>Upcoming Appointments</CardTitle>
              <CardDescription>
                Manage your next clinic visits, rescheduling windows, and confirmations.
              </CardDescription>
            </div>
            <Link to="/my-appointments">
              <Button type="button" variant="outline" size="sm">
                View All
              </Button>
            </Link>
          </CardHeader>
          <CardContent className="space-y-4">
            {isLoading ? (
              <PortalSectionSkeleton rows={3} />
            ) : upcomingAppointments.length === 0 ? (
              <PortalEmptyState
                icon={CalendarDays}
                title="No upcoming appointments"
                description="Book a verified doctor at your preferred clinic branch to see your schedule here."
                actionLabel="Find a Doctor"
                actionTo="/doctors"
              />
            ) : (
              upcomingAppointments.map((appointment) => (
                <AppointmentCard
                  key={appointment.id}
                  appointment={appointment}
                  onCancel={setCancellingAppt}
                  onReschedule={setReschedulingAppt}
                  onWriteReview={setReviewingAppt}
                />
              ))
            )}
          </CardContent>
        </Card>

        {/* Recent Activity Feed */}
        <Card className="rounded-2xl border border-border shadow-sm lg:col-span-5">
          <CardHeader className="flex flex-row items-center justify-between gap-2">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-primary" />
                Recent Activity
              </CardTitle>
              <CardDescription>
                Bookings, reschedules, payments, reviews, and clinic updates.
              </CardDescription>
            </div>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <PortalSectionSkeleton rows={4} />
            ) : (
              <ActivityTimeline items={recentActivity} />
            )}
          </CardContent>
        </Card>
      </div>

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

export default PatientPage;
