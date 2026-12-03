import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Building2,
  Calendar,
  Clock,
  Receipt,
  RotateCcw,
  Star,
  Ban,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { AppointmentStatusBadge, PaymentStatusBadge } from "./AppointmentStatusBadge";
import type { PatientAppointmentItem } from "../types";

interface AppointmentCardProps {
  appointment: PatientAppointmentItem;
  onWriteReview?: (appt: PatientAppointmentItem) => void;
  onCancel?: (appt: PatientAppointmentItem) => void;
  onReschedule?: (appt: PatientAppointmentItem) => void;
}

export const AppointmentCard: React.FC<AppointmentCardProps> = ({
  appointment,
  onWriteReview,
  onCancel,
  onReschedule,
}) => {
  const { doctor, clinic } = appointment;

  return (
    <Card className="rounded-2xl border border-border/80 shadow-xs hover:border-primary/40 transition-all">
      <CardContent className="p-5">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          {/* Left: Doctor Avatar, Clinic/Branch & Time */}
          <div className="flex items-start gap-4 min-w-0">
            {doctor.profile_photo ? (
              <img
                src={doctor.profile_photo}
                alt={doctor.full_name}
                className="h-14 w-14 rounded-2xl object-cover ring-1 ring-border flex-shrink-0"
              />
            ) : (
              <div className="flex h-14 w-14 flex-shrink-0 items-center justify-center rounded-2xl bg-primary/10 text-primary font-bold text-lg">
                {doctor.full_name.replace(/^Dr\.\s*/i, "").charAt(0)}
              </div>
            )}

            <div className="space-y-1 min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h4 className="font-bold text-base text-foreground">Dr. {doctor.full_name}</h4>
                <span className="text-xs font-medium text-primary">• {doctor.specialization}</span>
                <span className="text-[11px] font-mono bg-muted px-2 py-0.5 rounded text-muted-foreground">
                  {appointment.booking_reference}
                </span>
              </div>

              <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                <span className="inline-flex items-center gap-1 font-medium text-foreground">
                  <Building2 className="h-3.5 w-3.5 text-primary" />
                  {clinic.name}
                </span>
                {clinic.branch_code && (
                  <span className="font-mono text-[11px]">({clinic.branch_code})</span>
                )}
                <span>• {clinic.city}</span>
                <span>• {appointment.consultation_type}</span>
              </div>

              <div className="flex flex-wrap items-center gap-3 pt-1 text-xs text-muted-foreground">
                <span className="inline-flex items-center gap-1 font-semibold text-foreground">
                  <Calendar className="h-3.5 w-3.5 text-primary" />
                  {appointment.local_date}
                </span>
                <span className="inline-flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5 text-primary" />
                  {appointment.local_start_time} – {appointment.local_end_time} ({clinic.timezone})
                </span>
              </div>

              {appointment.refund_message && (
                <p className="text-[11px] text-purple-700 dark:text-purple-300 pt-1">
                  {appointment.refund_message}
                </p>
              )}
            </div>
          </div>

          {/* Right: Badges, Fee & Actions */}
          <div className="flex flex-col gap-3 border-t pt-3 lg:border-t-0 lg:pt-0 lg:items-end flex-shrink-0">
            <div className="flex flex-wrap items-center gap-2">
              <AppointmentStatusBadge status={appointment.status} />
              <PaymentStatusBadge status={appointment.payment_status} />
              <span className="text-sm font-black text-emerald-600 dark:text-emerald-400">
                ₹{appointment.consultation_fee}
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {appointment.status === "COMPLETED" && appointment.can_review && onWriteReview && (
                <Button
                  type="button"
                  size="sm"
                  onClick={() => onWriteReview(appointment)}
                  className="h-8 gap-1 text-xs font-semibold"
                >
                  <Star className="h-3.5 w-3.5 fill-current" />
                  Write Review
                </Button>
              )}

              {appointment.status === "COMPLETED" && appointment.has_review && (
                <Link to="/patient/reviews">
                  <Button type="button" size="sm" variant="secondary" className="h-8 gap-1 text-xs">
                    <Star className="h-3.5 w-3.5 text-amber-500 fill-amber-500" />
                    {appointment.review_editable ? "View / Edit Review" : "View Review"}
                  </Button>
                </Link>
              )}

              {appointment.is_reschedulable && onReschedule && (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => onReschedule(appointment)}
                  className="h-8 gap-1 text-xs"
                >
                  <RotateCcw className="h-3 w-3" /> Reschedule
                </Button>
              )}

              {appointment.is_cancellable && onCancel && (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => onCancel(appointment)}
                  className="h-8 gap-1 text-xs text-destructive border-destructive/30 hover:bg-destructive/10"
                >
                  <Ban className="h-3 w-3" /> Cancel
                </Button>
              )}

              {appointment.receipt_available && (
                <Link to={`/appointments/${appointment.id}#receipt`}>
                  <Button type="button" size="sm" variant="outline" className="h-8 gap-1 text-xs">
                    <Receipt className="h-3 w-3" /> Receipt
                  </Button>
                </Link>
              )}

              <Link to={`/appointments/${appointment.id}`}>
                <Button size="sm" variant="outline" className="h-8 gap-1 text-xs font-semibold">
                  <span>View Details</span>
                  <ArrowRight className="h-3 w-3" />
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
