import { Bell, Mail } from "lucide-react";
import { cn } from "@/lib/utils";
import type { PatientSettingsData, PatientSettingsUpdatePayload } from "../types";

interface NotificationPreferencesProps {
  settings: PatientSettingsData["notifications"];
  onToggle: (payload: PatientSettingsUpdatePayload) => void;
  disabled?: boolean;
}

type BooleanPrefKey = Exclude<keyof PatientSettingsData["notifications"], "updated_at">;

const CHANNELS: Array<{ key: BooleanPrefKey; title: string; description: string }> = [
  {
    key: "email_enabled",
    title: "Email Notifications",
    description: "Receive booking confirmations, schedule changes, and receipts via email.",
  },
  {
    key: "in_app_enabled",
    title: "In-App Notifications",
    description: "Show real-time alerts and updates inside your EazyDoc notification center.",
  },
];

const CATEGORIES: Array<{ key: BooleanPrefKey; title: string; description: string }> = [
  {
    key: "appointment_reminders_enabled",
    title: "Appointment Reminders",
    description: "Pre-visit reminders ahead of your scheduled appointment.",
  },
  {
    key: "appointment_updates_enabled",
    title: "Booking, Cancellation & Reschedule Alerts",
    description: "Immediate confirmation when an appointment is booked, rescheduled, or cancelled.",
  },
  {
    key: "payment_updates_enabled",
    title: "Payment & Refund Updates",
    description: "Receipt notices and refund status updates for online payments.",
  },
  {
    key: "review_responses_enabled",
    title: "Doctor & Clinic Review Responses",
    description: "Notify when a doctor or clinic responds to feedback you submitted.",
  },
  {
    key: "clinic_announcements_enabled",
    title: "Clinic Announcements",
    description: "Important service notices from clinics you have booked with.",
  },
];

export function NotificationPreferences({
  settings,
  onToggle,
  disabled = false,
}: NotificationPreferencesProps) {
  const renderSwitchRow = (item: { key: BooleanPrefKey; title: string; description: string }) => {
    const checked = Boolean(settings[item.key]);
    return (
      <div
        key={item.key}
        className="flex items-center justify-between gap-4 rounded-xl border border-border/70 bg-background/60 p-4"
      >
        <div className="space-y-0.5">
          <p className="text-sm font-semibold text-foreground">{item.title}</p>
          <p className="text-xs text-muted-foreground">{item.description}</p>
        </div>

        <button
          type="button"
          role="switch"
          aria-checked={checked}
          aria-label={item.title}
          disabled={disabled}
          onClick={() => onToggle({ [item.key]: !checked })}
          className={cn(
            "relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border-2 border-transparent transition-colors focus:outline-none focus:ring-2 focus:ring-primary/40 disabled:opacity-50",
            checked ? "bg-primary" : "bg-muted-foreground/30"
          )}
        >
          <span
            className={cn(
              "pointer-events-none inline-block h-5 w-5 rounded-full bg-white shadow transition-transform",
              checked ? "translate-x-5" : "translate-x-0"
            )}
          />
        </button>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
          <Mail className="h-4 w-4 text-primary" />
          <span>Delivery Channels</span>
        </div>
        <div className="space-y-2.5">{CHANNELS.map(renderSwitchRow)}</div>
      </div>

      <div className="space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
          <Bell className="h-4 w-4 text-primary" />
          <span>Notification Categories</span>
        </div>
        <div className="space-y-2.5">{CATEGORIES.map(renderSwitchRow)}</div>
      </div>
    </div>
  );
}
