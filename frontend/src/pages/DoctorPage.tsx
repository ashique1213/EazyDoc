import { useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  Bell,
  Building2,
  Calendar,
  CalendarCheck2,
  CalendarDays,
  CalendarOff,
  CalendarX2,
  CheckCircle2,
  Clock,
  Edit3,
  IndianRupee,
  ShieldCheck,
  Star,
  UserPlus,
  UserX,
} from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useDoctorMe } from "@/features/doctors";
import { useDoctorClinicInvitations } from "@/features/doctorClinics";
import {
  ClinicSelector,
  DoctorAppointmentCard,
  DoctorDashboardStats,
  PortalEmptyState,
  PortalErrorState,
  PortalLoadingState,
  useDoctorDashboard,
} from "@/features/doctorPortal";

export function DoctorPage() {
  const [selectedClinicId, setSelectedClinicId] = useState("");
  const { data: doctor, isLoading: doctorLoading } = useDoctorMe();
  const { data: pendingInvitations } = useDoctorClinicInvitations();
  const dashboardQuery = useDoctorDashboard(selectedClinicId || undefined);

  const dashboard = dashboardQuery.data;
  const kpis = dashboard?.kpis;
  const pendingCount = pendingInvitations?.length || 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Doctor Practice Suite</h1>
          <p className="text-sm text-muted-foreground">
            Unified multi-clinic dashboard tracking today's visits, availability, reviews, and estimated earnings.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {dashboard?.clinic_associations && dashboard.clinic_associations.length > 0 ? (
            <ClinicSelector
              associations={dashboard.clinic_associations}
              value={selectedClinicId}
              onChange={setSelectedClinicId}
            />
          ) : null}

          {doctor ? (
            <>
              <Link to="/doctor/appointments">
                <Button size="sm" className="gap-1.5 text-xs">
                  <CalendarDays className="h-3.5 w-3.5" />
                  My Appointments
                </Button>
              </Link>
              <Link to="/doctor/time-off">
                <Button variant="outline" size="sm" className="gap-1.5 text-xs">
                  <CalendarOff className="h-3.5 w-3.5" />
                  Request Time Off
                </Button>
              </Link>
              <Link to="/doctor/profile">
                <Button variant="outline" size="sm" className="gap-1.5 text-xs">
                  <Edit3 className="h-3.5 w-3.5" />
                  Profile
                </Button>
              </Link>
            </>
          ) : (
            <Link to="/doctor/profile">
              <Button size="sm" className="gap-1.5 text-xs">
                <UserPlus className="h-3.5 w-3.5" />
                Setup Profile
              </Button>
            </Link>
          )}
        </div>
      </div>

      {/* Verification Status & Invitation Banners */}
      {!doctorLoading ? (
        <>
          {!doctor ? (
            <Alert className="border-amber-500/30 bg-amber-500/10 text-amber-800 dark:text-amber-300">
              <AlertTriangle className="h-4 w-4 text-amber-600" />
              <AlertTitle className="text-sm font-semibold">Doctor Profile Incomplete</AlertTitle>
              <AlertDescription className="text-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mt-1">
                <span>
                  Complete your doctor profile and medical council registration number to submit for verification.
                </span>
                <Link to="/doctor/profile">
                  <Button size="sm" variant="outline" className="h-7 text-xs gap-1">
                    Complete Profile <ArrowRight className="h-3 w-3" />
                  </Button>
                </Link>
              </AlertDescription>
            </Alert>
          ) : doctor.verification_status === "PENDING" ? (
            <Alert className="border-blue-500/30 bg-blue-500/10 text-blue-800 dark:text-blue-300">
              <Clock className="h-4 w-4 text-blue-600" />
              <AlertTitle className="text-sm font-semibold">Verification Pending Review</AlertTitle>
              <AlertDescription className="text-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mt-1">
                <span>
                  Registration {doctor.registration_number} is currently under Super Admin verification review.
                </span>
                <Link to="/doctor/verification">
                  <Button size="sm" variant="outline" className="h-7 text-xs gap-1">
                    View Status <ArrowRight className="h-3 w-3" />
                  </Button>
                </Link>
              </AlertDescription>
            </Alert>
          ) : doctor.verification_status === "REJECTED" ? (
            <Alert variant="destructive" className="border-rose-500/40 bg-rose-500/10">
              <AlertCircle className="h-4 w-4" />
              <AlertTitle className="text-sm font-semibold">Verification Action Required</AlertTitle>
              <AlertDescription className="text-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mt-1">
                <span>{doctor.verification_notes || "Please review and resubmit verification details."}</span>
                <Link to="/doctor/verification">
                  <Button size="sm" variant="destructive" className="h-7 text-xs gap-1">
                    Correct & Resubmit <ArrowRight className="h-3 w-3" />
                  </Button>
                </Link>
              </AlertDescription>
            </Alert>
          ) : doctor.verification_status === "VERIFIED" ? (
            <Alert className="border-emerald-500/30 bg-emerald-500/10 text-emerald-800 dark:text-emerald-300">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              <AlertTitle className="text-sm font-semibold">
                Verified Practitioner — {doctor.full_name} ({doctor.specialization})
              </AlertTitle>
              <AlertDescription className="text-xs mt-1">
                Registered with {doctor.registration_council} ({doctor.registration_number}). Publicly eligible at approved clinics.
              </AlertDescription>
            </Alert>
          ) : null}

          {pendingCount > 0 ? (
            <Alert className="border-blue-500/30 bg-blue-500/10 text-blue-800 dark:text-blue-300">
              <Clock className="h-4 w-4 text-blue-600" />
              <AlertTitle className="text-sm font-semibold flex items-center gap-2">
                Pending Clinic Invitations
                <Badge className="bg-blue-600 text-white text-[10px] h-5">{pendingCount} New</Badge>
              </AlertTitle>
              <AlertDescription className="text-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mt-1">
                <span>You have {pendingCount} healthcare clinic invitation(s) awaiting response.</span>
                <Link to="/doctor/clinics">
                  <Button size="sm" className="h-7 text-xs gap-1 shadow-sm">
                    Review Invitations <ArrowRight className="h-3 w-3" />
                  </Button>
                </Link>
              </AlertDescription>
            </Alert>
          ) : null}
        </>
      ) : null}

      {/* Dashboard Data */}
      {dashboardQuery.isLoading ? (
        <PortalLoadingState message="Loading live practice metrics..." />
      ) : dashboardQuery.isError ? (
        doctor ? <PortalErrorState onRetry={() => void dashboardQuery.refetch()} /> : null
      ) : dashboard && kpis ? (
        <>
          <DoctorDashboardStats
            items={[
              {
                title: "Total Visits",
                value: kpis.total_appointments,
                subtitle: "Booked consultations",
                icon: <Calendar className="h-4 w-4" />,
              },
              {
                title: "Today",
                value: kpis.today_appointments,
                subtitle: "Scheduled today (local TZ)",
                icon: <CalendarDays className="h-4 w-4" />,
              },
              {
                title: "Upcoming",
                value: kpis.upcoming_appointments,
                subtitle: "Active queue",
                icon: <Clock className="h-4 w-4" />,
              },
              {
                title: "Completed",
                value: kpis.completed_appointments,
                subtitle: "Finished consultations",
                icon: <CalendarCheck2 className="h-4 w-4" />,
                accentClass: "text-emerald-600 dark:text-emerald-400",
              },
              {
                title: "Cancelled",
                value: kpis.cancelled_appointments,
                subtitle: "Cancelled visits",
                icon: <CalendarX2 className="h-4 w-4" />,
              },
              {
                title: "No-Show",
                value: kpis.no_show_appointments,
                subtitle: "Missed visits",
                icon: <UserX className="h-4 w-4" />,
              },
              {
                title: "Active Clinics",
                value: kpis.active_clinics_count,
                subtitle: "Connected locations",
                icon: <Building2 className="h-4 w-4" />,
              },
              {
                title: "Rating",
                value: kpis.average_rating > 0 ? `${kpis.average_rating.toFixed(1)}★` : "—",
                subtitle: `${kpis.total_published_reviews} published reviews`,
                icon: <Star className="h-4 w-4 fill-amber-400 text-amber-400" />,
              },
              {
                title: "Reviews",
                value: kpis.total_published_reviews,
                subtitle: "Verified patient feedback",
                icon: <ShieldCheck className="h-4 w-4" />,
              },
              {
                title: "Est. Earnings",
                value: `₹${kpis.estimated_consultation_earnings}`,
                subtitle: "Estimate • Pending payout",
                icon: <IndianRupee className="h-4 w-4" />,
                accentClass: "text-emerald-600 dark:text-emerald-400",
              },
            ]}
          />

          {/* Main Grid */}
          <div className="grid gap-6 lg:grid-cols-12">
            {/* Today & Upcoming Appointments */}
            <div className="space-y-6 lg:col-span-8">
              <Card className="rounded-2xl border shadow-xs">
                <CardHeader className="flex flex-row items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-base">Today's Schedule & Visits</CardTitle>
                    <CardDescription className="text-xs">
                      Active recurring shifts and appointments matching today in each clinic's timezone.
                    </CardDescription>
                  </div>
                  <Link to="/doctor/schedules">
                    <Button variant="outline" size="sm" className="text-xs">
                      Schedule Calendar
                    </Button>
                  </Link>
                </CardHeader>
                <CardContent className="space-y-4">
                  {dashboard.today_shifts.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {dashboard.today_shifts.map((shift) => (
                        <div
                          key={shift.schedule_id}
                          className="rounded-xl border border-primary/20 bg-primary/5 px-3 py-2 text-xs"
                        >
                          <p className="font-bold text-primary">
                            {shift.start_time} – {shift.end_time} ({shift.timezone})
                          </p>
                          <p className="text-muted-foreground">
                            {shift.clinic_name} • {shift.slot_duration_minutes}m slots
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-muted-foreground">No recurring shifts active today.</p>
                  )}

                  {dashboard.today_appointments.length === 0 ? (
                    <PortalEmptyState
                      icon={<CalendarDays className="h-5 w-5" />}
                      title="No appointments today"
                      description="Scheduled consultations for today will appear here for quick confirmation and completion."
                    />
                  ) : (
                    <div className="space-y-3">
                      {dashboard.today_appointments.map((appt) => (
                        <DoctorAppointmentCard key={appt.id} appointment={appt} />
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card className="rounded-2xl border shadow-xs">
                <CardHeader className="flex flex-row items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-base">Upcoming Appointments</CardTitle>
                    <CardDescription className="text-xs">Next confirmed visits across your clinics.</CardDescription>
                  </div>
                  <Link to="/doctor/appointments">
                    <Button variant="outline" size="sm" className="text-xs">
                      Manage All
                    </Button>
                  </Link>
                </CardHeader>
                <CardContent className="space-y-3">
                  {dashboard.upcoming_appointments.length === 0 ? (
                    <p className="text-xs text-muted-foreground">No upcoming appointments in queue.</p>
                  ) : (
                    dashboard.upcoming_appointments.slice(0, 4).map((appt) => (
                      <DoctorAppointmentCard key={appt.id} appointment={appt} />
                    ))
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Right Sidebar Sections */}
            <div className="space-y-6 lg:col-span-4">
              {/* Recent Feedback */}
              <Card className="rounded-2xl border shadow-xs">
                <CardHeader className="flex flex-row items-center justify-between">
                  <CardTitle className="text-base">Recent Patient Feedback</CardTitle>
                  <Link to="/doctor/reviews" className="text-xs text-primary hover:underline">
                    View all
                  </Link>
                </CardHeader>
                <CardContent className="space-y-3">
                  {dashboard.recent_reviews.length === 0 ? (
                    <p className="text-xs text-muted-foreground">No published reviews yet.</p>
                  ) : (
                    dashboard.recent_reviews.map((rev) => (
                      <div key={rev.id} className="rounded-xl border border-border/70 p-3 space-y-1 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-foreground">{rev.author_display}</span>
                          <Badge variant="outline" className="gap-1 text-amber-600 border-amber-500/30">
                            <Star className="h-3 w-3 fill-amber-400 text-amber-400" />
                            {rev.overall_rating}
                          </Badge>
                        </div>
                        <p className="text-[11px] text-muted-foreground">{rev.clinic_name}</p>
                        <p className="text-foreground/80 line-clamp-2">{rev.review_text}</p>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>

              {/* Notifications */}
              <Card className="rounded-2xl border shadow-xs">
                <CardHeader className="flex flex-row items-center justify-between">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Bell className="h-4 w-4 text-primary" />
                    Recent Notifications
                  </CardTitle>
                  <Link to="/doctor/notifications" className="text-xs text-primary hover:underline">
                    Center
                  </Link>
                </CardHeader>
                <CardContent className="space-y-2.5">
                  {dashboard.recent_notifications.length === 0 ? (
                    <p className="text-xs text-muted-foreground">No recent notifications.</p>
                  ) : (
                    dashboard.recent_notifications.map((n) => (
                      <div key={n.id} className="rounded-xl border border-border/60 p-3 text-xs space-y-1">
                        <p className="font-semibold text-foreground">{n.title}</p>
                        <p className="text-muted-foreground line-clamp-2">{n.message}</p>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>

              {/* Quick Actions */}
              <Card className="rounded-2xl border shadow-xs">
                <CardHeader>
                  <CardTitle className="text-base">Quick Actions</CardTitle>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-2">
                  <Link to="/doctor/clinics">
                    <Button variant="outline" size="sm" className="w-full text-xs">
                      My Clinics
                    </Button>
                  </Link>
                  <Link to="/doctor/earnings">
                    <Button variant="outline" size="sm" className="w-full text-xs">
                      Earnings
                    </Button>
                  </Link>
                  <Link to="/doctor/time-off">
                    <Button variant="outline" size="sm" className="w-full text-xs">
                      Time Off
                    </Button>
                  </Link>
                  <Link to="/doctor/settings">
                    <Button variant="outline" size="sm" className="w-full text-xs">
                      Settings
                    </Button>
                  </Link>
                </CardContent>
              </Card>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}

export default DoctorPage;
