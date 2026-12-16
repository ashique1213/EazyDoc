import { useEffect, useState } from "react";
import { CheckCircle2, Loader2, ShieldAlert, Upload, User } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuthStore } from "@/features/auth/auth-store";
import { useUpdatePatientProfile, useUploadPatientProfileImage } from "../hooks";
import type { GenderChoice, PatientProfileData } from "../types";
import { PortalInlineAlert } from "./PortalFeedback";
import {
  validateEmail,
  validateOptionalPhone,
  validateOptionalPostalCode,
  validatePastOrTodayDate,
} from "@/lib/validators";

interface PatientProfileFormProps {
  profile: PatientProfileData;
}

function getApiErrorMessage(err: unknown, fallback: string): string {
  const errObj = err as { response?: { data?: Record<string, unknown> }; message?: string };
  const data = errObj.response?.data;
  if (data) {
    if (typeof data.detail === "string") return data.detail;
    const firstKey = Object.keys(data)[0];
    const firstVal = firstKey ? data[firstKey] : undefined;
    if (Array.isArray(firstVal) && typeof firstVal[0] === "string") return firstVal[0];
    if (typeof firstVal === "string") return firstVal;
  }
  return errObj.message || fallback;
}

export function PatientProfileForm({ profile }: PatientProfileFormProps) {
  const checkAuth = useAuthStore((s) => s.checkAuth);
  const updateProfile = useUpdatePatientProfile();
  const uploadImage = useUploadPatientProfileImage();

  const [firstName, setFirstName] = useState(profile.first_name);
  const [lastName, setLastName] = useState(profile.last_name);
  const [email, setEmail] = useState(profile.email);
  const [phone, setPhone] = useState(profile.phone ?? "");
  const [dateOfBirth, setDateOfBirth] = useState(profile.date_of_birth ?? "");
  const [gender, setGender] = useState<GenderChoice>(profile.gender ?? "");
  const [addressLine1, setAddressLine1] = useState(profile.address_line_1 ?? "");
  const [addressLine2, setAddressLine2] = useState(profile.address_line_2 ?? "");
  const [city, setCity] = useState(profile.city ?? "");
  const [stateVal, setStateVal] = useState(profile.state ?? "");
  const [postalCode, setPostalCode] = useState(profile.postal_code ?? "");
  const [emergencyName, setEmergencyName] = useState(profile.emergency_contact_name ?? "");
  const [emergencyPhone, setEmergencyPhone] = useState(profile.emergency_contact_phone ?? "");
  const [emergencyRelation, setEmergencyRelation] = useState(profile.emergency_contact_relation ?? "");

  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    setFirstName(profile.first_name);
    setLastName(profile.last_name);
    setEmail(profile.email);
    setPhone(profile.phone ?? "");
    setDateOfBirth(profile.date_of_birth ?? "");
    setGender(profile.gender ?? "");
    setAddressLine1(profile.address_line_1 ?? "");
    setAddressLine2(profile.address_line_2 ?? "");
    setCity(profile.city ?? "");
    setStateVal(profile.state ?? "");
    setPostalCode(profile.postal_code ?? "");
    setEmergencyName(profile.emergency_contact_name ?? "");
    setEmergencyPhone(profile.emergency_contact_phone ?? "");
    setEmergencyRelation(profile.emergency_contact_relation ?? "");
  }, [profile]);

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setErrorMessage(null);
    setStatusMessage(null);
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setErrorMessage("Please upload a JPG, PNG, or WEBP image.");
      return;
    }
    if (file.size > 2 * 1024 * 1024) {
      setErrorMessage("Profile photo must not exceed 2 MB.");
      return;
    }
    uploadImage.mutate(file, {
      onSuccess: () => {
        setStatusMessage("Profile photo updated successfully.");
      },
      onError: (err) => {
        setErrorMessage(getApiErrorMessage(err, "Failed to upload profile photo."));
      },
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);

    if (!firstName.trim() || !lastName.trim()) {
      setErrorMessage("First and last name cannot be blank.");
      return;
    }
    const validationErr =
      validateEmail(email) ||
      validateOptionalPhone(phone) ||
      validatePastOrTodayDate(dateOfBirth, "Date of birth") ||
      validateOptionalPostalCode(postalCode) ||
      validateOptionalPhone(emergencyPhone);
    if (validationErr) {
      setErrorMessage(validationErr);
      return;
    }

    updateProfile.mutate(
      {
        first_name: firstName.trim(),
        last_name: lastName.trim(),
        email: email.trim(),
        phone: phone.trim() || null,
        date_of_birth: dateOfBirth || null,
        gender,
        address_line_1: addressLine1.trim(),
        address_line_2: addressLine2.trim(),
        city: city.trim(),
        state: stateVal.trim(),
        postal_code: postalCode.trim(),
        emergency_contact_name: emergencyName.trim(),
        emergency_contact_phone: emergencyPhone.trim(),
        emergency_contact_relation: emergencyRelation.trim(),
      },
      {
        onSuccess: () => {
          setStatusMessage("Profile changes saved.");
          void checkAuth();
        },
        onError: (err) => {
          setErrorMessage(getApiErrorMessage(err, "Failed to update patient profile."));
        },
      }
    );
  };

  return (
    <div className="space-y-6">
      {/* Avatar & Verification Strip */}
      <div className="rounded-2xl border border-border bg-card p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          {profile.profile_image ? (
            <img
              src={profile.profile_image}
              alt={`${profile.first_name} ${profile.last_name}`}
              className="h-20 w-20 rounded-2xl object-cover border border-border"
            />
          ) : (
            <div className="flex h-20 w-20 items-center justify-center rounded-2xl bg-primary/10 text-primary">
              <User className="h-9 w-9" />
            </div>
          )}

          <div className="space-y-1.5">
            <h2 className="text-lg font-bold text-foreground">
              {profile.first_name} {profile.last_name}
            </h2>
            <div className="flex flex-wrap items-center gap-2">
              {profile.is_email_verified ? (
                <Badge className="bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30 gap-1">
                  <CheckCircle2 className="h-3 w-3" /> Email Verified
                </Badge>
              ) : (
                <Badge variant="outline" className="text-amber-700 dark:text-amber-300 border-amber-500/40 gap-1">
                  <ShieldAlert className="h-3 w-3" /> Email Unverified
                </Badge>
              )}
              {profile.phone ? (
                profile.phone_verified ? (
                  <Badge className="bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30 gap-1">
                    <CheckCircle2 className="h-3 w-3" /> Phone Verified
                  </Badge>
                ) : (
                  <Badge variant="outline" className="text-muted-foreground">
                    Phone Pending Verification
                  </Badge>
                )
              ) : null}
            </div>
            <p className="text-xs text-muted-foreground">JPG, PNG, or WEBP up to 2 MB.</p>
          </div>
        </div>

        <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-border bg-background px-4 py-2 text-sm font-medium hover:bg-accent transition-colors">
          {uploadImage.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
          <span>{uploadImage.isPending ? "Uploading..." : "Change Photo"}</span>
          <input
            type="file"
            accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
            onChange={handleImageChange}
            disabled={uploadImage.isPending}
            className="hidden"
          />
        </label>
      </div>

      {statusMessage ? <PortalInlineAlert variant="success" message={statusMessage} /> : null}
      {errorMessage ? <PortalInlineAlert variant="error" message={errorMessage} /> : null}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Personal & Contact Info */}
        <section className="rounded-2xl border border-border bg-card p-6 space-y-4">
          <h3 className="text-base font-bold text-foreground">Personal & Contact Details</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <Label htmlFor="patient-first-name">First Name</Label>
              <Input
                id="patient-first-name"
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                required
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="patient-last-name">Last Name</Label>
              <Input
                id="patient-last-name"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                required
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="patient-email">Email Address</Label>
              <Input
                id="patient-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <p className="text-[11px] text-muted-foreground">
                Changing your email resets email verification until confirmed.
              </p>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="patient-phone">Phone Number</Label>
              <Input
                id="patient-phone"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+91 98765 43210"
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="patient-dob">Date of Birth</Label>
              <Input
                id="patient-dob"
                type="date"
                value={dateOfBirth}
                onChange={(e) => setDateOfBirth(e.target.value)}
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="patient-gender">Gender</Label>
              <select
                id="patient-gender"
                value={gender}
                onChange={(e) => setGender(e.target.value as GenderChoice)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
              >
                <option value="">Not specified</option>
                <option value="MALE">Male</option>
                <option value="FEMALE">Female</option>
                <option value="OTHER">Other</option>
                <option value="PREFER_NOT_TO_SAY">Prefer not to say</option>
              </select>
            </div>
          </div>
        </section>

        {/* Address */}
        <section className="rounded-2xl border border-border bg-card p-6 space-y-4">
          <h3 className="text-base font-bold text-foreground">Residential Address (Optional)</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-1.5 md:col-span-2">
              <Label htmlFor="patient-addr-1">Address Line 1</Label>
              <Input
                id="patient-addr-1"
                value={addressLine1}
                onChange={(e) => setAddressLine1(e.target.value)}
              />
            </div>
            <div className="space-y-1.5 md:col-span-2">
              <Label htmlFor="patient-addr-2">Address Line 2</Label>
              <Input
                id="patient-addr-2"
                value={addressLine2}
                onChange={(e) => setAddressLine2(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="patient-city">City</Label>
              <Input id="patient-city" value={city} onChange={(e) => setCity(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="patient-state">State</Label>
              <Input id="patient-state" value={stateVal} onChange={(e) => setStateVal(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="patient-postal">Postal Code</Label>
              <Input id="patient-postal" value={postalCode} onChange={(e) => setPostalCode(e.target.value)} />
            </div>
          </div>
        </section>

        {/* Emergency Contact */}
        <section className="rounded-2xl border border-border bg-card p-6 space-y-4">
          <h3 className="text-base font-bold text-foreground">Emergency Contact (Optional)</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="space-y-1.5">
              <Label htmlFor="emergency-name">Contact Name</Label>
              <Input
                id="emergency-name"
                value={emergencyName}
                onChange={(e) => setEmergencyName(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="emergency-phone">Contact Phone</Label>
              <Input
                id="emergency-phone"
                value={emergencyPhone}
                onChange={(e) => setEmergencyPhone(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="emergency-relation">Relationship</Label>
              <Input
                id="emergency-relation"
                placeholder="Spouse, Parent, Sibling..."
                value={emergencyRelation}
                onChange={(e) => setEmergencyRelation(e.target.value)}
              />
            </div>
          </div>
        </section>

        <div className="flex justify-end">
          <Button type="submit" disabled={updateProfile.isPending} className="gap-2">
            {updateProfile.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
            Save Profile Changes
          </Button>
        </div>
      </form>
    </div>
  );
}
