import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Building2, Plus, MapPin, Phone, Stethoscope, Palette, Globe, AlertCircle } from "lucide-react";
import { getOrganizations, addBranch, getBranchAnalytics } from "@/features/organizations/api";
import { BranchSelector } from "@/features/organizations/components/BranchSelector";
import { BranchAnalyticsCard } from "@/features/organizations/components/BranchAnalyticsCard";
import type { ClinicOrganization, BranchAnalytics } from "@/features/organizations/types";
import { logger } from "@/lib/logger";

export default function BranchManagementPage() {
  const [organizations, setOrganizations] = useState<ClinicOrganization[]>([]);
  const [selectedOrgId, setSelectedOrgId] = useState<string | null>(null);
  const [selectedBranchId, setSelectedBranchId] = useState<string | null>(null);
  const [branchAnalytics, setBranchAnalytics] = useState<BranchAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Form fields
  const [branchName, setBranchName] = useState("");
  const [branchCode, setBranchCode] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [addressLine1, setAddressLine1] = useState("");
  const [city, setCity] = useState("");
  const [state, setState] = useState("");
  const [pincode, setPincode] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const orgs = await getOrganizations();
      setOrganizations(orgs);
      if (orgs.length > 0) {
        const currentOrg = orgs.find((o) => o.id === selectedOrgId) || orgs[0];
        setSelectedOrgId(currentOrg.id);
        if (currentOrg.branches.length > 0) {
          const firstBranch = currentOrg.branches.find((b) => b.id === selectedBranchId) || currentOrg.branches[0];
          setSelectedBranchId(firstBranch.id);
          try {
            const analytics = await getBranchAnalytics(firstBranch.id);
            setBranchAnalytics(analytics);
          } catch (e) {
            logger.error("Failed to load branch analytics", e, { branchId: firstBranch.id }, "BranchManagementPage");
          }
        }
      }
    } catch (err: unknown) {
      logger.error("Failed to load organizations", err, undefined, "BranchManagementPage");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleBranchSelect = async (branchId: string) => {
    setSelectedBranchId(branchId);
    try {
      const analytics = await getBranchAnalytics(branchId);
      setBranchAnalytics(analytics);
    } catch (e) {
      logger.error("Failed to switch branch analytics", e, { branchId }, "BranchManagementPage");
    }
  };

  const handleAddBranch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedOrgId) return;
    setSubmitting(true);
    setError(null);
    try {
      await addBranch(selectedOrgId, {
        name: branchName.trim(),
        branch_code: branchCode.trim(),
        email: email.trim(),
        phone: phone.trim(),
        address_line_1: addressLine1.trim(),
        city: city.trim(),
        state: state.trim(),
        pincode: pincode.trim(),
      });
      setShowAddModal(false);
      setBranchName("");
      setBranchCode("");
      setEmail("");
      setPhone("");
      setAddressLine1("");
      setCity("");
      setState("");
      setPincode("");
      await loadData();
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { error?: { branch_limit?: string; message?: string } } } };
      setError(
        axiosError?.response?.data?.error?.branch_limit ||
          axiosError?.response?.data?.error?.message ||
          "Failed to add branch. Check subscription tier limits."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const activeOrg = organizations.find((o) => o.id === selectedOrgId) || organizations[0];
  const branches = activeOrg?.branches || [];
  const activeBranch = branches.find((b) => b.id === selectedBranchId) || branches[0];

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Multi-Clinic Branches & Facilities
          </h1>
          <p className="text-sm text-muted-foreground mt-0.5">
            Manage your physical healthcare branch network, doctor assignments, and local settings.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {branches.length > 0 && (
            <BranchSelector
              branches={branches}
              selectedBranchId={selectedBranchId}
              onSelectBranch={handleBranchSelect}
            />
          )}

          <button
            type="button"
            onClick={() => setShowAddModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground font-medium rounded-lg text-sm hover:opacity-90 shadow-sm transition"
          >
            <Plus className="w-4 h-4" />
            <span>Add Branch</span>
          </button>
        </div>
      </div>

      {loading ? (
        <div className="text-center py-12 text-sm text-muted-foreground">Loading branch network...</div>
      ) : branches.length === 0 ? (
        <div className="bg-card border rounded-2xl p-12 text-center max-w-lg mx-auto space-y-4">
          <div className="w-12 h-12 bg-primary/10 text-primary rounded-full flex items-center justify-center mx-auto">
            <Building2 className="w-6 h-6" />
          </div>
          <div>
            <h3 className="font-semibold text-lg text-foreground">No Branches Registered</h3>
            <p className="text-sm text-muted-foreground mt-1">
              Add your first physical branch facility under this organization to configure schedules and accept bookings.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowAddModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground font-medium rounded-lg text-sm shadow hover:opacity-90 transition"
          >
            <Plus className="w-4 h-4" />
            <span>Add Main Branch</span>
          </button>
        </div>
      ) : (
        <div className="space-y-8">
          {/* Branch Cards Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {branches.map((b) => {
              const isSelected = b.id === activeBranch?.id;
              return (
                <div
                  key={b.id}
                  onClick={() => handleBranchSelect(b.id)}
                  className={`bg-card p-5 rounded-2xl border shadow-sm cursor-pointer transition-all ${
                    isSelected
                      ? "ring-2 ring-primary border-transparent"
                      : "hover:border-primary/50"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2 mb-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="font-bold text-base text-foreground truncate">{b.name}</h3>
                        {b.is_main_branch && (
                          <span className="text-[10px] bg-amber-500/20 text-amber-600 px-1.5 py-0.5 rounded font-bold">
                            HQ
                          </span>
                        )}
                      </div>
                      <span className="text-xs text-muted-foreground block font-mono">
                        {b.branch_code || "Branch Code"}
                      </span>
                    </div>
                    <span
                      className={`px-2 py-0.5 text-xs font-bold rounded-full ${
                        b.status === "APPROVED"
                          ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20"
                          : "bg-amber-500/10 text-amber-600 border border-amber-500/20"
                      }`}
                    >
                      {b.status}
                    </span>
                  </div>

                  <div className="space-y-1.5 text-xs text-muted-foreground py-2 border-y">
                    <div className="flex items-center gap-2 truncate">
                      <MapPin className="w-3.5 h-3.5 text-primary shrink-0" />
                      <span className="truncate">{b.city}, {b.state} ({b.pincode})</span>
                    </div>
                    <div className="flex items-center gap-2 truncate">
                      <Phone className="w-3.5 h-3.5 text-primary shrink-0" />
                      <span>{b.phone}</span>
                    </div>
                    <div className="flex items-center gap-2 truncate">
                      <Stethoscope className="w-3.5 h-3.5 text-primary shrink-0" />
                      <span>{b.active_doctor_count} affiliated doctors</span>
                    </div>
                  </div>

                  <div className="pt-3 flex items-center justify-between text-xs font-semibold text-primary">
                    <Link
                      to={`/clinic/branding?clinic_id=${b.id}`}
                      className="hover:underline flex items-center gap-1"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <Palette className="w-3.5 h-3.5" />
                      <span>Branding</span>
                    </Link>
                    <Link
                      to={`/clinic/domains?clinic_id=${b.id}`}
                      className="hover:underline flex items-center gap-1"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <Globe className="w-3.5 h-3.5" />
                      <span>Domains</span>
                    </Link>
                    <Link
                      to={`/clinics/${b.slug}`}
                      target="_blank"
                      className="hover:underline text-muted-foreground hover:text-foreground"
                      onClick={(e) => e.stopPropagation()}
                    >
                      Public Page
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Selected Branch Analytics & KPIs */}
          {activeBranch && branchAnalytics && (
            <div className="space-y-4 pt-4 border-t">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-bold text-foreground">
                    {activeBranch.name} — Performance & Utilization
                  </h2>
                  <p className="text-xs text-muted-foreground">
                    Real-time KPIs, consultation fulfillment, and revenue metrics for this physical branch.
                  </p>
                </div>
                <div className="text-xs font-mono bg-accent px-2.5 py-1 rounded text-muted-foreground">
                  Branch ID: {activeBranch.branch_code}
                </div>
              </div>

              <BranchAnalyticsCard analytics={branchAnalytics} />
            </div>
          )}
        </div>
      )}

      {/* Add Branch Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-card w-full max-w-lg rounded-2xl p-6 border shadow-xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-2 border-b">
              <h3 className="font-bold text-lg text-foreground">Register New Clinic Branch</h3>
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                className="text-muted-foreground hover:text-foreground text-sm font-bold"
              >
                ✕
              </button>
            </div>

            {error && (
              <div className="p-3 bg-destructive/10 text-destructive text-xs rounded-lg flex items-start gap-2">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleAddBranch} className="space-y-3 text-sm">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-muted-foreground mb-1">
                    Branch Name *
                  </label>
                  <input
                    type="text"
                    required
                    value={branchName}
                    onChange={(e) => setBranchName(e.target.value)}
                    placeholder="e.g. South Extension Branch"
                    className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted-foreground mb-1">
                    Branch Code
                  </label>
                  <input
                    type="text"
                    value={branchCode}
                    onChange={(e) => setBranchCode(e.target.value)}
                    placeholder="e.g. DL-02 (auto-generated if empty)"
                    className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none font-mono"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-muted-foreground mb-1">
                    Official Email *
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="branch@careclinic.com"
                    className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted-foreground mb-1">
                    Official Phone *
                  </label>
                  <input
                    type="tel"
                    required
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="+91 9876543210"
                    className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-muted-foreground mb-1">
                  Physical Address *
                </label>
                <input
                  type="text"
                  required
                  value={addressLine1}
                  onChange={(e) => setAddressLine1(e.target.value)}
                  placeholder="Plot 45, Sector 12"
                  className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
                />
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-muted-foreground mb-1">City *</label>
                  <input
                    type="text"
                    required
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    placeholder="New Delhi"
                    className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted-foreground mb-1">State *</label>
                  <input
                    type="text"
                    required
                    value={state}
                    onChange={(e) => setState(e.target.value)}
                    placeholder="Delhi"
                    className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted-foreground mb-1">Pincode *</label>
                  <input
                    type="text"
                    required
                    value={pincode}
                    onChange={(e) => setPincode(e.target.value)}
                    placeholder="110049"
                    className="w-full px-3 py-2 bg-background border rounded-lg focus:ring-2 focus:ring-primary outline-none font-mono"
                  />
                </div>
              </div>

              <div className="pt-3 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 border rounded-lg text-sm hover:bg-accent font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:opacity-90 disabled:opacity-50"
                >
                  {submitting ? "Registering..." : "Submit Branch"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
