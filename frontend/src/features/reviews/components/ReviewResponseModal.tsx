import React, { useEffect, useState } from "react";
import { Loader2, MessageSquareReply, X, CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { useSubmitReviewResponse } from "../hooks";
import type { ReviewItem } from "../types";

interface ReviewResponseModalProps {
  isOpen: boolean;
  onClose: () => void;
  review: ReviewItem | null;
  onSuccess?: () => void;
}

export const ReviewResponseModal: React.FC<ReviewResponseModalProps> = ({
  isOpen,
  onClose,
  review,
  onSuccess,
}) => {
  const [responseText, setResponseText] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const mutation = useSubmitReviewResponse();
  const isEdit = Boolean(review?.response);

  useEffect(() => {
    if (isOpen && review) {
      setResponseText(review.response?.response_text || "");
      setErrorMsg(null);
      setSuccessMsg(null);
    }
  }, [isOpen, review]);

  if (!isOpen || !review) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);

    const trimmed = responseText.trim();
    if (trimmed.length < 5) {
      setErrorMsg("Response must be at least 5 characters long.");
      return;
    }

    try {
      await mutation.mutateAsync({
        reviewId: review.id,
        payload: { response_text: trimmed },
        isEdit,
      });
      setSuccessMsg(isEdit ? "Response updated successfully." : "Response published successfully.");
      onSuccess?.();
      setTimeout(() => {
        onClose();
      }, 800);
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { message?: string; detail?: string } } };
      setErrorMsg(
        axiosErr?.response?.data?.message ||
          axiosErr?.response?.data?.detail ||
          "Unable to save response."
      );
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs">
      <div className="relative w-full max-w-lg rounded-2xl border bg-card p-6 shadow-xl">
        <button
          type="button"
          onClick={onClose}
          aria-label="Close response modal"
          className="absolute right-4 top-4 rounded-lg p-1 text-muted-foreground hover:bg-accent hover:text-foreground"
        >
          <X className="h-4 w-4" />
        </button>

        <div className="mb-4 flex items-center gap-2 pr-6">
          <MessageSquareReply className="h-5 w-5 text-primary" />
          <div>
            <h2 className="text-lg font-bold text-foreground">
              {isEdit ? "Edit Official Response" : "Respond to Patient Review"}
            </h2>
            <p className="text-xs text-muted-foreground">
              Responding professionally to {review.author_display_name} ({review.overall_rating}★)
            </p>
          </div>
        </div>

        <div className="mb-4 rounded-xl bg-muted/40 p-3 text-xs text-muted-foreground">
          <p className="font-semibold text-foreground">{review.review_title || "Patient Feedback"}</p>
          <p className="mt-1 line-clamp-3">{review.review_text}</p>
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
            <div className="flex items-center justify-between">
              <Label htmlFor="response-text" className="text-xs font-semibold">
                Official Reply <span className="text-destructive">*</span>
              </Label>
              <span className="text-[11px] text-muted-foreground">{responseText.length}/1500</span>
            </div>
            <Textarea
              id="response-text"
              rows={4}
              maxLength={1500}
              required
              placeholder="Write a courteous, helpful response without disclosing confidential health details..."
              value={responseText}
              onChange={(e) => setResponseText(e.target.value)}
            />
          </div>

          <div className="flex items-center justify-end gap-2 border-t pt-4">
            <Button type="button" variant="outline" size="sm" onClick={onClose} disabled={mutation.isPending}>
              Cancel
            </Button>
            <Button type="submit" size="sm" disabled={mutation.isPending} className="gap-2 font-bold">
              {mutation.isPending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              <span>{isEdit ? "Update Response" : "Post Response"}</span>
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
