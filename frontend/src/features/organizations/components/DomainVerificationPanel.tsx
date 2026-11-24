import React, { useState } from "react";
import { Globe, ShieldCheck, Copy, Check, RefreshCw, Trash2, Plus, AlertCircle } from "lucide-react";
import type { ClinicDomain } from "../types";

interface DomainVerificationPanelProps {
  domains: ClinicDomain[];
  isEntitledToCustomDomains: boolean;
  onAddDomain: (domainName: string, isSubdomain?: boolean) => Promise<void>;
  onVerifyDomain: (domainId: string) => Promise<void>;
  onDeleteDomain: (domainId: string) => Promise<void>;
}

export const DomainVerificationPanel: React.FC<DomainVerificationPanelProps> = ({
  domains,
  isEntitledToCustomDomains,
  onAddDomain,
  onVerifyDomain,
  onDeleteDomain,
}) => {
  const [newDomain, setNewDomain] = useState("");
  const [isSubdomain, setIsSubdomain] = useState(false);
  const [loading, setLoading] = useState(false);
  const [verifyingId, setVerifyingId] = useState<string | null>(null);
  const [copiedToken, setCopiedToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newDomain.trim()) return;
    setLoading(true);
    setError(null);
    try {
      await onAddDomain(newDomain.trim(), isSubdomain);
      setNewDomain("");
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { error?: { custom_domain?: string; domain_name?: string } } } };
      setError(
        axiosError?.response?.data?.error?.custom_domain ||
          axiosError?.response?.data?.error?.domain_name ||
          "Failed to register domain."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleVerify = async (id: string) => {
    setVerifyingId(id);
    setError(null);
    try {
      await onVerifyDomain(id);
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { message?: string } } };
      setError(axiosError?.response?.data?.message || "DNS Verification failed.");
    } finally {
      setVerifyingId(null);
    }
  };

  const handleCopy = (token: string) => {
    navigator.clipboard.writeText(token);
    setCopiedToken(token);
    setTimeout(() => setCopiedToken(null), 2500);
  };

  return (
    <div className="space-y-6">
      {/* Header and Add Card */}
      <div className="bg-card p-6 rounded-xl border shadow-sm">
        <div className="flex items-center gap-2 pb-3 mb-4 border-b">
          <Globe className="w-5 h-5 text-primary" />
          <h2 className="text-lg font-semibold">Custom Domains & Platform Subdomains</h2>
        </div>

        {!isEntitledToCustomDomains && (
          <div className="mb-4 p-4 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-700 dark:text-amber-300 flex items-start gap-3">
            <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
            <div className="text-sm">
              <span className="font-semibold block">Upgrade Required for Custom Apex Domains</span>
              Custom domain mapping requires an active Professional or Enterprise plan. Platform
              subdomains (e.g. yourclinic.eazydoc.com) remain available.
            </div>
          </div>
        )}

        {error && (
          <div className="mb-4 p-3 bg-destructive/10 text-destructive text-sm rounded-lg">
            {error}
          </div>
        )}

        <form onSubmit={handleAdd} className="flex flex-col sm:flex-row gap-3 items-end">
          <div className="flex-1 w-full">
            <label className="block text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Domain or Vanity Subdomain
            </label>
            <div className="relative">
              <input
                type="text"
                value={newDomain}
                onChange={(e) => setNewDomain(e.target.value)}
                placeholder={isSubdomain ? "careclinic" : "booking.careclinic.com"}
                className="w-full px-3 py-2 text-sm bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
              />
              {isSubdomain && (
                <span className="absolute right-3 top-2 text-xs text-muted-foreground">
                  .eazydoc.com
                </span>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2 pb-2">
            <label className="flex items-center gap-1.5 text-xs font-medium cursor-pointer">
              <input
                type="checkbox"
                checked={isSubdomain}
                onChange={(e) => setIsSubdomain(e.target.checked)}
                className="rounded border-gray-300 text-primary w-4 h-4"
              />
              <span>Platform Subdomain</span>
            </label>
          </div>

          <button
            type="submit"
            disabled={loading || !newDomain.trim()}
            className="inline-flex items-center gap-1.5 px-4 py-2 bg-primary text-primary-foreground text-sm font-medium rounded-lg hover:opacity-90 disabled:opacity-50 transition"
          >
            <Plus className="w-4 h-4" />
            <span>{loading ? "Adding..." : "Add Domain"}</span>
          </button>
        </form>
      </div>

      {/* Domain List & Verification Instructions */}
      <div className="space-y-4">
        {domains.length === 0 ? (
          <div className="text-center py-10 bg-card border rounded-xl p-6 text-muted-foreground">
            <Globe className="w-8 h-8 mx-auto mb-2 opacity-50 text-primary" />
            <p className="text-sm font-medium">No custom domains configured for this branch.</p>
            <p className="text-xs text-muted-foreground mt-1">
              Connect your clinic's vanity domain or choose a free EazyDoc subdomain.
            </p>
          </div>
        ) : (
          domains.map((d) => (
            <div key={d.id} className="bg-card p-5 rounded-xl border shadow-sm space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <Globe className="w-5 h-5 text-primary" />
                  <div>
                    <span className="font-semibold text-foreground text-base">
                      {d.domain_name}
                      {d.is_subdomain && ".eazydoc.com"}
                    </span>
                    <span className="text-xs text-muted-foreground block">
                      {d.is_subdomain ? "Platform Subdomain" : "Custom Apex Domain"}
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <span
                    className={`px-2.5 py-0.5 text-xs font-bold rounded-full ${
                      d.verification_status === "VERIFIED"
                        ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20"
                        : "bg-amber-500/10 text-amber-600 border border-amber-500/20"
                    }`}
                  >
                    {d.verification_status}
                  </span>

                  {d.verification_status !== "VERIFIED" && (
                    <button
                      type="button"
                      onClick={() => handleVerify(d.id)}
                      disabled={verifyingId === d.id}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-primary text-primary-foreground rounded-lg hover:opacity-90 transition disabled:opacity-50"
                    >
                      <RefreshCw
                        className={`w-3.5 h-3.5 ${verifyingId === d.id ? "animate-spin" : ""}`}
                      />
                      <span>{verifyingId === d.id ? "Verifying..." : "Verify DNS"}</span>
                    </button>
                  )}

                  <button
                    type="button"
                    onClick={() => onDeleteDomain(d.id)}
                    className="p-1.5 text-muted-foreground hover:text-destructive rounded-lg hover:bg-destructive/10 transition"
                    title="Remove domain"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* DNS Challenge Instructions if Pending */}
              {d.verification_status !== "VERIFIED" && !d.is_subdomain && (
                <div className="mt-3 p-3.5 rounded-lg bg-accent/60 border border-border text-xs space-y-2">
                  <div className="font-semibold flex items-center gap-1.5 text-foreground">
                    <ShieldCheck className="w-4 h-4 text-primary" /> DNS Verification Challenge
                  </div>
                  <p className="text-muted-foreground">
                    To verify ownership of this domain, add a <strong>TXT</strong> record at your DNS
                    provider (Cloudflare, GoDaddy, Route53, Namecheap):
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2 pt-1 font-mono">
                    <div className="bg-background p-2 rounded border">
                      <span className="text-[10px] text-muted-foreground block">HOST / NAME</span>
                      <span className="font-bold text-foreground">_eazydoc-challenge</span>
                    </div>
                    <div className="bg-background p-2 rounded border flex items-center justify-between">
                      <div>
                        <span className="text-[10px] text-muted-foreground block">VALUE / CONTENT</span>
                        <span className="font-bold text-foreground truncate block max-w-[200px]">
                          {d.verification_token}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleCopy(d.verification_token)}
                        className="p-1 text-muted-foreground hover:text-primary transition"
                        title="Copy Token"
                      >
                        {copiedToken === d.verification_token ? (
                          <Check className="w-4 h-4 text-emerald-500" />
                        ) : (
                          <Copy className="w-4 h-4" />
                        )}
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
};
