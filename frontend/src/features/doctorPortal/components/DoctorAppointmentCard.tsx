import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Building2,
  Calendar,
  CheckCircle2,
  Clock,
  UserCheck,
  UserX,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { AppointmentStatusBadge, PaymentStatusBadge } from "@/features/patients";
import type { DoctorAppointmentItem } from "../types";

interface DoctorAppointmentCardProps {
  appointment: DoctorAppointmentItem;
  onConfirm?: (appt: DoctorAppointmentItem) => void;
  onComplete?: (appt: DoctorAppointmentItem) => void;
  onNoShow?: (appt: DoctorAppointmentItem) => void;
  busyId?: string | null;
}

export const DoctorAppointmentCard: React.FC<DoctorAppointmentCardProps> = ({
  appointment,
  onConfirm,
  onComplete,
  onNoShow,
  busyId,
}) => {
  const isBusy = busyId === appointment.id;

  return (
    <Card className="rounded-2xl border border-border/80 shadow-xs hover:border-primary/40 transition-all">
      <CardContent className="p-5">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-1.5 min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h4 className="font-bold text-base text-foreground">{appointment.patient.display_name}</h4>
              <span className="text-[11px] font-mono bg-muted px-2 py-0.5 rounded text-muted-foreground">
                {appointment.booking_reference}
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-1 font-medium text-foreground">
                <Building2 className="h-3.5 w-3.5 text-primary" />
                {appointment.clinic.name}
              </span>
              {appointment.clinic.branch_code ? (
                <span className="font-mono text-[11px]">({appointment.clinic.branch_code})</span>
              ) : null}
              <span>• {appointment.clinic.city}</span>
              <span>• {appointment.consultation_type}</span>
            </div>

            <div className="flex flex-wrap items-center gap-3 pt-0.5 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-1 font-semibold text-foreground">
                <Calendar className="h-3.5 w-3.5 text-primary" />
                {appointment.local_date}
              </span>
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3.5 w-3.5 text-primary" />
                {appointment.local_start_time} – {appointment.local_end_time} ({appointment.clinic.timezone})
              </span>
            </div>
          </div>

          <div className="flex flex-col gap-3 border-t pt-3 lg:border-t-0 lg:pt-0 lg:items-end shrink-0">
            <div className="flex flex-wrap items-center gap-2">
              <AppointmentStatusBadge status={appointment.status} />
              <PaymentStatusBadge status={appointment.payment_status} />
              <span className="text-sm font-black text-emerald-600 dark:text-emerald-400">
                ₹{appointment.consultation_fee}
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {appointment.can_confirm && onConfirm ? (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={isBusy}
                  onClick={() => onConfirm(appointment)}
                  className="h-8 gap-1 text-xs"
                >
                  <UserCheck className="h-3.5 w-3.5 text-primary" />
                  Confirm
                </Button>
              ) : null}

              {appointment.can_complete && onComplete ? (
                <Button
                  type="button"
                  size="sm"
                  disabled={isBusy}
                  onClick={() => onComplete(appointment)}
                  className="h-8 gap-1 text-xs bg-emerald-600 hover:bg-emerald-700 text-white"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Complete
                </Button>
              ) : null}

              {appointment.can_mark_no_show && onNoShow ? (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={isBusy}
                  onClick={() => onNoShow(appointment)}
                  className="h-8 gap-1 text-xs text-amber-700 dark:text-amber-300 border-amber-500/40 hover:bg-amber-500/10"
                >
                  <UserX className="h-3.5 w-3.5" />
                  No-Show
                </Button>
              ) : null}

              <Link to={`/doctor/appointments/${appointment.id}`}>
                <Button type="button" size="sm" variant="outline" className="h-8 gap-1 text-xs">
                  <span>Details</span>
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
