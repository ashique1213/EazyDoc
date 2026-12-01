import React, { useEffect, useState } from "react";
import { ShieldAlert, Loader2, X, CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { StarRating } from "./StarRating";
import { useCreateReview, useUpdateReview } from "../hooks";
import type { ReviewItem } from "../types";

interface ReviewFormModalProps {
  isOpen: boolean;
  onClose: () => void;
  appointmentId?: string;
  doctorName?: string;
  clinicName?: string;
  existingReview?: ReviewItem | null;
  onSuccess?: (review: ReviewItem) => void;
}

function extractApiError(err: unknown): string {
  const axiosErr = err as {
    response?: {
      data?: {
        message?: string;
        detail?: string;
        errors?: Record<string, string[] | string>;
      };
    };
  };
  const data = axiosErr?.response?.data;
  if (data?.errors) {
    const firstKey = Object.keys(data.errors)[0];
    if (firstKey) {
      const val = data.errors[firstKey];
      return Array.isArray(val) ? val[0] : String(val);
    }
  }
  return data?.message || data?.detail || "Unable to save your review. Please try again.";
}

export const ReviewFormModal: React.FC<ReviewFormModalProps> = ({
  isOpen,
  onClose,
  appointmentId,
  doctorName,
  clinicName,
  existingReview,
  onSuccess,
}) => {
  const isEditMode = Boolean(existingReview);

  const [overallRating, setOverallRating] = useState<number>(5);
  const [communicationRating, setCommunicationRating] = useState<number>(0);
  const [punctualityRating, setPunctualityRating] = useState<number>(0);
  const [serviceRating, setServiceRating] = useState<number>(0);
  const [reviewTitle, setReviewTitle] = useState<string>("");
  const [reviewText, setReviewText] = useState<string>("");
  const [isAnonymous, setIsAnonymous] = useState<boolean>(false);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const createMutation = useCreateReview();
  const updateMutation = useUpdateReview();

  useEffect(() => {
    if (isOpen) {
      setValidationError(null);
      setSuccessMsg(null);
      if (existingReview) {
        setOverallRating(existingReview.overall_rating);
        setCommunicationRating(existingReview.communication_rating ?? 0);
        setPunctualityRating(existingReview.punctuality_rating ?? 0);
        setServiceRating(existingReview.service_rating ?? 0);
        setReviewTitle(existingReview.review_title || "");
        setReviewText(existingReview.review_text || "");
        setIsAnonymous(existingReview.is_anonymous);
      } else {
        setOverallRating(5);
        setCommunicationRating(0);
        setPunctualityRating(0);
        setServiceRating(0);
        setReviewTitle("");
        setReviewText("");
        setIsAnonymous(false);
      }
    }
  }, [isOpen, existingReview]);

  if (!isOpen) return null;

  const isSubmitting = createMutation.isPending || updateMutation.isPending;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setValidationError(null);

    if (overallRating < 1 || overallRating > 5) {
      setValidationError("Please select an overall star rating between 1 and 5.");
      return;
    }

    const trimmedText = reviewText.trim();
    if (trimmedText.length < 10) {
      setValidationError("Please write at least 10 characters describing your visit experience.");
      return;
    }

    try {
      let saved: ReviewItem;
      if (isEditMode && existingReview) {
        saved = await updateMutation.mutateAsync({
          reviewId: existingReview.id,
          payload: {
            overall_rating: overallRating,
            communication_rating: communicationRating > 0 ? communicationRating : null,
            punctuality_rating: punctualityRating > 0 ? punctualityRating : null,
            service_rating: serviceRating > 0 ? serviceRating : null,
            review_title: reviewTitle.trim(),
            review_text: trimmedText,
            is_anonymous: isAnonymous,
          },
        });
        setSuccessMsg("Your review has been updated successfully.");
      } else {
        if (!appointmentId) {
          setValidationError("Appointment reference is missing.");
          return;
        }
        saved = await createMutation.mutateAsync({
          appointment_id: appointmentId,
          overall_rating: overallRating,
          communication_rating: communicationRating > 0 ? communicationRating : null,
          punctuality_rating: punctualityRating > 0 ? punctualityRating : null,
          service_rating: serviceRating > 0 ? serviceRating : null,
          review_title: reviewTitle.trim(),
          review_text: trimmedText,
          is_anonymous: isAnonymous,
        });
        setSuccessMsg("Thank you! Your verified review is now published.");
      }

      onSuccess?.(saved);
      setTimeout(() => {
        onClose();
      }, 900);
    } catch (err: unknown) {
      setValidationError(extractApiError(err));
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs">
      <div className="relative max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl border bg-card p-6 shadow-xl">
        <button
          type="button"
          onClick={onClose}
          aria-label="Close review modal"
          className="absolute right-4 top-4 rounded-lg p-1 text-muted-foreground hover:bg-accent hover:text-foreground"
        >
          <X className="h-4 w-4" />
        </button>

        <div className="mb-4 space-y-1 pr-6">
          <h2 className="text-lg font-bold text-foreground">
            {isEditMode ? "Edit Your Review" : "Rate Your Visit"}
          </h2>
          {(doctorName || existingReview) && (
            <p className="text-xs text-muted-foreground">
              Dr. {existingReview?.doctor_name || doctorName} at{" "}
              {existingReview?.branch_name || clinicName}
            </p>
          )}
        </div>

        <Alert className="mb-4 border-amber-500/30 bg-amber-500/10 text-amber-800 dark:text-amber-300">
          <ShieldAlert className="h-4 w-4 text-amber-600" />
          <AlertDescription className="text-xs">
            Reviews are public feedback. Please do <strong>not</strong> include sensitive personal
            details, phone numbers, or private medical/prescription information.
          </AlertDescription>
        </Alert>

        {validationError && (
          <Alert variant="destructive" className="mb-4">
            <AlertDescription className="text-xs">{validationError}</AlertDescription>
          </Alert>
        )}

        {successMsg && (
          <Alert className="mb-4 border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <AlertDescription className="text-xs font-medium">{successMsg}</AlertDescription>
          </Alert>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Overall Rating */}
          <div className="rounded-xl border border-border/70 bg-muted/20 p-3.5">
            <Label className="text-xs font-semibold text-foreground">
              Overall Experience <span className="text-destructive">*</span>
            </Label>
            <div className="mt-2 flex items-center gap-3">
              <StarRating
                value={overallRating}
                onChange={setOverallRating}
                size="lg"
                readOnly={false}
              />
              <span className="text-xs font-semibold text-muted-foreground">
                {overallRating} / 5
              </span>
            </div>
          </div>

          {/* Optional Sub-Ratings */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-border/60 p-2.5">
              <Label className="text-[11px] text-muted-foreground">Communication (optional)</Label>
              <div className="mt-1.5">
                <StarRating
                  value={communicationRating}
                  onChange={setCommunicationRating}
                  size="sm"
                  readOnly={false}
                />
              </div>
            </div>
            <div className="rounded-xl border border-border/60 p-2.5">
              <Label className="text-[11px] text-muted-foreground">Punctuality (optional)</Label>
              <div className="mt-1.5">
                <StarRating
                  value={punctualityRating}
                  onChange={setPunctualityRating}
                  size="sm"
                  readOnly={false}
                />
              </div>
            </div>
            <div className="rounded-xl border border-border/60 p-2.5">
              <Label className="text-[11px] text-muted-foreground">Clinic Service (optional)</Label>
              <div className="mt-1.5">
                <StarRating
                  value={serviceRating}
                  onChange={setServiceRating}
                  size="sm"
                  readOnly={false}
                />
              </div>
            </div>
          </div>

          {/* Review Title */}
          <div className="space-y-1.5">
            <Label htmlFor="review-title" className="text-xs font-semibold">
              Review Headline (optional)
            </Label>
            <Input
              id="review-title"
              maxLength={150}
              placeholder="e.g., Thorough diagnosis and friendly staff"
              value={reviewTitle}
              onChange={(e) => setReviewTitle(e.target.value)}
            />
          </div>

          {/* Review Description */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <Label htmlFor="review-text" className="text-xs font-semibold">
                Your Experience <span className="text-destructive">*</span>
              </Label>
              <span className="text-[11px] text-muted-foreground">{reviewText.length}/2000</span>
            </div>
            <Textarea
              id="review-text"
              rows={4}
              maxLength={2000}
              required
              placeholder="Share details about consultation clarity, wait times, and clinic environment..."
              value={reviewText}
              onChange={(e) => setReviewText(e.target.value)}
            />
          </div>

          {/* Anonymous Checkbox */}
          <label className="flex items-center gap-2 text-xs text-muted-foreground cursor-pointer select-none">
            <input
              type="checkbox"
              checked={isAnonymous}
              onChange={(e) => setIsAnonymous(e.target.checked)}
              className="rounded border-input text-primary focus:ring-primary"
            />
            <span>Display my name anonymously as &ldquo;Verified Patient&rdquo;</span>
          </label>

          <div className="flex items-center justify-end gap-2 border-t pt-4">
            <Button type="button" variant="outline" size="sm" onClick={onClose} disabled={isSubmitting}>
              Cancel
            </Button>
            <Button type="submit" size="sm" disabled={isSubmitting} className="gap-2 font-bold">
              {isSubmitting && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              <span>{isEditMode ? "Save Changes" : "Publish Review"}</span>
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
