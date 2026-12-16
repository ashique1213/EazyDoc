import React from "react";
import { Link } from "react-router-dom";
import { Building2, CalendarOff, ShieldCheck, UserCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { NotificationPreferencesSection } from "@/features/notifications";

export const DoctorSettingsPage: React.FC = () => {
  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Doctor Account & Preferences</h1>
        <p className="text-sm text-muted-foreground">
          Manage your notification delivery channels and navigate to credentials or clinic configurations.
        </p>
      </div>

      <Card className="rounded-2xl border shadow-xs">
        <CardHeader>
          <CardTitle className="text-base">Quick Practice Controls</CardTitle>
          <CardDescription>Access credentials, clinic associations, and time-off management.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Link to="/doctor/profile">
            <Button type="button" variant="outline" size="sm" className="gap-1.5">
              <UserCircle className="h-4 w-4 text-primary" />
              Professional Profile
            </Button>
          </Link>
          <Link to="/doctor/verification">
            <Button type="button" variant="outline" size="sm" className="gap-1.5">
              <ShieldCheck className="h-4 w-4 text-primary" />
              Verification Documents
            </Button>
          </Link>
          <Link to="/doctor/clinics">
            <Button type="button" variant="outline" size="sm" className="gap-1.5">
              <Building2 className="h-4 w-4 text-primary" />
              My Clinics
            </Button>
          </Link>
          <Link to="/doctor/time-off">
            <Button type="button" variant="outline" size="sm" className="gap-1.5">
              <CalendarOff className="h-4 w-4 text-primary" />
              Time Off Requests
            </Button>
          </Link>
        </CardContent>
      </Card>

      <NotificationPreferencesSection />
    </div>
  );
};

export default DoctorSettingsPage;
