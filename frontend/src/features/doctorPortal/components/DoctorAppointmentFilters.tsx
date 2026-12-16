import React from "react";
import { Search, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type {
  DoctorAppointmentsFilterParams,
  DoctorPortalClinicAssociation,
} from "../types";
import { ClinicSelector } from "./PortalPrimitives";

interface DoctorAppointmentFiltersProps {
  filters: DoctorAppointmentsFilterParams;
  associations: DoctorPortalClinicAssociation[];
  onChange: (next: DoctorAppointmentsFilterParams) => void;
  onReset: () => void;
}

const CATEGORIES: Array<{ id: DoctorAppointmentsFilterParams["category"]; label: string }> = [
  { id: "today", label: "Today" },
  { id: "upcoming", label: "Upcoming" },
  { id: "completed", label: "Completed" },
  { id: "cancelled", label: "Cancelled" },
  { id: "no_show", label: "No-Show" },
  { id: "all", label: "All History" },
];

export const DoctorAppointmentFilters: React.FC<DoctorAppointmentFiltersProps> = ({
  filters,
  associations,
  onChange,
  onReset,
}) => {
  const hasExtraFilters = Boolean(
    filters.search || filters.clinic_id || filters.payment_status || filters.date || filters.status
  );

  return (
    <div className="space-y-4 rounded-2xl border bg-card p-4 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-1.5 bg-muted/40 p-1 rounded-xl">
          {CATEGORIES.map((cat) => {
            const active = (filters.category || "today") === cat.id;
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => onChange({ ...filters, category: cat.id, page: 1 })}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                  active
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                {cat.label}
              </button>
            );
          })}
        </div>

        <ClinicSelector
          associations={associations}
          value={filters.clinic_id || ""}
          onChange={(clinicId) => onChange({ ...filters, clinic_id: clinicId || undefined, page: 1 })}
        />
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div className="relative lg:col-span-2">
          <Search className="h-3.5 w-3.5 absolute left-3 top-2.5 text-muted-foreground" />
          <Input
            placeholder="Search booking ref, patient name, or clinic..."
            value={filters.search || ""}
            onChange={(e) => onChange({ ...filters, search: e.target.value, page: 1 })}
            className="h-8 pl-8 text-xs"
          />
        </div>

        <select
          aria-label="Filter by appointment status"
          value={filters.status || ""}
          onChange={(e) => onChange({ ...filters, status: e.target.value || undefined, page: 1 })}
          className="h-8 rounded-lg border border-input bg-background px-2.5 text-xs"
        >
          <option value="">All Statuses</option>
          <option value="PENDING_CONFIRMATION">Pending Confirmation</option>
          <option value="CONFIRMED">Confirmed</option>
          <option value="COMPLETED">Completed</option>
          <option value="CANCELLED">Cancelled</option>
          <option value="NO_SHOW">No-Show</option>
          <option value="RESCHEDULE_REQUIRED">Reschedule Required</option>
        </select>

        <select
          aria-label="Filter by payment status"
          value={filters.payment_status || ""}
          onChange={(e) => onChange({ ...filters, payment_status: e.target.value || undefined, page: 1 })}
          className="h-8 rounded-lg border border-input bg-background px-2.5 text-xs"
        >
          <option value="">All Payment Statuses</option>
          <option value="PAID">Paid</option>
          <option value="PENDING">Pending</option>
          <option value="NOT_REQUIRED">Not Required</option>
          <option value="REFUNDED">Refunded</option>
        </select>

        <div className="flex items-center gap-2">
          <input
            type="date"
            aria-label="Filter by appointment date"
            value={filters.date || ""}
            onChange={(e) => onChange({ ...filters, date: e.target.value || undefined, page: 1 })}
            className="h-8 flex-1 rounded-lg border border-input bg-background px-2.5 text-xs"
          />
          {hasExtraFilters ? (
            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={onReset}
              aria-label="Clear filters"
              className="h-8 w-8 shrink-0"
            >
              <X className="h-3.5 w-3.5" />
            </Button>
          ) : null}
        </div>
      </div>
    </div>
  );
};
