import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Calendar as CalendarIcon, ChevronLeft, ChevronRight, Clock, LayoutGrid, List, MapPin } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { usePatientCalendar } from "../hooks";
import type { CalendarEventItem } from "../types";
import { AppointmentStatusBadge } from "./AppointmentStatusBadge";
import { PortalInlineAlert, PortalSectionSkeleton } from "./PortalFeedback";

type CalendarViewMode = "month" | "week" | "list";

interface AppointmentCalendarProps {
  initialView?: CalendarViewMode;
  className?: string;
}

function formatYmd(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function getMonthGridRange(anchor: Date) {
  const firstOfMonth = new Date(anchor.getFullYear(), anchor.getMonth(), 1);
  const lastOfMonth = new Date(anchor.getFullYear(), anchor.getMonth() + 1, 0);
  const start = new Date(firstOfMonth);
  start.setDate(firstOfMonth.getDate() - firstOfMonth.getDay());
  const end = new Date(lastOfMonth);
  end.setDate(lastOfMonth.getDate() + (6 - lastOfMonth.getDay()));
  return { start, end };
}

function getWeekRange(anchor: Date) {
  const start = new Date(anchor);
  start.setDate(anchor.getDate() - anchor.getDay());
  const end = new Date(start);
  end.setDate(start.getDate() + 6);
  return { start, end };
}

function buildDayCells(start: Date, end: Date): Date[] {
  const cells: Date[] = [];
  const cursor = new Date(start);
  while (cursor <= end) {
    cells.push(new Date(cursor));
    cursor.setDate(cursor.getDate() + 1);
  }
  return cells;
}

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

export function AppointmentCalendar({
  initialView = "month",
  className,
}: AppointmentCalendarProps) {
  const [viewMode, setViewMode] = useState<CalendarViewMode>(initialView);
  const [anchorDate, setAnchorDate] = useState<Date>(() => new Date());

  const { rangeStart, rangeEnd, cells } = useMemo(() => {
    const range = viewMode === "week" ? getWeekRange(anchorDate) : getMonthGridRange(anchorDate);
    return {
      rangeStart: formatYmd(range.start),
      rangeEnd: formatYmd(range.end),
      cells: buildDayCells(range.start, range.end),
    };
  }, [anchorDate, viewMode]);

  const { data, isLoading, isError, refetch } = usePatientCalendar(rangeStart, rangeEnd);

  const eventsByDay = useMemo(() => {
    const map = new Map<string, CalendarEventItem[]>();
    for (const event of data?.events ?? []) {
      const existing = map.get(event.local_date) ?? [];
      existing.push(event);
      map.set(event.local_date, existing);
    }
    return map;
  }, [data?.events]);

  const movePeriod = (direction: -1 | 1) => {
    setAnchorDate((prev) => {
      const next = new Date(prev);
      if (viewMode === "week") {
        next.setDate(prev.getDate() + direction * 7);
      } else {
        next.setMonth(prev.getMonth() + direction);
      }
      return next;
    });
  };

  const todayYmd = formatYmd(new Date());
  const headerLabel =
    viewMode === "week"
      ? `${cells[0]?.toLocaleDateString("en-IN", { day: "numeric", month: "short" })} – ${cells[cells.length - 1]?.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}`
      : anchorDate.toLocaleDateString("en-IN", { month: "long", year: "numeric" });

  return (
    <div className={cn("space-y-4", className)}>
      {/* Calendar Header & Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-card p-4">
        <div className="flex items-center gap-2">
          <Button type="button" variant="outline" size="icon" onClick={() => movePeriod(-1)} aria-label="Previous period">
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={() => setAnchorDate(new Date())}>
            Today
          </Button>
          <Button type="button" variant="outline" size="icon" onClick={() => movePeriod(1)} aria-label="Next period">
            <ChevronRight className="h-4 w-4" />
          </Button>
          <h2 className="ml-2 text-base font-bold text-foreground">{headerLabel}</h2>
        </div>

        <div className="inline-flex rounded-xl border border-border bg-muted/40 p-1">
          <button
            type="button"
            onClick={() => setViewMode("month")}
            className={cn(
              "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors",
              viewMode === "month" ? "bg-background text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"
            )}
          >
            <LayoutGrid className="h-3.5 w-3.5" />
            Month
          </button>
          <button
            type="button"
            onClick={() => setViewMode("week")}
            className={cn(
              "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors",
              viewMode === "week" ? "bg-background text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"
            )}
          >
            <CalendarIcon className="h-3.5 w-3.5" />
            Week
          </button>
          <button
            type="button"
            onClick={() => setViewMode("list")}
            className={cn(
              "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors",
              viewMode === "list" ? "bg-background text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"
            )}
          >
            <List className="h-3.5 w-3.5" />
            Agenda
          </button>
        </div>
      </div>

      {isLoading ? (
        <PortalSectionSkeleton rows={4} />
      ) : isError ? (
        <PortalInlineAlert
          variant="error"
          title="Unable to load calendar events"
          message="Please retry to load your scheduled appointments."
          actionLabel="Retry"
          onAction={() => void refetch()}
        />
      ) : viewMode === "list" ? (
        <div className="space-y-3">
          {(data?.events ?? []).length === 0 ? (
            <div className="rounded-2xl border border-dashed border-border bg-card/60 p-10 text-center text-sm text-muted-foreground">
              No appointments scheduled in this date range.
            </div>
          ) : (
            (data?.events ?? []).map((ev) => (
              <Link
                key={ev.id}
                to={`/appointments/${ev.id}`}
                className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-border bg-card p-4 hover:border-primary/40 transition-colors"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-foreground">{ev.doctor_name}</span>
                    <span className="text-xs text-muted-foreground">({ev.specialization})</span>
                    <AppointmentStatusBadge status={ev.status} />
                  </div>
                  <div className="flex flex-wrap items-center gap-4 text-xs text-muted-foreground">
                    <span className="flex items-center gap-1">
                      <CalendarIcon className="h-3.5 w-3.5 text-primary" />
                      {ev.local_date}
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5 text-primary" />
                      {ev.local_start_time} – {ev.local_end_time} ({ev.clinic_timezone})
                    </span>
                    <span className="flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5 text-primary" />
                      {ev.clinic_name}
                    </span>
                  </div>
                </div>
                <span className="font-mono text-xs text-primary">{ev.booking_reference}</span>
              </Link>
            ))
          )}
        </div>
      ) : (
        <div className="rounded-2xl border border-border bg-card overflow-hidden">
          <div className="grid grid-cols-7 border-b border-border bg-muted/40">
            {WEEKDAYS.map((day) => (
              <div key={day} className="px-2 py-2.5 text-center text-xs font-semibold text-muted-foreground">
                {day}
              </div>
            ))}
          </div>
          <div className="grid grid-cols-7 divide-x divide-y divide-border/70">
            {cells.map((dayDate) => {
              const ymd = formatYmd(dayDate);
              const dayEvents = eventsByDay.get(ymd) ?? [];
              const inCurrentMonth = dayDate.getMonth() === anchorDate.getMonth();
              const isToday = ymd === todayYmd;

              return (
                <div
                  key={ymd}
                  className={cn(
                    "min-h-[112px] p-2 space-y-1.5 transition-colors",
                    viewMode === "month" && !inCurrentMonth ? "bg-muted/20 text-muted-foreground/60" : "bg-card",
                    isToday ? "ring-1 ring-inset ring-primary/40 bg-primary/[0.02]" : ""
                  )}
                >
                  <div className="flex items-center justify-between">
                    <span
                      className={cn(
                        "inline-flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold",
                        isToday ? "bg-primary text-primary-foreground" : "text-foreground"
                      )}
                    >
                      {dayDate.getDate()}
                    </span>
                    {dayEvents.length > 0 ? (
                      <span className="text-[10px] font-medium text-muted-foreground">{dayEvents.length} appt</span>
                    ) : null}
                  </div>

                  <div className="space-y-1">
                    {dayEvents.map((ev) => (
                      <Link
                        key={ev.id}
                        to={`/appointments/${ev.id}`}
                        title={`${ev.local_start_time} ${ev.doctor_name} (${ev.clinic_name})`}
                        className="block rounded-lg border border-primary/20 bg-primary/10 px-2 py-1 text-[11px] hover:bg-primary/20 transition-colors"
                      >
                        <p className="font-semibold text-primary truncate">{ev.local_start_time}</p>
                        <p className="text-foreground font-medium truncate">{ev.doctor_name}</p>
                        <p className="text-[10px] text-muted-foreground truncate">{ev.clinic_name}</p>
                      </Link>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
