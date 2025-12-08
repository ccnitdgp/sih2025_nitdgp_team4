import { dhis2Client } from "./dhis-client";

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

export class OrganizationUnitService {
  /**
   * Get all organization units
   */
  async getAllOrganizationUnits() {
    return dhis2Client.get<{ organisationUnits: OrganizationUnit[] }>(
      "/organisationUnits.json",
      {
        params: {
          fields: "id,displayName,level,path,parent[id,displayName]",
          paging: false,
        },
      }
    );
  }

  /**
   * Get organization units by level (for Kerala hierarchy)
   * Level 1: State (Kerala)
   * Level 2: Districts (14 districts)
   * Level 3: Taluks
   * Level 4: Villages/Panchayats
   */
  async getOrganizationUnitsByLevel(level: number) {
    return dhis2Client.get<{ organisationUnits: OrganizationUnit[] }>(
      "/organisationUnits.json",
      {
        params: {
          level,
          fields: "id,displayName,level,path,parent[id,displayName]",
          paging: false,
        },
      }
    );
  }

  /**
   * Get children of a specific organization unit
   */
  async getChildren(parentId: string) {
    return dhis2Client.get<{ organisationUnits: OrganizationUnit[] }>(
      "/organisationUnits.json",
      {
        params: {
          filter: `parent.id:eq:${parentId}`,
          fields: "id,displayName,level,path",
          paging: false,
        },
      }
    );
  }

  /**
   * Get Kerala's 14 districts
   */
  async getDistricts() {
    return this.getOrganizationUnitsByLevel(2);
  }

  /**
   * Get taluks for a specific district
   */
  async getTaluksByDistrict(districtId: string) {
    return this.getChildren(districtId);
  }

  /**
   * Get villages/panchayats for a specific taluk
   */
  async getVillagesByTaluk(talukId: string) {
    return this.getChildren(talukId);
  }

  /**
   * Search organization units by name
   */
  async searchOrganizationUnits(query: string) {
    return dhis2Client.get<{ organisationUnits: OrganizationUnit[] }>(
      "/organisationUnits.json",
      {
        params: {
          filter: `displayName:ilike:${query}`,
          fields: "id,displayName,level,path,parent[id,displayName]",
          paging: false,
        },
      }
    );
  }

  /**
   * Get organization unit by ID
   */
  async getOrganizationUnitById(id: string) {
    return dhis2Client.get<OrganizationUnit>(`/organisationUnits/${id}.json`, {
      params: {
        fields:
          "id,displayName,level,path,parent[id,displayName],children[id,displayName]",
      },
    });
  }
}

export const orgUnitService = new OrganizationUnitService();
