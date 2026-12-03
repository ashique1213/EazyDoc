import { Link } from "react-router-dom";
import { Settings } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  PatientProfileForm,
  PortalInlineAlert,
  PortalSectionSkeleton,
  usePatientProfile,
} from "@/features/patients";

export function PatientProfilePage() {
  const { data: profile, isLoading, isError, refetch } = usePatientProfile();

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">My Profile</h1>
          <p className="text-sm text-muted-foreground">
            Keep your contact information, residential address, and emergency contact up to date.
          </p>
        </div>

        <Link to="/patient/settings">
          <Button type="button" variant="outline" size="sm" className="gap-2">
            <Settings className="h-4 w-4" />
            Account & Privacy Settings
          </Button>
        </Link>
      </div>

      {isLoading ? (
        <PortalSectionSkeleton rows={4} />
      ) : isError || !profile ? (
        <PortalInlineAlert
          variant="error"
          title="Unable to load patient profile"
          message="There was an error retrieving your profile details."
          actionLabel="Retry"
          onAction={() => void refetch()}
        />
      ) : (
        <PatientProfileForm profile={profile} />
      )}
    </div>
  );
}
