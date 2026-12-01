import React from "react";
import { Star } from "lucide-react";

interface StarRatingProps {
  value: number;
  onChange?: (val: number) => void;
  size?: "xs" | "sm" | "md" | "lg";
  readOnly?: boolean;
  showValue?: boolean;
  label?: string;
}

const SIZE_MAP = {
  xs: "h-3 w-3",
  sm: "h-4 w-4",
  md: "h-5 w-5",
  lg: "h-6 w-6",
};

export const StarRating: React.FC<StarRatingProps> = ({
  value,
  onChange,
  size = "sm",
  readOnly = true,
  showValue = false,
  label,
}) => {
  const iconClass = SIZE_MAP[size];
  const interactive = !readOnly && typeof onChange === "function";

  return (
    <div className="inline-flex items-center gap-1" aria-label={label || `${value} out of 5 stars`}>
      {[1, 2, 3, 4, 5].map((star) => {
        const filled = star <= Math.round(value);
        if (interactive) {
          return (
            <button
              key={star}
              type="button"
              onClick={() => onChange(star)}
              aria-label={`Rate ${star} star${star > 1 ? "s" : ""}`}
              className="rounded p-0.5 transition-transform hover:scale-110 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              <Star
                className={`${iconClass} ${
                  star <= value
                    ? "fill-amber-400 text-amber-400"
                    : "fill-transparent text-muted-foreground/40 hover:text-amber-300"
                }`}
              />
            </button>
          );
        }
        return (
          <Star
            key={star}
            className={`${iconClass} ${
              filled ? "fill-amber-400 text-amber-400" : "fill-transparent text-muted-foreground/30"
            }`}
          />
        );
      })}
      {showValue && (
        <span className="ml-1 text-xs font-bold text-foreground">
          {value > 0 ? value.toFixed(1) : "0.0"}
        </span>
      )}
    </div>
  );
};
