import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Building2, Plus, MapPin, ExternalLink } from "lucide-react";
import { getOrganizations, createOrganization } from "@/features/organizations/api";
import type { ClinicOrganization } from "@/features/organizations/types";
import { logger } from "@/lib/logger";

export default function OrganizationOverviewPage() {
  const [organizations, setOrganizations] = useState<ClinicOrganization[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [name, setName] = useState("");
  const [legalName, setLegalName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    try {
      const data = await getOrganizations();
      setOrganizations(data);
    } catch (err: unknown) {
      logger.error("Failed to load clinic organizations", err, undefined, "OrganizationOverviewPage");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setError(null);
    try {
      await createOrganization({
        name: name.trim(),
        legal_name: legalName.trim(),
        email: email.trim(),
        phone: phone.trim(),
      });
      setShowCreateModal(false);
      setName("");
      setLegalName("");
      setEmail("");
      setPhone("");
      await loadData();
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { error?: { name?: string[] } } } };
      setError(axiosError?.response?.data?.error?.name?.[0] || "Failed to create organization.");
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Healthcare Organizations & Groups
          </h1>
          <p className="text-sm text-muted-foreground mt-0.5">
            Manage your medical enterprise, multi-location clinics, and flagship parent entities.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowCreateModal(true)}
          className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground font-medium rounded-lg text-sm hover:opacity-90 shadow-sm transition"
        >
          <Plus className="w-4 h-4" />
          <span>New Organization</span>
        </button>
      </div>

      {loading ? (
        <div className="text-center py-12 text-sm text-muted-foreground">
          Loading organization networks...
        </div>
      ) : organizations.length === 0 ? (
        <div className="bg-card border rounded-2xl p-12 text-center max-w-lg mx-auto space-y-4">
          <div className="w-12 h-12 bg-primary/10 text-primary rounded-full flex items-center justify-center mx-auto">
            <Building2 className="w-6 h-6" />
          </div>
          <div>
            <h3 className="font-semibold text-lg text-foreground">No Organization Found</h3>
            <p className="text-sm text-muted-foreground mt-1">
              Create a healthcare organization to group multiple physical branches under unified billing
              and shared ownership.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground font-medium rounded-lg text-sm shadow hover:opacity-90 transition"
          >
            <Plus className="w-4 h-4" />
            <span>Create First Organization</span>
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {organizations.map((org) => (
            <div
              key={org.id}
              className="bg-card border rounded-2xl p-6 shadow-sm hover:border-primary/50 transition-all flex flex-col justify-between"
            >
              <div className="space-y-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-primary/10 text-primary flex items-center justify-center font-bold">
                      {org.name[0]}
                    </div>
                    <div>
                      <h3 className="font-bold text-lg text-foreground">{org.name}</h3>
                      <span className="text-xs text-muted-foreground block">
                        {org.legal_name || "Enterprise Medical Group"}
                      </span>
                    </div>
                  </div>
                  <span className="px-2.5 py-0.5 text-xs font-bold rounded-full bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                    {org.status}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-3 py-2 border-y text-xs">
                  <div>
                    <span className="text-muted-foreground block mb-0.5">Physical Branches</span>
                    <span className="font-bold text-foreground text-sm">
                      {org.branch_count} {org.branch_count === 1 ? "Branch" : "Branches"}
                    </span>
                  </div>
                  <div>
                    <span className="text-muted-foreground block mb-0.5">Corporate Reg.</span>
                    <span className="font-medium text-foreground truncate block">
                      {org.business_registration_number || "Not specified"}
                    </span>
                  </div>
                </div>

                {org.branches && org.branches.length > 0 && (
                  <div className="space-y-2">
                    <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider block">
                      Associated Branches:
                    </span>
                    <div className="space-y-1.5">
                      {org.branches.slice(0, 3).map((br) => (
                        <div
                          key={br.id}
                          className="flex items-center justify-between text-xs p-2 rounded-lg bg-accent/40"
                        >
                          <div className="flex items-center gap-2 truncate">
                            <MapPin className="w-3.5 h-3.5 text-primary shrink-0" />
                            <span className="font-medium truncate">{br.name}</span>
                            {br.is_main_branch && (
                              <span className="text-[10px] bg-amber-500/20 text-amber-600 px-1.5 rounded font-bold">
                                HQ
                              </span>
                            )}
                          </div>
                          <span className="text-muted-foreground shrink-0">{br.city}</span>
                        </div>
                      ))}
                      {org.branches.length > 3 && (
                        <span className="text-[11px] text-muted-foreground block text-center">
                          +{org.branches.length - 3} more branches
                        </span>
                      )}
                    </div>
                  </div>
                )}
              </div>

              <div className="pt-4 mt-4 border-t flex items-center justify-between">
                <Link
                  to="/clinic/branches"
                  className="text-xs font-semibold text-primary hover:underline inline-flex items-center gap-1"
                >
                  <span>Manage Branches</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </Link>
                <Link
                  to="/clinic/branding"
                  className="text-xs font-semibold text-muted-foreground hover:text-foreground"
                >
                  Configure White-Label
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Modal to Create Organization */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-card w-full max-w-md rounded-2xl p-6 border shadow-xl space-y-4">
            <div className="flex items-center justify-between pb-2 border-b">
              <h3 className="font-bold text-lg text-foreground">Create Healthcare Organization</h3>
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="text-muted-foreground hover:text-foreground text-sm font-bold"
              >
                ✕
              </button>
            </div>

            {error && (
              <div className="p-3 bg-destructive/10 text-destructive text-xs rounded-lg">{error}</div>
            )}

            <form onSubmit={handleCreate} className="space-y-3 text-sm">
              <div>
                <label className="block text-xs font-semibold text-muted-foreground mb-1">
                  Organization Brand Name *
                </label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. CareMax Health Network"
                  className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-muted-foreground mb-1">
                  Legal Business Name
                </label>
                <input
                  type="text"
                  value={legalName}
                  onChange={(e) => setLegalName(e.target.value)}
                  placeholder="e.g. CareMax Healthcare Pvt Ltd"
                  className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-muted-foreground mb-1">
                    Contact Email
                  </label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="contact@caremax.com"
                    className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted-foreground mb-1">
                    Contact Phone
                  </label>
                  <input
                    type="tel"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="+91 9876543210"
                    className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
                  />
                </div>
              </div>

              <div className="pt-3 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 border rounded-lg text-sm hover:bg-accent font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating}
                  className="px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:opacity-90 disabled:opacity-50"
                >
                  {creating ? "Creating..." : "Save Organization"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
