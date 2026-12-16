import React from "react";
import { AlertCircle, Building2, Loader2, X } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { DoctorPortalClinicAssociation } from "../types";

interface ClinicSelectorProps {
  associations: DoctorPortalClinicAssociation[];
  value: string;
  onChange: (clinicId: string) => void;
  includeAllOption?: boolean;
  allLabel?: string;
  className?: string;
}

export const ClinicSelector: React.FC<ClinicSelectorProps> = ({
  associations,
  value,
  onChange,
  includeAllOption = true,
  allLabel = "All Affiliated Clinics",
  className,
}) => {
  return (
    <div className={cn("inline-flex items-center gap-2", className)}>
      <Building2 className="h-4 w-4 text-primary shrink-0" />
      <select
        aria-label="Filter by clinic"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="h-9 rounded-xl border border-input bg-background px-3 text-xs font-medium text-foreground focus:outline-none focus:ring-2 focus:ring-ring"
      >
        {includeAllOption ? <option value="">{allLabel}</option> : null}
        {associations.map((assoc) => (
          <option key={assoc.id} value={assoc.clinic.id}>
            {assoc.clinic.name}
            {assoc.clinic.branch_code ? ` (${assoc.clinic.branch_code})` : ""}
            {assoc.status !== "ACTIVE" ? ` [${assoc.status}]` : ""}
          </option>
        ))}
      </select>
    </div>
  );
};

export interface DashboardStatItem {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  accentClass?: string;
}

export const DoctorDashboardStats: React.FC<{ items: DashboardStatItem[] }> = ({ items }) => (
  <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
    {items.map((item) => (
      <Card
        key={item.title}
        className="rounded-2xl border border-border/80 shadow-xs hover:border-primary/30 transition-colors"
      >
        <CardHeader className="flex flex-row items-center justify-between pb-2">
          <CardTitle className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
            {item.title}
          </CardTitle>
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
            {item.icon}
          </div>
        </CardHeader>
        <CardContent>
          <div className={cn("text-2xl font-black tracking-tight", item.accentClass || "text-foreground")}>
            {item.value}
          </div>
          {item.subtitle ? (
            <p className="text-[11px] text-muted-foreground mt-0.5">{item.subtitle}</p>
          ) : null}
        </CardContent>
      </Card>
    ))}
  </div>
);

export const PortalLoadingState: React.FC<{ message?: string }> = ({ message = "Loading..." }) => (
  <div className="flex flex-col items-center justify-center rounded-2xl border bg-card/50 py-14 text-muted-foreground space-y-2">
    <Loader2 className="h-6 w-6 animate-spin text-primary" />
    <span className="text-xs font-medium">{message}</span>
  </div>
);

export const PortalEmptyState: React.FC<{
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="rounded-2xl border border-dashed border-border bg-card/60 p-10 text-center space-y-3">
    <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-muted text-muted-foreground">
      {icon}
    </div>
    <h3 className="text-base font-bold text-foreground">{title}</h3>
    <p className="mx-auto max-w-md text-xs text-muted-foreground leading-relaxed">{description}</p>
    {action ? <div className="pt-2">{action}</div> : null}
  </div>
);

export const PortalErrorState: React.FC<{
  title?: string;
  message?: string;
  onRetry?: () => void;
}> = ({
  title = "Unable to load data",
  message = "An unexpected error occurred while retrieving your practice records.",
  onRetry,
}) => (
  <div className="rounded-2xl border border-destructive/30 bg-destructive/5 p-8 text-center space-y-3">
    <AlertCircle className="mx-auto h-8 w-8 text-destructive" />
    <h3 className="text-sm font-bold text-destructive">{title}</h3>
    <p className="text-xs text-muted-foreground">{message}</p>
    {onRetry ? (
      <Button type="button" size="sm" variant="outline" onClick={onRetry}>
        Try Again
      </Button>
    ) : null}
  </div>
);

export const PortalInlineAlert: React.FC<{
  variant: "success" | "error" | "info";
  title?: string;
  message: string;
}> = ({ variant, title, message }) => {
  const styles =
    variant === "error"
      ? "border-destructive/30 bg-destructive/10 text-destructive"
      : variant === "success"
      ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
      : "border-primary/30 bg-primary/10 text-primary";
  return (
    <div className={cn("rounded-xl border p-4 text-xs space-y-0.5", styles)}>
      {title ? <p className="font-bold">{title}</p> : null}
      <p>{message}</p>
    </div>
  );
};

interface PortalConfirmationDialogProps {
  isOpen: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  confirmVariant?: "default" | "destructive";
  isLoading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
  children?: React.ReactNode;
}

export const PortalConfirmationDialog: React.FC<PortalConfirmationDialogProps> = ({
  isOpen,
  title,
  description,
  confirmLabel = "Confirm",
  confirmVariant = "destructive",
  isLoading = false,
  onConfirm,
  onCancel,
  children,
}) => {
  if (!isOpen) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs">
      <div className="relative w-full max-w-md rounded-2xl border bg-card p-6 shadow-xl space-y-4">
        <button
          type="button"
          onClick={onCancel}
          aria-label="Close dialog"
          className="absolute right-4 top-4 rounded-lg p-1 text-muted-foreground hover:bg-accent"
        >
          <X className="h-4 w-4" />
        </button>
        <div className="space-y-1 pr-6">
          <h3 className="text-base font-bold text-foreground">{title}</h3>
          <p className="text-xs text-muted-foreground leading-relaxed">{description}</p>
        </div>
        {children}
        <div className="flex items-center justify-end gap-2 border-t pt-4">
          <Button type="button" variant="outline" size="sm" onClick={onCancel} disabled={isLoading}>
            Cancel
          </Button>
          <Button
            type="button"
            variant={confirmVariant}
            size="sm"
            onClick={onConfirm}
            disabled={isLoading}
            className="gap-1.5"
          >
            {isLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
            {confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
};
