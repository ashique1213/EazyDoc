import React from "react";
import { Star, MessageSquareText, Clock, HeartHandshake } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { StarRating } from "./StarRating";
import type { RatingSummary } from "../types";

interface RatingSummaryCardProps {
  summary: RatingSummary | undefined;
  title?: string;
  subtitle?: string;
  selectedStar?: number | null;
  onSelectStar?: (star: number | null) => void;
  isLoading?: boolean;
}

export const RatingSummaryCard: React.FC<RatingSummaryCardProps> = ({
  summary,
  title,
  subtitle,
  selectedStar,
  onSelectStar,
  isLoading = false,
}) => {
  if (isLoading) {
    return (
      <Card className="rounded-2xl border-border/80">
        <CardContent className="p-6">
          <div className="h-32 animate-pulse rounded-xl bg-muted" />
        </CardContent>
      </Card>
    );
  }

  const avg = summary?.average_rating ?? 0;
  const total = summary?.total_reviews ?? 0;
  const distribution = summary?.rating_distribution ?? [
    { stars: 5, count: 0, percentage: 0 },
    { stars: 4, count: 0, percentage: 0 },
    { stars: 3, count: 0, percentage: 0 },
    { stars: 2, count: 0, percentage: 0 },
    { stars: 1, count: 0, percentage: 0 },
  ];
  const dims = summary?.dimension_averages;

  return (
    <Card className="rounded-2xl border-border/80 shadow-sm">
      <CardContent className="p-6">
        {(title || subtitle) && (
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-border/60 pb-3">
            <div>
              {title && <h3 className="text-base font-bold text-foreground">{title}</h3>}
              {subtitle && <p className="text-xs text-muted-foreground">{subtitle}</p>}
            </div>
            {summary?.scope && (
              <Badge variant="outline" className="text-[10px] font-semibold">
                {summary.scope === "BRANCH"
                  ? "Branch Rating"
                  : summary.scope === "ORGANIZATION"
                  ? "Organization-Wide Rating"
                  : "Doctor Rating"}
              </Badge>
            )}
          </div>
        )}

        <div className="grid gap-6 md:grid-cols-12 items-center">
          {/* Overall Score */}
          <div className="md:col-span-4 flex flex-col items-center justify-center rounded-2xl bg-muted/30 p-5 text-center">
            <div className="text-4xl font-black tracking-tight text-foreground">
              {total > 0 ? avg.toFixed(1) : "—"}
            </div>
            <div className="mt-2">
              <StarRating value={avg} size="md" readOnly />
            </div>
            <p className="mt-2 text-xs font-medium text-muted-foreground">
              {total === 0
                ? "No verified reviews yet"
                : `Based on ${total} verified review${total === 1 ? "" : "s"}`}
            </p>
          </div>

          {/* 5..1 Star Distribution Bars */}
          <div className="md:col-span-8 space-y-2">
            {distribution.map((row) => {
              const isSelected = selectedStar === row.stars;
              return (
                <button
                  key={row.stars}
                  type="button"
                  disabled={!onSelectStar}
                  onClick={() => {
                    if (!onSelectStar) return;
                    onSelectStar(isSelected ? null : row.stars);
                  }}
                  className={`flex w-full items-center gap-3 rounded-lg px-2 py-1 text-xs transition ${
                    onSelectStar ? "hover:bg-accent cursor-pointer" : "cursor-default"
                  } ${isSelected ? "bg-primary/10 ring-1 ring-primary/40" : ""}`}
                >
                  <span className="flex w-10 items-center justify-end gap-1 font-semibold text-foreground">
                    {row.stars}
                    <Star className="h-3 w-3 fill-amber-400 text-amber-400" />
                  </span>
                  <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full rounded-full bg-amber-400 transition-all duration-300"
                      style={{ width: `${row.percentage}%` }}
                    />
                  </div>
                  <span className="w-16 text-right text-muted-foreground tabular-nums">
                    {row.count} ({row.percentage.toFixed(0)}%)
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Optional Dimension Sub-Scores */}
        {dims &&
          (dims.communication !== null || dims.punctuality !== null || dims.service !== null) && (
            <div className="mt-5 grid grid-cols-1 gap-3 border-t border-border/60 pt-4 sm:grid-cols-3">
              {dims.communication !== null && (
                <div className="flex items-center justify-between rounded-xl bg-muted/25 px-3.5 py-2.5 text-xs">
                  <span className="flex items-center gap-1.5 text-muted-foreground">
                    <MessageSquareText className="h-3.5 w-3.5 text-primary" /> Communication
                  </span>
                  <span className="font-bold text-foreground">{dims.communication.toFixed(1)} / 5</span>
                </div>
              )}
              {dims.punctuality !== null && (
                <div className="flex items-center justify-between rounded-xl bg-muted/25 px-3.5 py-2.5 text-xs">
                  <span className="flex items-center gap-1.5 text-muted-foreground">
                    <Clock className="h-3.5 w-3.5 text-primary" /> Punctuality
                  </span>
                  <span className="font-bold text-foreground">{dims.punctuality.toFixed(1)} / 5</span>
                </div>
              )}
              {dims.service !== null && (
                <div className="flex items-center justify-between rounded-xl bg-muted/25 px-3.5 py-2.5 text-xs">
                  <span className="flex items-center gap-1.5 text-muted-foreground">
                    <HeartHandshake className="h-3.5 w-3.5 text-primary" /> Clinic Service
                  </span>
                  <span className="font-bold text-foreground">{dims.service.toFixed(1)} / 5</span>
                </div>
              )}
            </div>
          )}
      </CardContent>
    </Card>
  );
};
