import React, { useState } from "react";
import { Palette, Eye, Save, Globe, Share2, AlertCircle } from "lucide-react";
import type { ClinicBranding } from "../types";

interface BrandingEditorProps {
  branding: ClinicBranding;
  onSave: (payload: Partial<ClinicBranding>) => Promise<void>;
  isEntitledToWhiteLabel: boolean;
}

export const BrandingEditor: React.FC<BrandingEditorProps> = ({
  branding,
  onSave,
  isEntitledToWhiteLabel,
}) => {
  const [formData, setFormData] = useState<Partial<ClinicBranding>>({
    display_name: branding.display_name || "",
    tagline: branding.tagline || "",
    description: branding.description || "",
    primary_color: branding.primary_color || "#0284c7",
    secondary_color: branding.secondary_color || "#0f172a",
    accent_color: branding.accent_color || "#06b6d4",
    logo_url: branding.logo_url || "",
    header_banner_url: branding.header_banner_url || "",
    website_url: branding.website_url || "",
    footer_text: branding.footer_text || "",
    is_custom_branding_enabled: branding.is_custom_branding_enabled ?? false,
    social_links: { ...(branding.social_links || {}) },
  });

  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleChange = (field: keyof ClinicBranding, value: string | boolean | Record<string, string>) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const handleSocialChange = (network: string, value: string) => {
    setFormData((prev) => ({
      ...prev,
      social_links: {
        ...(prev.social_links || {}),
        [network]: value,
      },
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSaveSuccess(false);
    try {
      await onSave(formData);
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { error?: { white_label?: string; message?: string } } } };
      setError(
        axiosError?.response?.data?.error?.white_label ||
          axiosError?.response?.data?.error?.message ||
          "Failed to save branding settings."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
      {/* Editor Form */}
      <div className="lg:col-span-7 bg-card p-6 rounded-xl border shadow-sm">
        <div className="flex items-center justify-between pb-4 mb-4 border-b">
          <div className="flex items-center gap-2">
            <Palette className="w-5 h-5 text-primary" />
            <h2 className="text-lg font-semibold">White-Label Branding Settings</h2>
          </div>
          <label className="flex items-center gap-2 cursor-pointer text-sm font-medium">
            <input
              type="checkbox"
              checked={formData.is_custom_branding_enabled}
              onChange={(e) => handleChange("is_custom_branding_enabled", e.target.checked)}
              disabled={!isEntitledToWhiteLabel}
              className="rounded border-gray-300 text-primary focus:ring-primary w-4 h-4"
            />
            <span>Enable Custom Theme</span>
          </label>
        </div>

        {!isEntitledToWhiteLabel && (
          <div className="mb-6 p-4 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-700 dark:text-amber-300 flex items-start gap-3">
            <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
            <div className="text-sm">
              <span className="font-semibold block">Professional / Enterprise Feature</span>
              Custom white-label branding, custom hex colors, and platform badge suppression require
              an upgraded plan.
            </div>
          </div>
        )}

        {error && (
          <div className="mb-4 p-3 bg-destructive/10 text-destructive text-sm rounded-lg">
            {error}
          </div>
        )}

        {saveSuccess && (
          <div className="mb-4 p-3 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 text-sm rounded-lg">
            Branding settings saved successfully!
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Public Display Name
            </label>
            <input
              type="text"
              value={formData.display_name}
              onChange={(e) => handleChange("display_name", e.target.value)}
              placeholder="e.g. CareClinic Downtown"
              className="w-full px-3 py-2 text-sm bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Tagline
            </label>
            <input
              type="text"
              value={formData.tagline}
              onChange={(e) => handleChange("tagline", e.target.value)}
              placeholder="e.g. Advanced Multispeciality Healthcare"
              className="w-full px-3 py-2 text-sm bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
            />
          </div>

          {/* Color Palettes */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
            <div>
              <label className="block text-xs font-semibold text-muted-foreground mb-1">
                Primary Brand Color
              </label>
              <div className="flex items-center gap-2">
                <input
                  type="color"
                  value={formData.primary_color}
                  onChange={(e) => handleChange("primary_color", e.target.value)}
                  disabled={!isEntitledToWhiteLabel}
                  className="w-9 h-9 p-0.5 rounded border cursor-pointer bg-background"
                />
                <input
                  type="text"
                  value={formData.primary_color}
                  onChange={(e) => handleChange("primary_color", e.target.value)}
                  disabled={!isEntitledToWhiteLabel}
                  className="w-full px-2 py-1.5 text-xs bg-background border rounded font-mono uppercase"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-muted-foreground mb-1">
                Secondary Accent
              </label>
              <div className="flex items-center gap-2">
                <input
                  type="color"
                  value={formData.secondary_color}
                  onChange={(e) => handleChange("secondary_color", e.target.value)}
                  disabled={!isEntitledToWhiteLabel}
                  className="w-9 h-9 p-0.5 rounded border cursor-pointer bg-background"
                />
                <input
                  type="text"
                  value={formData.secondary_color}
                  onChange={(e) => handleChange("secondary_color", e.target.value)}
                  disabled={!isEntitledToWhiteLabel}
                  className="w-full px-2 py-1.5 text-xs bg-background border rounded font-mono uppercase"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-muted-foreground mb-1">
                Highlight / CTA Color
              </label>
              <div className="flex items-center gap-2">
                <input
                  type="color"
                  value={formData.accent_color}
                  onChange={(e) => handleChange("accent_color", e.target.value)}
                  disabled={!isEntitledToWhiteLabel}
                  className="w-9 h-9 p-0.5 rounded border cursor-pointer bg-background"
                />
                <input
                  type="text"
                  value={formData.accent_color}
                  onChange={(e) => handleChange("accent_color", e.target.value)}
                  disabled={!isEntitledToWhiteLabel}
                  className="w-full px-2 py-1.5 text-xs bg-background border rounded font-mono uppercase"
                />
              </div>
            </div>
          </div>

          {/* Asset URLs */}
          <div className="space-y-3 pt-2">
            <div>
              <label className="block text-xs font-semibold text-muted-foreground mb-1">
                Logo URL (Direct Image Link)
              </label>
              <input
                type="url"
                value={formData.logo_url}
                onChange={(e) => handleChange("logo_url", e.target.value)}
                placeholder="https://example.com/logo.png"
                className="w-full px-3 py-2 text-sm bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-muted-foreground mb-1">
                Header Hero Banner URL
              </label>
              <input
                type="url"
                value={formData.header_banner_url}
                onChange={(e) => handleChange("header_banner_url", e.target.value)}
                placeholder="https://example.com/banner.jpg"
                className="w-full px-3 py-2 text-sm bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-muted-foreground mb-1">
                Official Website URL
              </label>
              <input
                type="url"
                value={formData.website_url}
                onChange={(e) => handleChange("website_url", e.target.value)}
                placeholder="https://www.careclinic.com"
                className="w-full px-3 py-2 text-sm bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
              />
            </div>
          </div>

          {/* Social Links */}
          <div className="pt-2 border-t mt-4">
            <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2 flex items-center gap-1.5">
              <Share2 className="w-3.5 h-3.5" /> Social Media Links
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {["facebook", "instagram", "twitter", "linkedin"].map((net) => (
                <div key={net}>
                  <label className="block text-xs capitalize text-muted-foreground mb-0.5">{net}</label>
                  <input
                    type="url"
                    value={(formData.social_links as Record<string, string> | undefined)?.[net] || ""}
                    onChange={(e) => handleSocialChange(net, e.target.value)}
                    placeholder={`https://${net}.com/handle`}
                    className="w-full px-2.5 py-1.5 text-xs bg-background border rounded focus:ring-1 focus:ring-primary outline-none"
                  />
                </div>
              ))}
            </div>
          </div>

          <div className="pt-4 flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-primary text-primary-foreground font-medium rounded-lg shadow-sm hover:opacity-90 disabled:opacity-50 transition-all text-sm"
            >
              <Save className="w-4 h-4" />
              <span>{saving ? "Saving Changes..." : "Save Branding"}</span>
            </button>
          </div>
        </form>
      </div>

      {/* Live Preview Pane */}
      <div className="lg:col-span-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-muted-foreground uppercase tracking-wider">
          <Eye className="w-4 h-4 text-primary" /> Live Portal Mockup Preview
        </div>

        <div className="border rounded-2xl overflow-hidden shadow-md bg-card text-card-foreground">
          {/* Header Banner */}
          <div
            className="h-32 w-full relative flex items-end p-4 bg-cover bg-center transition-colors"
            style={{
              backgroundColor: formData.is_custom_branding_enabled ? formData.primary_color : "#0284c7",
              backgroundImage: formData.header_banner_url ? `url(${formData.header_banner_url})` : undefined,
            }}
          >
            <div className="absolute inset-0 bg-black/25 backdrop-blur-[1px]" />
            <div className="relative z-10 flex items-center gap-3">
              {formData.logo_url ? (
                <img
                  src={formData.logo_url}
                  alt="Logo"
                  className="w-12 h-12 rounded-xl object-contain bg-white/90 p-1 shadow"
                />
              ) : (
                <div className="w-12 h-12 rounded-xl bg-white text-primary flex items-center justify-center font-bold text-lg shadow">
                  {(formData.display_name || branding.clinic_name || "C")[0]}
                </div>
              )}
              <div className="text-white drop-shadow">
                <h4 className="font-bold text-base leading-tight">
                  {formData.display_name || branding.clinic_name || "Clinic Display Name"}
                </h4>
                <p className="text-xs text-white/90">
                  {formData.tagline || "Advanced Healthcare Excellence"}
                </p>
              </div>
            </div>
          </div>

          {/* Mock Body */}
          <div className="p-5 space-y-4 text-xs">
            <div className="flex items-center justify-between pb-3 border-b">
              <span className="font-semibold text-muted-foreground">Book Doctor Consultation</span>
              <span
                className="px-2.5 py-1 text-[11px] font-bold rounded-full text-white"
                style={{
                  backgroundColor: formData.is_custom_branding_enabled ? formData.accent_color : "#06b6d4",
                }}
              >
                Instant Confirmation
              </span>
            </div>

            <div className="p-3 rounded-lg border bg-accent/40 space-y-2">
              <div className="font-semibold text-foreground text-sm">Dr. Sarah Jenkins, MD</div>
              <p className="text-muted-foreground text-[11px]">Senior Cardiologist • 14 yrs exp</p>
              <div className="flex items-center justify-between pt-1">
                <span className="font-bold text-foreground">₹800 Fee</span>
                <button
                  type="button"
                  className="px-3 py-1.5 rounded text-white font-medium shadow-sm transition-opacity"
                  style={{
                    backgroundColor: formData.is_custom_branding_enabled ? formData.primary_color : "#0284c7",
                  }}
                >
                  Select Slot
                </button>
              </div>
            </div>

            {formData.website_url && (
              <div className="pt-2 flex items-center gap-1.5 text-muted-foreground">
                <Globe className="w-3.5 h-3.5 text-primary" />
                <a href={formData.website_url} target="_blank" rel="noreferrer" className="underline truncate">
                  {formData.website_url}
                </a>
              </div>
            )}

            <div className="pt-4 border-t text-center text-[10px] text-muted-foreground">
              {formData.footer_text || `© ${new Date().getFullYear()} ${formData.display_name || branding.clinic_name}. All rights reserved.`}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
