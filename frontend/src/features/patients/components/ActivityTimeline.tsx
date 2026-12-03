import { Link } from "react-router-dom";
import {
  Bell,
  CalendarCheck,
  CalendarClock,
  CalendarX,
  CreditCard,
  MessageSquare,
  Star,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { PatientActivityItem } from "../types";

interface ActivityTimelineProps {
  items: PatientActivityItem[];
  emptyMessage?: string;
  className?: string;
}

function getCategoryStyle(category: string) {
  switch (category) {
    case "APPOINTMENT_BOOKED":
      return {
        icon: CalendarCheck,
        badgeClass: "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
      };
    case "APPOINTMENT_RESCHEDULED":
      return {
        icon: CalendarClock,
        badgeClass: "bg-indigo-500/10 text-indigo-600 dark:text-indigo-400",
      };
    case "APPOINTMENT_CANCELLED":
      return {
        icon: CalendarX,
        badgeClass: "bg-rose-500/10 text-rose-600 dark:text-rose-400",
      };
    case "PAYMENT_COMPLETED":
      return {
        icon: CreditCard,
        badgeClass: "bg-sky-500/10 text-sky-600 dark:text-sky-400",
      };
    case "REVIEW_SUBMITTED":
      return {
        icon: Star,
        badgeClass: "bg-amber-500/10 text-amber-600 dark:text-amber-400",
      };
    case "REVIEW_RESPONSE":
      return {
        icon: MessageSquare,
        badgeClass: "bg-violet-500/10 text-violet-600 dark:text-violet-400",
      };
    default:
      return {
        icon: Bell,
        badgeClass: "bg-muted text-muted-foreground",
      };
  }
}

function formatActivityDate(value: string): string {
  const dt = new Date(value);
  if (Number.isNaN(dt.getTime())) return value;
  return dt.toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  });
}

function isSafeRelativeUrl(url: string): boolean {
  return url.startsWith("/") && !url.startsWith("//");
}

export function ActivityTimeline({
  items,
  emptyMessage = "No recent activity yet.",
  className,
}: ActivityTimelineProps) {
  if (items.length === 0) {
    return (
      <div
        className={cn(
          "rounded-2xl border border-dashed border-border bg-card/60 p-8 text-center text-sm text-muted-foreground",
          className
        )}
      >
        {emptyMessage}
      </div>
    );
  }

  return (
    <ol className={cn("space-y-3", className)}>
      {items.map((item) => {
        const style = getCategoryStyle(item.category);
        const Icon = style.icon;
        return (
          <li
            key={item.id}
            className="flex items-start gap-3.5 rounded-xl border border-border/70 bg-card p-3.5 transition-colors hover:border-border"
          >
            <div className={cn("flex h-9 w-9 shrink-0 items-center justify-center rounded-xl mt-0.5", style.badgeClass)}>
              <Icon className="h-4 w-4" />
            </div>

            <div className="min-w-0 flex-1 space-y-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-semibold text-foreground">{item.title}</p>
                <span className="text-[11px] text-muted-foreground">{formatActivityDate(item.created_at)}</span>
              </div>
              <p className="text-xs text-muted-foreground leading-relaxed">{item.description}</p>
              {item.action_url && isSafeRelativeUrl(item.action_url) ? (
                <Link
                  to={item.action_url}
                  className="inline-flex text-xs font-medium text-primary hover:underline pt-0.5"
                >
                  Open details
                </Link>
              ) : null}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
