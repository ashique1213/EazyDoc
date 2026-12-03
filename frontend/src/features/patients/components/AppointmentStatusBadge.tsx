import React from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Clock, HelpCircle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { AppointmentStatus, PaymentStatus } from "@/features/appointments/types";

export const AppointmentStatusBadge: React.FC<{ status: AppointmentStatus }> = ({ status }) => {
  switch (status) {
    case "CONFIRMED":
      return (
        <Badge className="bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30 text-[11px] gap-1">
          <CheckCircle2 className="h-3 w-3" /> Confirmed
        </Badge>
      );
    case "COMPLETED":
      return (
        <Badge className="bg-blue-500/15 text-blue-700 dark:text-blue-300 border-blue-500/30 text-[11px] gap-1">
          <CheckCircle2 className="h-3 w-3" /> Completed
        </Badge>
      );
    case "CANCELLED":
      return (
        <Badge className="bg-destructive/15 text-destructive border-destructive/30 text-[11px] gap-1">
          <AlertCircle className="h-3 w-3" /> Cancelled
        </Badge>
      );
    case "NO_SHOW":
      return (
        <Badge className="bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30 text-[11px] gap-1">
          <HelpCircle className="h-3 w-3" /> No Show
        </Badge>
      );
    case "RESCHEDULE_REQUIRED":
      return (
        <Badge className="bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30 text-[11px] gap-1">
          <AlertTriangle className="h-3 w-3" /> Reschedule Needed
        </Badge>
      );
    case "PENDING_CONFIRMATION":
      return (
        <Badge className="bg-sky-500/15 text-sky-700 dark:text-sky-300 border-sky-500/30 text-[11px] gap-1">
          <Clock className="h-3 w-3" /> Pending Confirmation
        </Badge>
      );
    default:
      return <Badge variant="outline" className="text-[11px]">{status}</Badge>;
  }
};

export const PaymentStatusBadge: React.FC<{ status: PaymentStatus }> = ({ status }) => {
  switch (status) {
    case "PAID":
      return <Badge variant="outline" className="text-[10px] border-emerald-400/50 text-emerald-700 bg-emerald-500/10">Paid</Badge>;
    case "PENDING":
      return <Badge variant="outline" className="text-[10px] border-amber-400/50 text-amber-700 bg-amber-500/10">Payment Pending</Badge>;
    case "FAILED":
      return <Badge variant="outline" className="text-[10px] border-destructive/40 text-destructive bg-destructive/10">Payment Failed</Badge>;
    case "REFUNDED":
    case "PARTIALLY_REFUNDED":
      return <Badge variant="outline" className="text-[10px] border-purple-400/50 text-purple-700 bg-purple-500/10">{status.replace("_", " ")}</Badge>;
    case "REFUND_PENDING":
      return <Badge variant="outline" className="text-[10px] border-indigo-400/50 text-indigo-700 bg-indigo-500/10">Refund Pending</Badge>;
    case "NOT_REQUIRED":
      return <Badge variant="outline" className="text-[10px] text-muted-foreground">No Fee</Badge>;
    default:
      return <Badge variant="outline" className="text-[10px]">{status}</Badge>;
  }
};
