import { Link } from "react-router-dom";
import { AlertTriangle, CalendarPlus, Heart, MapPin, Star, Stethoscope } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { FavoriteDoctorItem } from "../types";

interface SavedDoctorCardProps {
  doctor: FavoriteDoctorItem;
  onRemove: (doctorId: string) => void;
  isRemoving?: boolean;
  className?: string;
}

function getInitials(name: string): string {
  return name
    .replace(/^Dr\.?\s+/i, "")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

export function SavedDoctorCard({
  doctor,
  onRemove,
  isRemoving = false,
  className,
}: SavedDoctorCardProps) {
  const unavailable = !doctor.is_currently_available;

  return (
    <article
      className={cn(
        "rounded-2xl border border-border bg-card p-5 shadow-sm transition-all flex flex-col justify-between gap-4",
        unavailable ? "opacity-90 border-amber-500/30 bg-muted/20" : "hover:border-primary/30 hover:shadow-md",
        className
      )}
    >
      <div className="space-y-4">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3.5 min-w-0">
            {doctor.profile_photo ? (
              <img
                src={doctor.profile_photo}
                alt={doctor.full_name}
                className="h-14 w-14 rounded-2xl object-cover border border-border shrink-0"
              />
            ) : (
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-primary/10 text-primary font-bold text-base shrink-0">
                {getInitials(doctor.full_name) || <Stethoscope className="h-6 w-6" />}
              </div>
            )}

            <div className="min-w-0">
              <h3 className="text-base font-bold text-foreground truncate">{doctor.full_name}</h3>
              <p className="text-sm font-medium text-primary truncate">{doctor.specialization}</p>
              {doctor.qualifications ? (
                <p className="text-xs text-muted-foreground truncate mt-0.5">{doctor.qualifications}</p>
              ) : null}
            </div>
          </div>

          <button
            type="button"
            onClick={() => onRemove(doctor.doctor_id)}
            disabled={isRemoving}
            aria-label={`Remove ${doctor.full_name} from saved doctors`}
            title="Remove from saved doctors"
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-rose-500/30 bg-rose-500/10 text-rose-600 hover:bg-rose-500/20 transition-colors disabled:opacity-50"
          >
            <Heart className="h-4 w-4 fill-rose-600" />
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/10 text-amber-700 dark:text-amber-300 px-2.5 py-0.5 font-semibold">
            <Star className="h-3.5 w-3.5 fill-amber-500 text-amber-500" />
            {doctor.average_rating > 0 ? doctor.average_rating.toFixed(1) : "New"} ({doctor.review_count})
          </span>
          <Badge variant="outline" className="text-[11px]">
            {doctor.years_of_experience} yrs exp
          </Badge>
          {doctor.min_consultation_fee ? (
            <Badge variant="secondary" className="text-[11px]">
              From ₹{doctor.min_consultation_fee}
            </Badge>
          ) : null}
        </div>

        {unavailable ? (
          <div className="flex items-start gap-2 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-800 dark:text-amber-300">
            <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
            <span>{doctor.availability_notice || "This doctor is currently unavailable for booking."}</span>
          </div>
        ) : doctor.practice_locations.length > 0 ? (
          <div className="space-y-1.5 text-xs text-muted-foreground">
            {doctor.practice_locations.slice(0, 2).map((loc) => (
              <div key={loc.clinic_id} className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 truncate">
                  <MapPin className="h-3.5 w-3.5 shrink-0 text-primary" />
                  <span className="truncate font-medium text-foreground">{loc.clinic_name}</span>
                  <span>({loc.city})</span>
                </span>
                <span className="font-mono text-foreground shrink-0">₹{loc.consultation_fee}</span>
              </div>
            ))}
          </div>
        ) : null}
      </div>

      <div className="flex items-center justify-between gap-2 border-t border-border/60 pt-3">
        <Link to={`/doctors/${doctor.doctor_id}`} className="flex-1">
          <Button type="button" variant="outline" size="sm" className="w-full">
            View Profile
          </Button>
        </Link>

        {unavailable ? (
          <Button type="button" size="sm" disabled className="flex-1 gap-1.5">
            <CalendarPlus className="h-3.5 w-3.5" />
            Unavailable
          </Button>
        ) : (
          <Link to={`/doctors/${doctor.doctor_id}#book`} className="flex-1">
            <Button type="button" size="sm" className="w-full gap-1.5">
              <CalendarPlus className="h-3.5 w-3.5" />
              Book Now
            </Button>
          </Link>
        )}
      </div>
    </article>
  );
}
