import { List } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { AppointmentCalendar } from "@/features/patients";

export function PatientCalendarPage() {
  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Appointment Calendar</h1>
          <p className="text-sm text-muted-foreground">
            View your upcoming and historical appointments across clinic branches in each clinic's local timezone.
          </p>
        </div>

        <Link to="/my-appointments">
          <Button type="button" variant="outline" size="sm" className="gap-2">
            <List className="h-4 w-4" />
            List View
          </Button>
        </Link>
      </div>

      <AppointmentCalendar initialView="month" />
    </div>
  );
}
