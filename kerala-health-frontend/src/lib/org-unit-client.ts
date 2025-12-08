/**
 * Client-side wrapper for organization unit API calls
 * This calls the Next.js API routes instead of DHIS2 directly
 */

export interface OrganizationUnit {
  id: string;
  displayName: string;
  level: number;
  path: string;
  parent?: {
    id: string;
    displayName: string;
  };
  children?: OrganizationUnit[];
}

class OrganizationUnitClient {
  private baseUrl = "/api/dhis2/org-units";

  /**
   * Get Kerala's 14 districts (level 2)
   */
  async getDistricts(): Promise<{ organisationUnits: OrganizationUnit[] }> {
    const response = await fetch(`${this.baseUrl}?level=2`);
    if (!response.ok) {
      throw new Error("Failed to fetch districts");
    }
    const result = await response.json();
    return result.data;
  }

  /**
   * Get taluks for a specific district
   */
  async getTaluksByDistrict(
    districtId: string
  ): Promise<{ organisationUnits: OrganizationUnit[] }> {
    const response = await fetch(`${this.baseUrl}?parentId=${districtId}`);
    if (!response.ok) {
      throw new Error("Failed to fetch taluks");
    }
    const result = await response.json();
    return result.data;
  }

  /**
   * Get villages/panchayats for a specific taluk
   */
  async getVillagesByTaluk(
    talukId: string
  ): Promise<{ organisationUnits: OrganizationUnit[] }> {
    const response = await fetch(`${this.baseUrl}?parentId=${talukId}`);
    if (!response.ok) {
      throw new Error("Failed to fetch villages");
    }
    const result = await response.json();
    return result.data;
  }

  /**
   * Search organization units by name
   */
  async searchOrganizationUnits(
    query: string
  ): Promise<{ organisationUnits: OrganizationUnit[] }> {
    const response = await fetch(`${this.baseUrl}?query=${encodeURIComponent(query)}`);
    if (!response.ok) {
      throw new Error("Failed to search organization units");
    }
    const result = await response.json();
    return result.data;
  }
}

export const orgUnitClient = new OrganizationUnitClient();
