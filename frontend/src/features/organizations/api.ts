import { apiClient } from "@/services/api";
import type {
  ClinicOrganization,
  BranchSummary,
  BranchCreatePayload,
  ClinicBranding,
  BranchSettings,
  ClinicDomain,
  BranchAnalytics,
  BranchApprovalAudit,
} from "./types";

export const getOrganizations = async (): Promise<ClinicOrganization[]> => {
  const response = await apiClient.get("/organizations/");
  return response.data;
};

export const createOrganization = async (payload: {
  name: string;
  legal_name?: string;
  business_registration_number?: string;
  tax_id?: string;
  phone?: string;
  email?: string;
  website?: string;
}): Promise<ClinicOrganization> => {
  const response = await apiClient.post("/organizations/", payload);
  return response.data;
};

export const getOrganization = async (id: string): Promise<ClinicOrganization> => {
  const response = await apiClient.get(`/organizations/${id}/`);
  return response.data;
};

export const updateOrganization = async (
  id: string,
  payload: Partial<ClinicOrganization>
): Promise<ClinicOrganization> => {
  const response = await apiClient.patch(`/organizations/${id}/`, payload);
  return response.data;
};

export const getOrganizationBranches = async (orgId: string): Promise<BranchSummary[]> => {
  const response = await apiClient.get(`/organizations/${orgId}/branches/`);
  return response.data;
};

export const addBranch = async (
  orgId: string,
  payload: BranchCreatePayload
): Promise<BranchSummary> => {
  const response = await apiClient.post(`/organizations/${orgId}/branches/`, payload);
  return response.data;
};

export const getClinicBranding = async (clinicId: string): Promise<ClinicBranding> => {
  const response = await apiClient.get(`/clinics/${clinicId}/branding/`);
  return response.data;
};

export const updateClinicBranding = async (
  clinicId: string,
  payload: Partial<ClinicBranding>
): Promise<ClinicBranding> => {
  const response = await apiClient.put(`/clinics/${clinicId}/branding/`, payload);
  return response.data;
};

export const getBranchSettings = async (clinicId: string): Promise<BranchSettings> => {
  const response = await apiClient.get(`/clinics/${clinicId}/settings/`);
  return response.data;
};

export const updateBranchSettings = async (
  clinicId: string,
  payload: Partial<BranchSettings>
): Promise<BranchSettings> => {
  const response = await apiClient.put(`/clinics/${clinicId}/settings/`, payload);
  return response.data;
};

export const getClinicDomains = async (clinicId: string): Promise<ClinicDomain[]> => {
  const response = await apiClient.get(`/clinics/${clinicId}/domains/`);
  return response.data;
};

export const addClinicDomain = async (
  clinicId: string,
  domainName: string,
  isSubdomain = false
): Promise<ClinicDomain> => {
  const response = await apiClient.post(`/clinics/${clinicId}/domains/`, {
    domain_name: domainName,
    is_subdomain: isSubdomain,
  });
  return response.data;
};

export const verifyClinicDomain = async (
  clinicId: string,
  domainId: string
): Promise<{ success: boolean; message: string; domain: ClinicDomain }> => {
  const response = await apiClient.post(`/clinics/${clinicId}/domains/${domainId}/verify/`);
  return response.data;
};

export const deleteClinicDomain = async (
  clinicId: string,
  domainId: string
): Promise<void> => {
  await apiClient.delete(`/clinics/${clinicId}/domains/${domainId}/`);
};

export const getBranchAnalytics = async (
  clinicId: string,
  startDate?: string,
  endDate?: string
): Promise<BranchAnalytics> => {
  const params: Record<string, string> = {};
  if (startDate) params.start_date = startDate;
  if (endDate) params.end_date = endDate;
  const response = await apiClient.get(`/clinics/${clinicId}/branch-analytics/`, { params });
  return response.data;
};

export const getBranchAudits = async (clinicId: string): Promise<BranchApprovalAudit[]> => {
  const response = await apiClient.get(`/clinics/${clinicId}/audits/`);
  return response.data;
};
