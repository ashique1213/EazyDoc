import React from "react";
import { Search, X } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import type { PatientAppointmentsFilterParams } from "../types";

interface AppointmentFiltersProps {
  filters: PatientAppointmentsFilterParams;
  onChange: (next: PatientAppointmentsFilterParams) => void;
  onReset: () => void;
}

const CATEGORIES: Array<{ id: PatientAppointmentsFilterParams["category"]; label: string }> = [
  { id: "upcoming", label: "Upcoming" },
  { id: "completed", label: "Completed" },
  { id: "cancelled", label: "Cancelled" },
  { id: "no_show", label: "No-Show" },
  { id: "all", label: "All History" },
];

export const AppointmentFilters: React.FC<AppointmentFiltersProps> = ({
  filters,
  onChange,
  onReset,
}) => {
  const hasExtraFilters = Boolean(
    filters.search ||
      filters.status ||
      filters.payment_status ||
      filters.date_from ||
      filters.date_to
  );

  return (
    <div className="space-y-4 rounded-2xl border bg-card p-4 shadow-xs">
      {/* Category Tabs */}
      <div className="flex flex-wrap items-center gap-1.5 bg-muted/40 p-1 rounded-xl">
        {CATEGORIES.map((cat) => {
          const active = (filters.category || "upcoming") === cat.id;
          return (
            <button
              key={cat.id}
              type="button"
              onClick={() => onChange({ ...filters, category: cat.id, page: 1 })}
              className={`rounded-lg px-3.5 py-1.5 text-xs font-bold transition ${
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

      {/* Multi-Criteria Filter Row */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div className="relative lg:col-span-2">
          <Search className="h-3.5 w-3.5 absolute left-3 top-2.5 text-muted-foreground" />
          <Input
            placeholder="Search booking ref (EZD-...), doctor, or clinic..."
            value={filters.search || ""}
            onChange={(e) => onChange({ ...filters, search: e.target.value, page: 1 })}
            className="h-8 pl-8 text-xs"
          />
        </div>

        <select
          aria-label="Filter by payment status"
          value={filters.payment_status || ""}
          onChange={(e) => onChange({ ...filters, payment_status: e.target.value || undefined, page: 1 })}
          className="h-8 rounded-lg border border-input bg-background px-2.5 text-xs"
        >
          <option value="">All Payment Statuses</option>
          <option value="PAID">Paid</option>
          <option value="PENDING">Payment Pending</option>
          <option value="FAILED">Failed</option>
          <option value="REFUND_PENDING">Refund Pending</option>
          <option value="REFUNDED">Refunded</option>
        </select>

        <input
          type="date"
          aria-label="From date"
          value={filters.date_from || ""}
          onChange={(e) => onChange({ ...filters, date_from: e.target.value || undefined, page: 1 })}
          className="h-8 rounded-lg border border-input bg-background px-2.5 text-xs"
        />

        <div className="flex items-center gap-2">
          <input
            type="date"
            aria-label="To date"
            value={filters.date_to || ""}
            onChange={(e) => onChange({ ...filters, date_to: e.target.value || undefined, page: 1 })}
            className="h-8 flex-1 rounded-lg border border-input bg-background px-2.5 text-xs"
          />
          {hasExtraFilters && (
            <Button
              type="button"
              size="sm"
              variant="ghost"
              onClick={onReset}
              className="h-8 px-2 text-xs text-muted-foreground"
              title="Reset filters"
            >
              <X className="h-3.5 w-3.5" />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};
