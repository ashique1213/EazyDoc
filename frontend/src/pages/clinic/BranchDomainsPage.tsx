import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  getOrganizations,
  getClinicDomains,
  addClinicDomain,
  verifyClinicDomain,
  deleteClinicDomain,
} from "@/features/organizations/api";
import { subscriptionsApi } from "@/features/subscriptions/api";
import { BranchSelector } from "@/features/organizations/components/BranchSelector";
import { DomainVerificationPanel } from "@/features/organizations/components/DomainVerificationPanel";
import type { BranchSummary, ClinicDomain } from "@/features/organizations/types";
import { logger } from "@/lib/logger";

export default function BranchDomainsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const clinicIdParam = searchParams.get("clinic_id");

  const [branches, setBranches] = useState<BranchSummary[]>([]);
  const [selectedBranchId, setSelectedBranchId] = useState<string | null>(clinicIdParam);
  const [domains, setDomains] = useState<ClinicDomain[]>([]);
  const [isEntitled, setIsEntitled] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadData = async (branchId: string) => {
    try {
      const [domainList, summary] = await Promise.all([
        getClinicDomains(branchId),
        subscriptionsApi.getClinicSubscription(branchId).catch(() => null),
      ]);
      setDomains(domainList);
      setIsEntitled(summary?.custom_domains?.allowed ?? true);
    } catch (err) {
      logger.error("Failed to load branch domains", err, { branchId }, "BranchDomainsPage");
    }
  };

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
          await loadData(targetId);
        }
      } catch (err) {
        logger.error("Failed to initialize branch domains", err, undefined, "BranchDomainsPage");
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
    await loadData(branchId);
    setLoading(false);
  };

  const handleAddDomain = async (domainName: string, isSubdomain = false) => {
    if (!selectedBranchId) return;
    await addClinicDomain(selectedBranchId, domainName, isSubdomain);
    await loadData(selectedBranchId);
  };

  const handleVerifyDomain = async (domainId: string) => {
    if (!selectedBranchId) return;
    await verifyClinicDomain(selectedBranchId, domainId);
    await loadData(selectedBranchId);
  };

  const handleDeleteDomain = async (domainId: string) => {
    if (!selectedBranchId) return;
    await deleteClinicDomain(selectedBranchId, domainId);
    await loadData(selectedBranchId);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Custom Domains & Subdomains
          </h1>
          <p className="text-sm text-muted-foreground mt-0.5">
            Connect your hospital's custom apex domain or assign dedicated platform booking URLs.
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
        <div className="text-center py-12 text-sm text-muted-foreground">Loading domain configuration...</div>
      ) : selectedBranchId ? (
        <DomainVerificationPanel
          domains={domains}
          isEntitledToCustomDomains={isEntitled}
          onAddDomain={handleAddDomain}
          onVerifyDomain={handleVerifyDomain}
          onDeleteDomain={handleDeleteDomain}
        />
      ) : (
        <div className="text-center py-12 text-sm text-muted-foreground">
          No clinic branch selected.
        </div>
      )}
    </div>
  );
}
