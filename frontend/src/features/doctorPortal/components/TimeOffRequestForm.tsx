import React, { useState } from "react";
import { CalendarOff, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useSubmitDoctorTimeOff } from "../hooks";
import type {
  DoctorPortalClinicAssociation,
  TimeOffLeaveType,
  TimeOffReasonCategory,
} from "../types";
import { PortalInlineAlert } from "./PortalPrimitives";
import { validateDateTimeWindow } from "@/lib/validators";

interface TimeOffRequestFormProps {
  activeAssociations: DoctorPortalClinicAssociation[];
  onSubmitted?: () => void;
}

export const TimeOffRequestForm: React.FC<TimeOffRequestFormProps> = ({
  activeAssociations,
  onSubmitted,
}) => {
  const submitMutation = useSubmitDoctorTimeOff();

  const [clinicId, setClinicId] = useState(activeAssociations[0]?.clinic.id ?? "");
  const [leaveType, setLeaveType] = useState<TimeOffLeaveType>("FULL_DAY");
  const [reason, setReason] = useState<TimeOffReasonCategory>("PERSONAL");
  const [startDatetime, setStartDatetime] = useState("");
  const [endDatetime, setEndDatetime] = useState("");
  const [notes, setNotes] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    setErrorMsg(null);
    const targetClinic = clinicId || activeAssociations[0]?.clinic.id;
    if (!targetClinic) {
      setErrorMsg("Please select an active clinic affiliation.");
      return;
    }

    const windowErr = validateDateTimeWindow(startDatetime, endDatetime);
    if (windowErr) {
      setErrorMsg(windowErr);
      return;
    }

    const startIso = new Date(startDatetime).toISOString();
    const endIso = new Date(endDatetime).toISOString();

    submitMutation.mutate(
      {
        clinic_id: targetClinic,
        leave_type: leaveType,
        start_datetime: startIso,
        end_datetime: endIso,
        reason,
        notes: notes.trim(),
      },
      {
        onSuccess: (res) => {
          const affected = res.affected_appointments_count;
          setFeedback(
            affected > 0
              ? `Time-off request submitted (${affected} existing appointment(s) overlap this period and will enter resolution if approved).`
              : "Time-off request submitted cleanly for clinic approval."
          );
          setStartDatetime("");
          setEndDatetime("");
          setNotes("");
          onSubmitted?.();
        },
        onError: (err: unknown) => {
          const anyErr = err as { response?: { data?: Record<string, unknown> }; message?: string };
          const detail = anyErr.response?.data?.detail || anyErr.response?.data?.end_datetime;
          setErrorMsg(
            (Array.isArray(detail) ? String(detail[0]) : typeof detail === "string" ? detail : null) ||
              anyErr.message ||
              "Failed to submit time-off request."
          );
        },
      }
    );
  };

  return (
    <form onSubmit={handleSubmit} className="rounded-2xl border bg-card p-6 space-y-4">
      <div className="flex items-center gap-2 border-b pb-3">
        <CalendarOff className="h-5 w-5 text-primary" />
        <div>
          <h2 className="text-base font-bold text-foreground">Request Leave or Unavailability</h2>
          <p className="text-xs text-muted-foreground">
            Submitted to the selected clinic for owner or staff review. Overlapping appointments are never silently cancelled.
          </p>
        </div>
      </div>

      {feedback ? <PortalInlineAlert variant="success" message={feedback} /> : null}
      {errorMsg ? <PortalInlineAlert variant="error" message={errorMsg} /> : null}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="space-y-1.5">
          <Label htmlFor="timeoff-clinic">Target Clinic / Branch</Label>
          <select
            id="timeoff-clinic"
            value={clinicId || activeAssociations[0]?.clinic.id || ""}
            onChange={(e) => setClinicId(e.target.value)}
            required
            className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
          >
            {activeAssociations.map((a) => (
              <option key={a.id} value={a.clinic.id}>
                {a.clinic.name} {a.clinic.branch_code ? `(${a.clinic.branch_code})` : ""}
              </option>
            ))}
          </select>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="timeoff-type">Leave Duration Type</Label>
          <select
            id="timeoff-type"
            value={leaveType}
            onChange={(e) => setLeaveType(e.target.value as TimeOffLeaveType)}
            className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
          >
            <option value="FULL_DAY">Full-Day Leave</option>
            <option value="PARTIAL_DAY">Partial-Day Leave</option>
            <option value="MULTI_DAY">Multiple-Day Leave</option>
            <option value="TEMPORARY_UNAVAILABILITY">Temporary Unavailability</option>
          </select>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="timeoff-reason">Reason Category</Label>
          <select
            id="timeoff-reason"
            value={reason}
            onChange={(e) => setReason(e.target.value as TimeOffReasonCategory)}
            className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
          >
            <option value="PERSONAL">Personal Leave / Vacation</option>
            <option value="SICK_LEAVE">Sick Leave</option>
            <option value="CONFERENCE">Medical Conference</option>
            <option value="EMERGENCY">Emergency</option>
            <option value="OTHER">Other</option>
          </select>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="timeoff-start">Start Date & Time</Label>
          <Input
            id="timeoff-start"
            type="datetime-local"
            value={startDatetime}
            onChange={(e) => setStartDatetime(e.target.value)}
            required
          />
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="timeoff-end">End Date & Time</Label>
          <Input
            id="timeoff-end"
            type="datetime-local"
            value={endDatetime}
            onChange={(e) => setEndDatetime(e.target.value)}
            required
          />
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="timeoff-notes">Reason Notes (Optional)</Label>
          <Input
            id="timeoff-notes"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Conference attendance, family leave..."
          />
        </div>
      </div>

      <div className="flex justify-end">
        <Button type="submit" disabled={submitMutation.isPending || activeAssociations.length === 0} className="gap-2">
          {submitMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          Submit Request for Review
        </Button>
      </div>
    </form>
  );
};
