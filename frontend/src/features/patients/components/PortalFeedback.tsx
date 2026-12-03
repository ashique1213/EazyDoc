import React from "react";
import { AlertCircle, Loader2, X } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

interface DashboardStatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  accentClass?: string;
}

export const DashboardStatCard: React.FC<DashboardStatCardProps> = ({
  title,
  value,
  subtitle,
  icon,
  accentClass = "text-foreground",
}) => (
  <Card className="rounded-2xl border border-border/80 shadow-xs hover:border-primary/30 transition-colors">
    <CardHeader className="flex flex-row items-center justify-between pb-2">
      <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
        {title}
      </CardTitle>
      <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
        {icon}
      </div>
    </CardHeader>
    <CardContent>
      <div className={`text-2xl font-black tracking-tight ${accentClass}`}>{value}</div>
      {subtitle && <p className="text-xs text-muted-foreground mt-0.5">{subtitle}</p>}
    </CardContent>
  </Card>
);

interface EmptyStateProps {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ icon, title, description, action }) => (
  <div className="rounded-2xl border border-dashed border-border bg-card/60 p-10 text-center space-y-3">
    <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-muted text-muted-foreground">
      {icon}
    </div>
    <h3 className="text-base font-bold text-foreground">{title}</h3>
    <p className="mx-auto max-w-md text-xs text-muted-foreground leading-relaxed">{description}</p>
    {action && <div className="pt-2">{action}</div>}
  </div>
);

export const LoadingState: React.FC<{ message?: string }> = ({ message = "Loading..." }) => (
  <div className="flex flex-col items-center justify-center rounded-2xl border bg-card/50 py-14 text-muted-foreground space-y-2">
    <Loader2 className="h-6 w-6 animate-spin text-primary" />
    <span className="text-xs font-medium">{message}</span>
  </div>
);

interface ErrorStateProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = "Unable to load data",
  message = "An unexpected error occurred while fetching your records.",
  onRetry,
}) => (
  <div className="rounded-2xl border border-destructive/30 bg-destructive/5 p-8 text-center space-y-3">
    <AlertCircle className="mx-auto h-8 w-8 text-destructive" />
    <h3 className="text-sm font-bold text-destructive">{title}</h3>
    <p className="text-xs text-muted-foreground">{message}</p>
    {onRetry && (
      <Button type="button" size="sm" variant="outline" onClick={onRetry}>
        Try Again
      </Button>
    )}
  </div>
);

interface ConfirmationDialogProps {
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

export const ConfirmationDialog: React.FC<ConfirmationDialogProps> = ({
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
            {isLoading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            {confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
};

export const PortalSectionSkeleton: React.FC<{ rows?: number }> = ({ rows = 3 }) => (
  <div className="space-y-3 animate-pulse">
    {Array.from({ length: rows }).map((_, idx) => (
      <div key={idx} className="h-20 rounded-2xl border border-border/60 bg-muted/40" />
    ))}
  </div>
);

interface PortalEmptyStateProps {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
  actionLabel?: string;
  actionTo?: string;
}

export const PortalEmptyState: React.FC<PortalEmptyStateProps> = ({
  icon: Icon,
  title,
  description,
  actionLabel,
  actionTo,
}) => (
  <div className="rounded-2xl border border-dashed border-border bg-card/60 p-10 text-center space-y-3">
    <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-muted text-muted-foreground">
      <Icon className="h-5 w-5" />
    </div>
    <h3 className="text-base font-bold text-foreground">{title}</h3>
    <p className="mx-auto max-w-md text-xs text-muted-foreground leading-relaxed">{description}</p>
    {actionLabel && actionTo ? (
      <div className="pt-2">
        <a
          href={actionTo}
          className="inline-flex h-9 items-center justify-center rounded-md bg-primary px-4 text-xs font-semibold text-primary-foreground hover:bg-primary/90 transition-colors"
        >
          {actionLabel}
        </a>
      </div>
    ) : null}
  </div>
);

interface PortalInlineAlertProps {
  variant: "success" | "error";
  title?: string;
  message: string;
  actionLabel?: string;
  onAction?: () => void;
}

export const PortalInlineAlert: React.FC<PortalInlineAlertProps> = ({
  variant,
  title,
  message,
  actionLabel,
  onAction,
}) => {
  const isError = variant === "error";
  return (
    <div
      className={`rounded-xl border p-4 text-xs flex flex-wrap items-center justify-between gap-3 ${
        isError
          ? "border-destructive/30 bg-destructive/10 text-destructive"
          : "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
      }`}
    >
      <div className="space-y-0.5">
        {title ? <p className="font-bold">{title}</p> : null}
        <p>{message}</p>
      </div>
      {actionLabel && onAction ? (
        <Button type="button" size="sm" variant="outline" onClick={onAction}>
          {actionLabel}
        </Button>
      ) : null}
    </div>
  );
};
