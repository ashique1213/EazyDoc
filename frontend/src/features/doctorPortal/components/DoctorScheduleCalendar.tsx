import React, { useMemo, useState } from "react";
import { Calendar as CalendarIcon, ChevronLeft, ChevronRight, Clock, LayoutGrid } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useDoctorAvailabilityCalendar } from "../hooks";
import { PortalErrorState, PortalLoadingState } from "./PortalPrimitives";

type CalendarViewMode = "day" | "week" | "month";

function formatYmd(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export const DoctorScheduleCalendar: React.FC<{ clinicId?: string }> = ({ clinicId }) => {
  const [viewMode, setViewMode] = useState<CalendarViewMode>("week");
  const [anchorDate, setAnchorDate] = useState<Date>(() => new Date());

  const { startDate, endDate } = useMemo(() => {
    const start = new Date(anchorDate);
    const end = new Date(anchorDate);
    if (viewMode === "day") {
      return { startDate: formatYmd(start), endDate: formatYmd(end) };
    }
    if (viewMode === "month") {
      start.setDate(1);
      const last = new Date(anchorDate.getFullYear(), anchorDate.getMonth() + 1, 0);
      return { startDate: formatYmd(start), endDate: formatYmd(last) };
    }
    // Week view (Mon–Sun or Sunday–Sat from today/start of week)
    start.setDate(anchorDate.getDate() - anchorDate.getDay());
    end.setDate(start.getDate() + 6);
    return { startDate: formatYmd(start), endDate: formatYmd(end) };
  }, [anchorDate, viewMode]);

  const { data, isLoading, isError, refetch } = useDoctorAvailabilityCalendar(
    startDate,
    endDate,
    clinicId
  );

  const shiftPeriod = (direction: -1 | 1) => {
    setAnchorDate((prev) => {
      const next = new Date(prev);
      if (viewMode === "day") next.setDate(prev.getDate() + direction);
      else if (viewMode === "week") next.setDate(prev.getDate() + direction * 7);
      else next.setMonth(prev.getMonth() + direction);
      return next;
    });
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border bg-card p-4">
        <div className="flex items-center gap-2">
          <Button type="button" variant="outline" size="icon" onClick={() => shiftPeriod(-1)} aria-label="Previous">
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={() => setAnchorDate(new Date())}>
            Today
          </Button>
          <Button type="button" variant="outline" size="icon" onClick={() => shiftPeriod(1)} aria-label="Next">
            <ChevronRight className="h-4 w-4" />
          </Button>
          <span className="ml-2 text-sm font-bold text-foreground">
            {startDate} {endDate !== startDate ? `→ ${endDate}` : ""}
          </span>
        </div>

        <div className="inline-flex rounded-xl border bg-muted/40 p-1">
          {(["day", "week", "month"] as CalendarViewMode[]).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setViewMode(mode)}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold capitalize transition-colors",
                viewMode === mode
                  ? "bg-background text-foreground shadow-xs"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              {mode === "month" ? <LayoutGrid className="h-3.5 w-3.5" /> : <CalendarIcon className="h-3.5 w-3.5" />}
              {mode}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <PortalLoadingState message="Calculating real-time availability across clinics..." />
      ) : isError ? (
        <PortalErrorState onRetry={() => void refetch()} />
      ) : (
        <div className={cn("grid gap-3", viewMode === "month" ? "sm:grid-cols-2 lg:grid-cols-4" : "grid-cols-1")}>
          {(data?.days ?? []).map((day) => (
            <div key={day.date} className="rounded-2xl border bg-card p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border/60 pb-2">
                <div>
                  <p className="text-sm font-bold text-foreground">
                    {day.day_name} • {day.date}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                  <Badge className="bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30">
                    {day.available_slots_count} Open
                  </Badge>
                  <Badge className="bg-sky-500/15 text-sky-700 dark:text-sky-300 border-sky-500/30">
                    {day.booked_slots_count} Booked
                  </Badge>
                  {day.blocked_or_leave_count > 0 ? (
                    <Badge className="bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30">
                      {day.blocked_or_leave_count} Unavailable
                    </Badge>
                  ) : null}
                </div>
              </div>

              {day.clinics.length === 0 ? (
                <p className="text-xs text-muted-foreground">No recurring shifts configured for this weekday.</p>
              ) : (
                <div className="space-y-3">
                  {day.clinics.map((clinicBlock) => (
                    <div key={clinicBlock.clinic_id} className="space-y-2 rounded-xl bg-muted/20 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                        <span className="font-semibold text-foreground">{clinicBlock.clinic_name}</span>
                        <span className="text-[11px] text-muted-foreground">{clinicBlock.timezone}</span>
                      </div>

                      {viewMode !== "month" ? (
                        <div className="flex flex-wrap gap-1.5">
                          {clinicBlock.slots.map((slot) => {
                            const isBooked =
                              !slot.is_available && (slot.reason || "").toLowerCase().includes("booked");
                            return (
                              <span
                                key={`${slot.schedule_id}-${slot.start_time}`}
                                title={slot.reason || "Available slot"}
                                className={cn(
                                  "inline-flex items-center gap-1 rounded-lg border px-2 py-1 text-[11px] font-mono",
                                  slot.is_available
                                    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
                                    : isBooked
                                    ? "border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-300"
                                    : "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300"
                                )}
                              >
                                <Clock className="h-3 w-3" />
                                {slot.start_time}
                              </span>
                            );
                          })}
                        </div>
                      ) : null}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
