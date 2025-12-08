import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

/**
 * React hooks for DHIS2 operations
 */

// ============= METADATA HOOKS =============

/**
 * Hook to fetch all DHIS2 metadata
 */
export function useMetadata(forceRefresh = false) {
  return useQuery({
    queryKey: ["dhis2-metadata", forceRefresh],
    queryFn: async () => {
      const url = forceRefresh
        ? "/api/dhis2/metadata?refresh=true"
        : "/api/dhis2/metadata";
      const response = await fetch(url);
      if (!response.ok) throw new Error("Failed to fetch metadata");
      return response.json();
    },
    staleTime: 1000 * 60 * 60, // 1 hour
    gcTime: 1000 * 60 * 60 * 2, // 2 hours (formerly cacheTime)
  });
}

/**
 * Hook to fetch tracked entity types
 */
export function useTrackedEntityTypes() {
  return useQuery({
    queryKey: ["dhis2-tracked-entity-types"],
    queryFn: async () => {
      const response = await fetch(
        "/api/dhis2/metadata?type=trackedEntityTypes"
      );
      if (!response.ok) throw new Error("Failed to fetch tracked entity types");
      return response.json();
    },
    staleTime: 1000 * 60 * 60,
  });
}

/**
 * Hook to fetch programs
 */
export function usePrograms() {
  return useQuery({
    queryKey: ["dhis2-programs"],
    queryFn: async () => {
      const response = await fetch("/api/dhis2/metadata?type=programs");
      if (!response.ok) throw new Error("Failed to fetch programs");
      return response.json();
    },
    staleTime: 1000 * 60 * 60,
  });
}

/**
 * Hook to refresh metadata cache
 */
export function useRefreshMetadata() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      const response = await fetch("/api/dhis2/metadata/refresh", {
        method: "POST",
      });
      if (!response.ok) throw new Error("Failed to refresh metadata");
      return response.json();
    },
    onSuccess: () => {
      // Invalidate all metadata queries
      queryClient.invalidateQueries({ queryKey: ["dhis2-metadata"] });
      queryClient.invalidateQueries({ queryKey: ["dhis2-tracked-entity-types"] });
      queryClient.invalidateQueries({ queryKey: ["dhis2-programs"] });
      queryClient.invalidateQueries({ queryKey: ["dhis2-org-units"] });
    },
  });
}

// ============= PATIENT HOOKS =============

interface PatientsParams {
  page?: number;
  pageSize?: number;
  orgUnit?: string;
  query?: string;
}

/**
 * Hook to fetch patients with pagination and filtering
 */
export function usePatients(params?: PatientsParams) {
  return useQuery({
    queryKey: ["dhis2-patients", params],
    queryFn: async () => {
      const searchParams = new URLSearchParams();
      if (params?.page) searchParams.set("page", String(params.page));
      if (params?.pageSize)
        searchParams.set("pageSize", String(params.pageSize));
      if (params?.orgUnit) searchParams.set("orgUnit", params.orgUnit);
      if (params?.query) searchParams.set("query", params.query);

      const response = await fetch(
        `/api/dhis2/patients?${searchParams.toString()}`
      );
      if (!response.ok) throw new Error("Failed to fetch patients");
      return response.json();
    },
  });
}

/**
 * Hook to fetch a single patient by ID
 */
export function usePatient(patientId: string | null) {
  return useQuery({
    queryKey: ["dhis2-patient", patientId],
    queryFn: async () => {
      if (!patientId) throw new Error("Patient ID is required");
      const response = await fetch(`/api/dhis2/patients/${patientId}`);
      if (!response.ok) throw new Error("Failed to fetch patient");
      return response.json();
    },
    enabled: !!patientId,
  });
}

interface CreatePatientParams {
  patientData: any;
  orgUnitId: string;
  config?: any;
}

/**
 * Hook to create a new patient
 */
export function useCreatePatient() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ patientData, orgUnitId, config }: CreatePatientParams) => {
      const response = await fetch("/api/dhis2/patients", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ patientData, orgUnitId, config }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || "Failed to create patient");
      }

      return response.json();
    },
    onSuccess: () => {
      // Invalidate patients list to refetch
      queryClient.invalidateQueries({ queryKey: ["dhis2-patients"] });
    },
  });
}

interface UpdatePatientParams {
  patientId: string;
  patientData: any;
  orgUnitId: string;
  config?: any;
}

/**
 * Hook to update a patient
 */
export function useUpdatePatient() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      patientId,
      patientData,
      orgUnitId,
      config,
    }: UpdatePatientParams) => {
      const response = await fetch(`/api/dhis2/patients/${patientId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ patientData, orgUnitId, config }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || "Failed to update patient");
      }

      return response.json();
    },
    onSuccess: (_, variables) => {
      // Invalidate specific patient and list
      queryClient.invalidateQueries({
        queryKey: ["dhis2-patient", variables.patientId],
      });
      queryClient.invalidateQueries({ queryKey: ["dhis2-patients"] });
    },
  });
}

/**
 * Hook to delete a patient
 */
export function useDeletePatient() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (patientId: string) => {
      const response = await fetch(`/api/dhis2/patients/${patientId}`, {
        method: "DELETE",
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || "Failed to delete patient");
      }

      return response.json();
    },
    onSuccess: (_, patientId) => {
      // Invalidate patients list
      queryClient.invalidateQueries({ queryKey: ["dhis2-patients"] });
      // Remove specific patient from cache
      queryClient.removeQueries({ queryKey: ["dhis2-patient", patientId] });
    },
  });
}

// ============= ORGANIZATION UNIT HOOKS =============

interface OrgUnitsParams {
  level?: number;
  parentId?: string;
  query?: string;
}

/**
 * Hook to fetch organization units with filtering
 */
export function useOrganizationUnits(params?: OrgUnitsParams) {
  return useQuery({
    queryKey: ["dhis2-org-units", params],
    queryFn: async () => {
      const searchParams = new URLSearchParams();
      if (params?.level) searchParams.set("level", String(params.level));
      if (params?.parentId) searchParams.set("parentId", params.parentId);
      if (params?.query) searchParams.set("query", params.query);

      const response = await fetch(
        `/api/dhis2/org-units?${searchParams.toString()}`
      );
      if (!response.ok) throw new Error("Failed to fetch organization units");
      return response.json();
    },
    staleTime: 1000 * 60 * 60, // 1 hour
  });
}

/**
 * Hook to fetch districts (level 2 org units in Kerala)
 */
export function useDistricts() {
  return useOrganizationUnits({ level: 2 });
}

/**
 * Hook to fetch taluks by district (level 3 org units)
 */
export function useTaluksByDistrict(districtId: string | null) {
  return useQuery({
    queryKey: ["dhis2-taluks", districtId],
    queryFn: async () => {
      if (!districtId) throw new Error("District ID is required");
      const response = await fetch(
        `/api/dhis2/org-units?parentId=${districtId}`
      );
      if (!response.ok) throw new Error("Failed to fetch taluks");
      return response.json();
    },
    enabled: !!districtId,
    staleTime: 1000 * 60 * 60,
  });
}

/**
 * Hook to fetch villages by taluk (level 4 org units)
 */
export function useVillagesByTaluk(talukId: string | null) {
  return useQuery({
    queryKey: ["dhis2-villages", talukId],
    queryFn: async () => {
      if (!talukId) throw new Error("Taluk ID is required");
      const response = await fetch(`/api/dhis2/org-units?parentId=${talukId}`);
      if (!response.ok) throw new Error("Failed to fetch villages");
      return response.json();
    },
    enabled: !!talukId,
    staleTime: 1000 * 60 * 60,
  });
}
