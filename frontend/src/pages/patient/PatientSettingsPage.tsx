import { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  KeyRound,
  Loader2,
  Shield,
  ShieldAlert,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuthStore } from "@/features/auth/auth-store";
import {
  NotificationPreferences,
  patientsApi,
  PortalInlineAlert,
  PortalSectionSkeleton,
  useChangePatientPassword,
  usePatientSettings,
  useSubmitAccountDeletion,
  useUpdatePatientSettings,
  type ReviewDisplayPreference,
} from "@/features/patients";

function extractErrorMessage(err: unknown, fallback: string): string {
  const errObj = err as { response?: { data?: Record<string, unknown> }; message?: string };
  const data = errObj.response?.data;
  if (data) {
    if (typeof data.detail === "string") return data.detail;
    const key = Object.keys(data)[0];
    const val = key ? data[key] : undefined;
    if (Array.isArray(val) && typeof val[0] === "string") return val[0];
    if (typeof val === "string") return val;
  }
  return errObj.message || fallback;
}

export function PatientSettingsPage() {
  const navigate = useNavigate();
  const clearAuth = useAuthStore((s) => s.clearAuth);

  const { data: settings, isLoading, isError, refetch } = usePatientSettings();
  const updateSettings = useUpdatePatientSettings();
  const changePassword = useChangePatientPassword();
  const submitDeletion = useSubmitAccountDeletion();

  const [prefFeedback, setPrefFeedback] = useState<string | null>(null);
  const [prefError, setPrefError] = useState<string | null>(null);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmNewPassword, setConfirmNewPassword] = useState("");
  const [pwFeedback, setPwFeedback] = useState<string | null>(null);
  const [pwError, setPwError] = useState<string | null>(null);

  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteReason, setDeleteReason] = useState("");
  const [confirmDeletion, setConfirmDeletion] = useState(false);
  const [deactivateNow, setDeactivateNow] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deleteSuccess, setDeleteSuccess] = useState<string | null>(null);

  const handleToggleSettings = (payload: Parameters<typeof updateSettings.mutate>[0]) => {
    setPrefFeedback(null);
    setPrefError(null);
    updateSettings.mutate(payload, {
      onSuccess: () => setPrefFeedback("Settings updated."),
      onError: (err) => setPrefError(extractErrorMessage(err, "Failed to update settings.")),
    });
  };

  const handlePasswordSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPwFeedback(null);
    setPwError(null);
    if (newPassword !== confirmNewPassword) {
      setPwError("New password and confirmation do not match.");
      return;
    }
    changePassword.mutate(
      { current_password: currentPassword, new_password: newPassword },
      {
        onSuccess: (res) => {
          setCurrentPassword("");
          setNewPassword("");
          setConfirmNewPassword("");
          setPwFeedback(res.message || "Password updated.");
        },
        onError: (err) => {
          setPwError(extractErrorMessage(err, "Failed to update password."));
        },
      }
    );
  };

  const handleExportData = async () => {
    setExportError(null);
    setExporting(true);
    try {
      await patientsApi.downloadAccountDataExport();
    } catch (err) {
      setExportError(extractErrorMessage(err, "Failed to export account data."));
    } finally {
      setExporting(false);
    }
  };

  const handleDeletionSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setDeleteError(null);
    setDeleteSuccess(null);
    if (!confirmDeletion) {
      setDeleteError("Please confirm that you understand the retention and deactivation policy.");
      return;
    }
    submitDeletion.mutate(
      {
        password: deletePassword,
        reason: deleteReason.trim(),
        confirm_deletion: confirmDeletion,
        deactivate_immediately: deactivateNow,
      },
      {
        onSuccess: (res) => {
          setDeleteDialogOpen(false);
          setDeletePassword("");
          setDeleteReason("");
          if (deactivateNow) {
            clearAuth();
            navigate("/login", { replace: true });
            return;
          }
          setDeleteSuccess(res.message);
        },
        onError: (err) => {
          setDeleteError(extractErrorMessage(err, "Failed to submit account deletion request."));
        },
      }
    );
  };

  if (isLoading) {
    return <PortalSectionSkeleton rows={5} />;
  }

  if (isError || !settings) {
    return (
      <PortalInlineAlert
        variant="error"
        title="Unable to load settings"
        message="Please refresh or retry to manage your patient settings."
        actionLabel="Retry"
        onAction={() => void refetch()}
      />
    );
  }

  return (
    <div className="space-y-8 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Settings & Privacy</h1>
        <p className="text-sm text-muted-foreground">
          Control notifications, review display anonymity, password security, and personal data exports.
        </p>
      </div>

      {/* Verification Status */}
      <section className="rounded-2xl border border-border bg-card p-6 space-y-3">
        <h2 className="text-base font-bold text-foreground">Account Verification</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
          <div className="rounded-xl border border-border/70 bg-muted/20 p-4 flex items-center justify-between gap-2">
            <div>
              <p className="text-xs text-muted-foreground">Primary Email</p>
              <p className="font-medium text-foreground">{settings.account.email}</p>
            </div>
            {settings.account.is_email_verified ? (
              <Badge className="bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30 gap-1">
                <CheckCircle2 className="h-3 w-3" /> Verified
              </Badge>
            ) : (
              <Badge variant="outline" className="text-amber-700 dark:text-amber-300 border-amber-500/40 gap-1">
                <ShieldAlert className="h-3 w-3" /> Unverified
              </Badge>
            )}
          </div>

          <div className="rounded-xl border border-border/70 bg-muted/20 p-4 flex items-center justify-between gap-2">
            <div>
              <p className="text-xs text-muted-foreground">Phone Number</p>
              <p className="font-medium text-foreground">{settings.account.phone || "Not added"}</p>
            </div>
            {settings.account.phone ? (
              settings.account.phone_verified ? (
                <Badge className="bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30 gap-1">
                  <CheckCircle2 className="h-3 w-3" /> Verified
                </Badge>
              ) : (
                <Badge variant="outline">Pending</Badge>
              )
            ) : (
              <Badge variant="outline">Optional</Badge>
            )}
          </div>
        </div>
      </section>

      {/* Notification Preferences & Review Privacy */}
      <section className="rounded-2xl border border-border bg-card p-6 space-y-5">
        <div className="space-y-1">
          <h2 className="text-base font-bold text-foreground">Notifications & Review Privacy</h2>
          <p className="text-xs text-muted-foreground">
            Manage how EazyDoc notifies you and how your name appears on public doctor reviews.
          </p>
        </div>

        {prefFeedback ? <PortalInlineAlert variant="success" message={prefFeedback} /> : null}
        {prefError ? <PortalInlineAlert variant="error" message={prefError} /> : null}

        <NotificationPreferences
          settings={settings.notifications}
          onToggle={handleToggleSettings}
          disabled={updateSettings.isPending}
        />

        <div className="border-t border-border/60 pt-5 space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
            <Shield className="h-4 w-4 text-primary" />
            <span>Review Display Privacy</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-center rounded-xl border border-border/70 bg-background/60 p-4">
            <div>
              <Label htmlFor="review-display-pref" className="text-sm font-semibold">
                Public Reviewer Display Format
              </Label>
              <p className="text-xs text-muted-foreground mt-0.5">
                Applied when reviews are shown publicly unless anonymous mode is enabled.
              </p>
            </div>

            <select
              id="review-display-pref"
              value={settings.privacy.review_display_preference}
              disabled={updateSettings.isPending}
              onChange={(e) =>
                handleToggleSettings({
                  review_display_preference: e.target.value as ReviewDisplayPreference,
                })
              }
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            >
              <option value="FIRST_LAST_INITIAL">First Name + Last Initial (e.g. Ayesha K.)</option>
              <option value="FIRST_NAME">First Name Only (e.g. Ayesha)</option>
              <option value="ANONYMOUS">Always Verified Patient</option>
            </select>
          </div>
        </div>
      </section>

      {/* Password Change */}
      <section className="rounded-2xl border border-border bg-card p-6 space-y-4">
        <div className="flex items-center gap-2">
          <KeyRound className="h-4 w-4 text-primary" />
          <h2 className="text-base font-bold text-foreground">Change Password</h2>
        </div>

        {pwFeedback ? <PortalInlineAlert variant="success" message={pwFeedback} /> : null}
        {pwError ? <PortalInlineAlert variant="error" message={pwError} /> : null}

        <form onSubmit={handlePasswordSubmit} className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div className="space-y-1.5">
            <Label htmlFor="current-password">Current Password</Label>
            <Input
              id="current-password"
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="new-password">New Password</Label>
            <Input
              id="new-password"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="confirm-new-password">Confirm New Password</Label>
            <Input
              id="confirm-new-password"
              type="password"
              value={confirmNewPassword}
              onChange={(e) => setConfirmNewPassword(e.target.value)}
              required
            />
          </div>
          <div className="md:col-span-3 flex justify-end">
            <Button type="submit" disabled={changePassword.isPending} className="gap-2">
              {changePassword.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              Update Password
            </Button>
          </div>
        </form>
      </section>

      {/* Data Export & Account Deletion */}
      <section className="rounded-2xl border border-border bg-card p-6 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border/60 pb-5">
          <div className="space-y-1">
            <h2 className="text-base font-bold text-foreground">Export My Data</h2>
            <p className="text-xs text-muted-foreground">
              Download a JSON archive of your patient profile, appointment history, payment summaries, favorites, and reviews.
            </p>
          </div>
          <Button type="button" variant="outline" onClick={handleExportData} disabled={exporting} className="gap-2 shrink-0">
            {exporting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
            Download JSON Export
          </Button>
        </div>

        {exportError ? <PortalInlineAlert variant="error" message={exportError} /> : null}
        {deleteSuccess ? <PortalInlineAlert variant="success" message={deleteSuccess} /> : null}

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-destructive" />
              <h2 className="text-base font-bold text-foreground">Account Deletion Request</h2>
            </div>
            <p className="text-xs text-muted-foreground max-w-2xl">
              You can request account closure or immediate deactivation. Medical appointment history, payment ledgers, and compliance audit records are preserved as required by law.
            </p>
            {settings.deletion_request ? (
              <p className="text-xs font-medium text-amber-700 dark:text-amber-300 pt-1">
                Active request status: {settings.deletion_request.status} (requested{" "}
                {new Date(settings.deletion_request.requested_at).toLocaleDateString()})
              </p>
            ) : null}
          </div>

          <Button
            type="button"
            variant="destructive"
            size="sm"
            onClick={() => setDeleteDialogOpen(true)}
            disabled={settings.deletion_request?.status === "PENDING"}
          >
            {settings.deletion_request?.status === "PENDING" ? "Deletion Pending" : "Request Deletion"}
          </Button>
        </div>

        {deleteDialogOpen ? (
          <form
            onSubmit={handleDeletionSubmit}
            className="rounded-xl border border-destructive/30 bg-destructive/5 p-5 space-y-4"
          >
            <h3 className="text-sm font-bold text-destructive">Confirm Account Deletion Request</h3>
            {deleteError ? <PortalInlineAlert variant="error" message={deleteError} /> : null}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="delete-password">Current Password</Label>
                <Input
                  id="delete-password"
                  type="password"
                  value={deletePassword}
                  onChange={(e) => setDeletePassword(e.target.value)}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="delete-reason">Reason (Optional)</Label>
                <Input
                  id="delete-reason"
                  value={deleteReason}
                  onChange={(e) => setDeleteReason(e.target.value)}
                  placeholder="Optional feedback"
                />
              </div>
            </div>

            <label className="flex items-start gap-2.5 text-xs text-foreground cursor-pointer">
              <input
                type="checkbox"
                checked={confirmDeletion}
                onChange={(e) => setConfirmDeletion(e.target.checked)}
                className="mt-0.5"
              />
              <span>
                I understand that financial, invoice, and medical appointment audit records are retained securely for regulatory compliance.
              </span>
            </label>

            <label className="flex items-start gap-2.5 text-xs text-foreground cursor-pointer">
              <input
                type="checkbox"
                checked={deactivateNow}
                onChange={(e) => setDeactivateNow(e.target.checked)}
                className="mt-0.5"
              />
              <span>Deactivate my login access immediately after submitting this request.</span>
            </label>

            <div className="flex justify-end gap-2">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => setDeleteDialogOpen(false)}
                disabled={submitDeletion.isPending}
              >
                Cancel
              </Button>
              <Button type="submit" variant="destructive" size="sm" disabled={submitDeletion.isPending}>
                {submitDeletion.isPending ? "Submitting..." : "Confirm Request"}
              </Button>
            </div>
          </form>
        ) : null}
      </section>
    </div>
  );
}
