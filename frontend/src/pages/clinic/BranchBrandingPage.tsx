import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { getOrganizations, getClinicBranding, updateClinicBranding } from "@/features/organizations/api";
import { subscriptionsApi } from "@/features/subscriptions/api";
import { BranchSelector } from "@/features/organizations/components/BranchSelector";
import { BrandingEditor } from "@/features/organizations/components/BrandingEditor";
import type { BranchSummary, ClinicBranding } from "@/features/organizations/types";
import { logger } from "@/lib/logger";

export default function BranchBrandingPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const clinicIdParam = searchParams.get("clinic_id");

  const [branches, setBranches] = useState<BranchSummary[]>([]);
  const [selectedBranchId, setSelectedBranchId] = useState<string | null>(clinicIdParam);
  const [branding, setBranding] = useState<ClinicBranding | null>(null);
  const [isEntitled, setIsEntitled] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const init = async () => {
      setLoading(true);
      try {
        const orgs = await getOrganizations();
        const allBranches = orgs.flatMap((o) => o.branches);
        setBranches(allBranches);

        const targetId = selectedBranchId || (allBranches[0] ? allBranches[0].id : null);
        if (targetId) {
          setSelectedBranchId(targetId);
          const [brandingData, summary] = await Promise.all([
            getClinicBranding(targetId),
            subscriptionsApi.getClinicSubscription(targetId).catch(() => null),
          ]);
          setBranding(brandingData);
          setIsEntitled(summary?.white_label?.allowed ?? true);
        }
      } catch (err) {
        logger.error("Failed to initialize branch branding", err, undefined, "BranchBrandingPage");
      } finally {
        setLoading(false);
      }
    };
    init();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSelectBranch = async (branchId: string) => {
    setSelectedBranchId(branchId);
    setSearchParams({ clinic_id: branchId });
    setLoading(true);
    try {
      const [brandingData, summary] = await Promise.all([
        getClinicBranding(branchId),
        subscriptionsApi.getClinicSubscription(branchId).catch(() => null),
      ]);
      setBranding(brandingData);
      setIsEntitled(summary?.white_label?.allowed ?? true);
    } catch (err) {
      logger.error("Failed to load branch branding", err, { branchId }, "BranchBrandingPage");
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (payload: Partial<ClinicBranding>) => {
    if (!selectedBranchId) return;
    const updated = await updateClinicBranding(selectedBranchId, payload);
    setBranding(updated);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            White-Label & Custom Branding
          </h1>
          <p className="text-sm text-muted-foreground mt-0.5">
            Customize branch colors, logos, header banners, social profiles, and public appearance.
          </p>
        </div>

        {branches.length > 0 && (
          <BranchSelector
            branches={branches}
            selectedBranchId={selectedBranchId}
            onSelectBranch={handleSelectBranch}
          />
        )}
      </div>

      {loading ? (
        <div className="text-center py-12 text-sm text-muted-foreground">Loading branding studio...</div>
      ) : branding ? (
        <BrandingEditor
          branding={branding}
          onSave={handleSave}
          isEntitledToWhiteLabel={isEntitled}
        />
      ) : (
        <div className="text-center py-12 text-sm text-muted-foreground">
          No clinic branch selected.
        </div>
      )}
    </div>
  );
}
