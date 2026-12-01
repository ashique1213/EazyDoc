import React, { useEffect, useState } from "react";
import { Flag, Loader2, X, CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { useReportReview } from "../hooks";
import type { ReviewItem, ReviewReportReason } from "../types";

interface ReportReviewModalProps {
  isOpen: boolean;
  onClose: () => void;
  review: ReviewItem | null;
}

const REPORT_REASONS: Array<{ value: ReviewReportReason; label: string }> = [
  { value: "SPAM", label: "Spam or promotional content" },
  { value: "ABUSIVE_LANGUAGE", label: "Abusive or offensive language" },
  { value: "FAKE_REVIEW", label: "Suspected fake or misleading review" },
  { value: "PERSONAL_INFO", label: "Exposes personal or private medical info" },
  { value: "IRRELEVANT", label: "Irrelevant to medical consultation" },
  { value: "OTHER", label: "Other policy violation" },
];

export const ReportReviewModal: React.FC<ReportReviewModalProps> = ({
  isOpen,
  onClose,
  review,
}) => {
  const [reason, setReason] = useState<ReviewReportReason>("SPAM");
  const [description, setDescription] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const reportMutation = useReportReview();

  useEffect(() => {
    if (isOpen) {
      setReason("SPAM");
      setDescription("");
      setErrorMsg(null);
      setSuccessMsg(null);
    }
  }, [isOpen]);

  if (!isOpen || !review) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);

    try {
      await reportMutation.mutateAsync({
        reviewId: review.id,
        payload: {
          reason,
          description: description.trim(),
        },
      });
      setSuccessMsg("Report submitted to platform moderators for review.");
      setTimeout(() => {
        onClose();
      }, 1000);
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { message?: string; detail?: string } } };
      setErrorMsg(
        axiosErr?.response?.data?.message ||
          axiosErr?.response?.data?.detail ||
          "Could not submit report."
      );
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs">
      <div className="relative w-full max-w-md rounded-2xl border bg-card p-6 shadow-xl">
        <button
          type="button"
          onClick={onClose}
          aria-label="Close report modal"
          className="absolute right-4 top-4 rounded-lg p-1 text-muted-foreground hover:bg-accent hover:text-foreground"
        >
          <X className="h-4 w-4" />
        </button>

        <div className="mb-4 flex items-center gap-2 pr-6">
          <Flag className="h-5 w-5 text-destructive" />
          <div>
            <h2 className="text-lg font-bold text-foreground">Report Review</h2>
            <p className="text-xs text-muted-foreground">
              Flag content that violates platform review guidelines for admin moderation.
            </p>
          </div>
        </div>

        {errorMsg && (
          <Alert variant="destructive" className="mb-3">
            <AlertDescription className="text-xs">{errorMsg}</AlertDescription>
          </Alert>
        )}

        {successMsg && (
          <Alert className="mb-3 border-emerald-500/30 bg-emerald-500/10 text-emerald-700">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <AlertDescription className="text-xs font-medium">{successMsg}</AlertDescription>
          </Alert>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="report-reason" className="text-xs font-semibold">
              Reason <span className="text-destructive">*</span>
            </Label>
            <select
              id="report-reason"
              value={reason}
              onChange={(e) => setReason(e.target.value as ReviewReportReason)}
              className="w-full rounded-lg border border-input bg-background px-3 py-2 text-xs text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              {REPORT_REASONS.map((r) => (
                <option key={r.value} value={r.value}>
                  {r.label}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="report-desc" className="text-xs font-semibold">
              Additional Context (optional)
            </Label>
            <Textarea
              id="report-desc"
              rows={3}
              maxLength={1000}
              placeholder="Provide any relevant details for moderators..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>

          <div className="flex items-center justify-end gap-2 border-t pt-4">
            <Button type="button" variant="outline" size="sm" onClick={onClose} disabled={reportMutation.isPending}>
              Cancel
            </Button>
            <Button type="submit" variant="destructive" size="sm" disabled={reportMutation.isPending} className="gap-2">
              {reportMutation.isPending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              <span>Submit Report</span>
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
