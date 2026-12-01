import React from "react";
import {
  BadgeCheck,
  Building2,
  Calendar,
  Edit3,
  Flag,
  MessageSquareReply,
  Stethoscope,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { StarRating } from "./StarRating";
import type { ReviewItem } from "../types";

interface ReviewCardProps {
  review: ReviewItem;
  showContext?: boolean;
  showStatusBadge?: boolean;
  canEdit?: boolean;
  canReport?: boolean;
  canRespond?: boolean;
  onEdit?: (review: ReviewItem) => void;
  onReport?: (review: ReviewItem) => void;
  onRespond?: (review: ReviewItem) => void;
}

function getStatusBadge(status?: string) {
  switch (status) {
    case "PUBLISHED":
      return <Badge className="bg-emerald-500/15 text-emerald-700 border-emerald-500/30 text-[10px]">Published</Badge>;
    case "FLAGGED":
      return <Badge className="bg-amber-500/15 text-amber-700 border-amber-500/30 text-[10px]">Flagged</Badge>;
    case "HIDDEN":
      return <Badge className="bg-slate-500/15 text-slate-700 border-slate-500/30 text-[10px]">Hidden</Badge>;
    case "REMOVED":
      return <Badge className="bg-destructive/15 text-destructive border-destructive/30 text-[10px]">Removed</Badge>;
    default:
      return null;
  }
}

export const ReviewCard: React.FC<ReviewCardProps> = ({
  review,
  showContext = true,
  showStatusBadge = false,
  canEdit = false,
  canReport = false,
  canRespond = false,
  onEdit,
  onReport,
  onRespond,
}) => {
  const createdStr = new Date(review.created_at).toLocaleDateString("en-IN", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });

  const apptDateStr = review.appointment_date
    ? new Date(review.appointment_date).toLocaleDateString("en-IN", {
        year: "numeric",
        month: "short",
        day: "numeric",
      })
    : null;

  return (
    <Card className="rounded-2xl border-border/80 shadow-xs">
      <CardContent className="p-5 space-y-3">
        {/* Header Row */}
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-sm font-bold text-foreground">{review.author_display_name}</span>
              {review.is_verified_booking && (
                <Badge
                  variant="outline"
                  className="gap-1 border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 text-[10px] py-0"
                >
                  <BadgeCheck className="h-3 w-3" />
                  Verified Visit
                </Badge>
              )}
              {showStatusBadge && getStatusBadge(review.status)}
            </div>

            {showContext && (
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
                <span className="inline-flex items-center gap-1">
                  <Stethoscope className="h-3 w-3 text-primary" />
                  Dr. {review.doctor_name}
                </span>
                <span className="inline-flex items-center gap-1">
                  <Building2 className="h-3 w-3 text-primary" />
                  {review.branch_name}
                  {review.organization_name ? ` (${review.organization_name})` : ""}
                </span>
                {apptDateStr && (
                  <span className="inline-flex items-center gap-1">
                    <Calendar className="h-3 w-3" />
                    Visited {apptDateStr}
                  </span>
                )}
              </div>
            )}
          </div>

          <div className="flex flex-col sm:items-end gap-1">
            <StarRating value={review.overall_rating} size="sm" readOnly showValue />
            <span className="text-[11px] text-muted-foreground">{createdStr}</span>
          </div>
        </div>

        {/* Dimension Chips */}
        {(review.communication_rating || review.punctuality_rating || review.service_rating) && (
          <div className="flex flex-wrap gap-2 text-[11px]">
            {review.communication_rating && (
              <span className="rounded-md bg-muted px-2 py-0.5 text-muted-foreground">
                Communication: <strong className="text-foreground">{review.communication_rating}/5</strong>
              </span>
            )}
            {review.punctuality_rating && (
              <span className="rounded-md bg-muted px-2 py-0.5 text-muted-foreground">
                Punctuality: <strong className="text-foreground">{review.punctuality_rating}/5</strong>
              </span>
            )}
            {review.service_rating && (
              <span className="rounded-md bg-muted px-2 py-0.5 text-muted-foreground">
                Service: <strong className="text-foreground">{review.service_rating}/5</strong>
              </span>
            )}
          </div>
        )}

        {/* Title & Body (rendered strictly as safe text, never HTML) */}
        <div className="space-y-1">
          {review.review_title && (
            <h4 className="text-sm font-semibold text-foreground">{review.review_title}</h4>
          )}
          <p className="whitespace-pre-line text-sm leading-relaxed text-foreground/90">
            {review.review_text}
          </p>
        </div>

        {/* Moderation reason if visible to author */}
        {review.moderation_reason && (
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-800 dark:text-amber-300">
            <strong>Moderation Notice:</strong> {review.moderation_reason}
          </div>
        )}

        {/* Official Doctor or Clinic Response */}
        {review.response && (
          <div className="rounded-xl border border-primary/20 bg-primary/5 p-3.5 space-y-1">
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="flex items-center gap-1.5 font-bold text-primary">
                <MessageSquareReply className="h-3.5 w-3.5" />
                Response from {review.response.responder_display_name}
              </span>
              <span className="text-[11px] text-muted-foreground">
                {new Date(review.response.updated_at).toLocaleDateString("en-IN", {
                  year: "numeric",
                  month: "short",
                  day: "numeric",
                })}
              </span>
            </div>
            <p className="whitespace-pre-line text-xs leading-relaxed text-foreground/90">
              {review.response.response_text}
            </p>
          </div>
        )}

        {/* Action Row */}
        {(canEdit || canReport || canRespond) && (
          <div className="flex flex-wrap items-center justify-end gap-2 border-t border-border/50 pt-3">
            {canEdit && review.is_editable && onEdit && (
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => onEdit(review)}
                className="h-7 gap-1 text-xs"
              >
                <Edit3 className="h-3 w-3" />
                Edit Review
              </Button>
            )}
            {canRespond && onRespond && review.status !== "REMOVED" && (
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => onRespond(review)}
                className="h-7 gap-1 text-xs border-primary/30 text-primary hover:bg-primary/10"
              >
                <MessageSquareReply className="h-3 w-3" />
                {review.response ? "Edit Response" : "Respond"}
              </Button>
            )}
            {canReport && onReport && (
              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={() => onReport(review)}
                className="h-7 gap-1 text-xs text-muted-foreground hover:text-destructive"
              >
                <Flag className="h-3 w-3" />
                Report
              </Button>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
};
