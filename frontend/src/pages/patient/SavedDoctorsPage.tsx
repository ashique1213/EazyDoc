import { Heart, Search } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  PortalEmptyState,
  PortalInlineAlert,
  PortalSectionSkeleton,
  SavedDoctorCard,
  useFavoriteDoctors,
  useRemoveFavoriteDoctor,
} from "@/features/patients";

export function SavedDoctorsPage() {
  const { data, isLoading, isError, refetch } = useFavoriteDoctors(true);
  const removeFavorite = useRemoveFavoriteDoctor();

  const doctors = data?.results ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Saved Doctors</h1>
          <p className="text-sm text-muted-foreground">
            Quickly revisit trusted doctors you bookmarked and book follow-up appointments.
          </p>
        </div>

        <Link to="/doctors">
          <Button type="button" size="sm" className="gap-2">
            <Search className="h-4 w-4" />
            Find Doctors
          </Button>
        </Link>
      </div>

      {isLoading ? (
        <PortalSectionSkeleton rows={3} />
      ) : isError ? (
        <PortalInlineAlert
          variant="error"
          title="Unable to load saved doctors"
          message="Please check your connection and try again."
          actionLabel="Retry"
          onAction={() => void refetch()}
        />
      ) : doctors.length === 0 ? (
        <PortalEmptyState
          icon={Heart}
          title="No saved doctors yet"
          description="Tap the heart icon on any doctor profile or search card to keep your preferred specialists handy."
          actionLabel="Browse Doctors"
          actionTo="/doctors"
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {doctors.map((doctor) => (
            <SavedDoctorCard
              key={doctor.id}
              doctor={doctor}
              onRemove={(doctorId) => removeFavorite.mutate(doctorId)}
              isRemoving={removeFavorite.isPending && removeFavorite.variables === doctor.doctor_id}
            />
          ))}
        </div>
      )}
    </div>
  );
}
